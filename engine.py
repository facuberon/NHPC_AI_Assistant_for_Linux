"""Núcleo de No Hands PC: audio PipeWire/ALSA, Faster-Whisper local, proveedores IA, seguridad y consumo."""

from __future__ import annotations

import array
import json
import math
import os
import subprocess
import threading
import time
import wave
from pathlib import Path
from typing import Any, Callable

from providers import (
    PROVIDER_META,
    check_all_providers,
    check_provider_status,
    fetch_provider_quota,
    generate_command,
    generate_command_from_audio,
    launch_native_voice,
    launch_provider_login,
    list_provider_models,
    logout_provider,
)
from system_env import build_audio_system_prompt, build_system_prompt, detect_linux_env, validate_command
from usage_store import UsageStore

USER_CONFIG_DIR = Path.home() / ".config" / "nohandspc"
USER_CONFIG_PATH = USER_CONFIG_DIR / "config.json"

DEFAULT_CONFIG: dict[str, Any] = {
    "onboarding_done": False,
    "provider": "antigravity",
    "model_antigravity": "",
    "model_claude": "",
    "model_codex": "",
    "model_local": "gemma4:latest",
    "ollama_url": "http://localhost:11434/api/generate",
    "lmstudio_url": "http://localhost:1234/v1/chat/completions",
    "ollama_model": "gemma4:latest",
    "whisper_model": "base",
    "whisper_language": "es",
    "enable_tts": False,
    "enable_notifications": True,
    "enable_live_notifications": True,
    "enable_tray_icon": True,
    "silent_record_mode": True,
    "custom_shortcut": "<Super>v",
}


def load_config() -> dict[str, Any]:
    if USER_CONFIG_PATH.exists():
        try:
            cfg = json.loads(USER_CONFIG_PATH.read_text(encoding="utf-8"))
            if isinstance(cfg, dict):
                merged = {**DEFAULT_CONFIG, **cfg}
                if not merged.get("model_local") and merged.get("ollama_model"):
                    merged["model_local"] = merged["ollama_model"]
                return merged
        except Exception as e:
            print(f"Error cargando {USER_CONFIG_PATH}: {e}")
    return DEFAULT_CONFIG.copy()


def save_config(cfg: dict[str, Any]) -> None:
    try:
        USER_CONFIG_DIR.mkdir(parents=True, exist_ok=True)
        tmp = USER_CONFIG_PATH.with_suffix(".tmp")
        tmp.write_text(json.dumps(cfg, indent=2, ensure_ascii=False), encoding="utf-8")
        os.chmod(tmp, 0o600)
        os.replace(tmp, USER_CONFIG_PATH)
    except Exception as e:
        print(f"Error guardando configuración en {USER_CONFIG_PATH}: {e}")


class AssistantEngine:
    def __init__(self):
        self.config = load_config()
        self.env = detect_linux_env()
        self.usage_store = UsageStore()
        self.whisper_model = None
        self._loaded_whisper_name = ""
        self.is_recording = False
        self.record_started_at = 0.0
        self.record_proc: subprocess.Popen | None = None
        self._record_thread: threading.Thread | None = None
        self._stop_record_evt = threading.Event()
        self.current_wav = f"/tmp/no_hands_pc_record_{os.getuid()}.wav"
        self._model_lock = threading.Lock()
        self._worker_proc: subprocess.Popen | None = None
        self._worker_lock = threading.Lock()

    def _whisper_worker_python(self) -> str | None:
        candidates = [
            Path.home() / ".local" / "share" / "nohandspc" / "whisper-venv" / "bin" / "python3",
            Path.home() / ".local" / "share" / "nohandspc" / "venv" / "bin" / "python3",
        ]
        for c in candidates:
            if c.exists() and os.access(c, os.X_OK):
                try:
                    chk = subprocess.run(
                        [str(c), "-c", "import faster_whisper, numpy"],
                        stdout=subprocess.DEVNULL,
                        stderr=subprocess.DEVNULL,
                        timeout=4,
                    )
                    if chk.returncode == 0:
                        return str(c)
                except Exception:
                    continue
        return None

    def _transcribe_via_worker(self, wav_file: str, model_name: str, lang: str) -> tuple[str, int]:
        worker_script = Path(__file__).resolve().parent / "whisper_worker.py"
        with self._worker_lock:
            if self._worker_proc is None or self._worker_proc.poll() is not None:
                py_bin = self._whisper_worker_python()
                if not py_bin or not worker_script.exists():
                    print("Aviso: Faster-Whisper no disponible en este Python ni en whisper-venv.")
                    return "", 0
                self._worker_proc = subprocess.Popen(
                    [py_bin, str(worker_script)],
                    stdin=subprocess.PIPE,
                    stdout=subprocess.PIPE,
                    stderr=subprocess.DEVNULL,
                    text=True,
                    bufsize=1,
                )
                # Consumir línea inicial {"ready": true}
                ready_line = self._worker_proc.stdout.readline() if self._worker_proc.stdout else ""
                if not ready_line:
                    return "", 0

            payload = json.dumps({"wav": wav_file, "model": model_name, "language": lang})
            assert self._worker_proc.stdin and self._worker_proc.stdout
            self._worker_proc.stdin.write(payload + "\n")
            self._worker_proc.stdin.flush()
            resp_line = self._worker_proc.stdout.readline()
            if not resp_line:
                return "", 0
            resp = json.loads(resp_line)
            if not resp.get("ok"):
                print(f"Error en worker Whisper: {resp.get('error')}")
            return (resp.get("text") or "").strip(), int(resp.get("ms") or 0)

    def active_provider_id(self) -> str:
        pid = self.config.get("provider", "antigravity")
        return pid if pid in PROVIDER_META else "local"

    def active_provider_label(self) -> str:
        return PROVIDER_META[self.active_provider_id()]["label"]

    def active_voice_mode(self) -> str:
        return PROVIDER_META[self.active_provider_id()]["voice_mode"]

    def active_model(self, provider_id: str | None = None) -> str:
        pid = provider_id or self.active_provider_id()
        val = (self.config.get(f"model_{pid}") or "").strip()
        if pid == "local" and not val:
            val = (self.config.get("ollama_model") or "gemma4:latest").strip()
        return val

    def get_whisper(self):
        target = self.config.get("whisper_model", "base") or "base"
        with self._model_lock:
            if self.whisper_model is None or self._loaded_whisper_name != target:
                from faster_whisper import WhisperModel
                print(f"🎙️ Cargando modelo Whisper ({target})...")
                self.whisper_model = WhisperModel(target, device="cpu", compute_type="int8")
                self._loaded_whisper_name = target
                print("✅ Modelo Whisper listo.")
            return self.whisper_model

    def start_recording(self, on_level: Callable[[float], None] | None = None) -> bool:
        """Inicia captura de audio en streaming PCM para grabar WAV y medir nivel de voz real en vivo."""
        if self.is_recording:
            return False

        # Desmutear micrófono si PipeWire está presente
        try:
            if self.env["audio_backend"] == "pipewire":
                subprocess.run(
                    ["wpctl", "set-mute", "@DEFAULT_AUDIO_SOURCE@", "0"],
                    stdout=subprocess.DEVNULL,
                    stderr=subprocess.DEVNULL,
                )
        except Exception:
            pass

        if os.path.exists(self.current_wav):
            try:
                os.remove(self.current_wav)
            except OSError:
                pass

        # Streaming PCM crudo s16le 16kHz mono por stdout para calcular nivel RMS en tiempo real
        commands = []
        if self.env.get("recorder") == "pw-record":
            commands.append(["pw-record", "--raw", "--latency=40ms", "--channels=1", "--rate=16000", "--format=s16", "-"])
        commands.append(["arecord", "-q", "-t", "raw", "-f", "S16_LE", "-r", "16000", "-c", "1"])

        for argv in commands:
            try:
                proc = subprocess.Popen(
                    argv,
                    stdout=subprocess.PIPE,
                    stderr=subprocess.DEVNULL,
                )
                self.record_proc = proc
                self.is_recording = True
                self.record_started_at = time.monotonic()
                self._stop_record_evt.clear()
                self._record_thread = threading.Thread(
                    target=self._record_stream_loop,
                    args=(proc, self.current_wav, on_level),
                    daemon=True,
                )
                self._record_thread.start()
                return True
            except FileNotFoundError:
                continue
            except Exception as e:
                print(f"Error al iniciar grabador {argv[0]}: {e}")
        return False

    def _record_stream_loop(
        self,
        proc: subprocess.Popen,
        wav_path: str,
        on_level: Callable[[float], None] | None,
    ) -> None:
        chunk_bytes = 1600  # 50 ms a 16 kHz * 2 bytes/muestra
        smooth_level = 0.0
        last_emit = 0.0
        try:
            with wave.open(wav_path, "wb") as wf:
                wf.setnchannels(1)
                wf.setsampwidth(2)
                wf.setframerate(16000)
                stream = proc.stdout
                if stream is None:
                    return
                while not self._stop_record_evt.is_set():
                    data = stream.read(chunk_bytes)
                    if not data:
                        break
                    # Alinear a muestra de 2 bytes
                    if len(data) % 2:
                        data = data[:-1]
                    if not data:
                        continue
                    wf.writeframes(data)

                    if on_level is not None:
                        now = time.monotonic()
                        if now - last_emit >= 0.045:
                            last_emit = now
                            samples = array.array("h")
                            samples.frombytes(data)
                            if samples:
                                # Submuestrear x2 para RMS ultrarrápido (<0.05 ms)
                                n = 0
                                sq_sum = 0.0
                                for i in range(0, len(samples), 2):
                                    s = samples[i]
                                    sq_sum += s * s
                                    n += 1
                                rms = math.sqrt(sq_sum / max(1, n)) / 32768.0
                                # Compresión logarítmica con piso de ruido suave para voz humana
                                if rms < 0.004:
                                    raw_lvl = 0.02
                                else:
                                    raw_lvl = min(1.0, max(0.04, (math.log10(rms * 180.0 + 1.0)) / 1.45))
                                # Ataque rápido, caída fluida
                                alpha = 0.62 if raw_lvl > smooth_level else 0.30
                                smooth_level = smooth_level * (1.0 - alpha) + raw_lvl * alpha
                                try:
                                    on_level(round(smooth_level, 3))
                                except Exception:
                                    pass
        except Exception as e:
            print(f"Aviso en stream de audio: {e}")

    def recording_elapsed_seconds(self) -> int:
        if not self.is_recording or not self.record_started_at:
            return 0
        return max(0, int(time.monotonic() - self.record_started_at))

    def stop_recording(self) -> str | None:
        if not self.is_recording or self.record_proc is None:
            return None

        self.is_recording = False
        self.record_started_at = 0.0
        self._stop_record_evt.set()
        proc = self.record_proc
        self.record_proc = None
        try:
            proc.terminate()
            proc.wait(timeout=1.5)
        except Exception:
            try:
                proc.kill()
            except Exception:
                pass

        if self._record_thread and self._record_thread.is_alive():
            self._record_thread.join(timeout=1.5)
        self._record_thread = None

        if os.path.exists(self.current_wav) and os.path.getsize(self.current_wav) > 1000:
            return self.current_wav
        return None

    def transcribe_audio(self, wav_file: str) -> tuple[str, int]:
        """Transcribe WAV en memoria con Faster-Whisper (INT8) y borra el temporal inmediatamente."""
        if not wav_file or not os.path.exists(wav_file):
            return "", 0
        t0 = time.monotonic()
        model_name = self.config.get("whisper_model", "base") or "base"
        lang = self.config.get("whisper_language", "es")
        try:
            try:
                import numpy as np
                model = self.get_whisper()
            except ImportError:
                return self._transcribe_via_worker(wav_file, model_name, lang)

            with wave.open(wav_file, "rb") as wf:
                frames = wf.readframes(wf.getnframes())
                audio_np = np.frombuffer(frames, dtype=np.int16).astype(np.float32) / 32768.0
            if len(audio_np) == 0:
                return "", 0

            segments, _info = model.transcribe(
                audio_np,
                language=lang if lang and lang != "auto" else None,
                beam_size=1,
            )
            text = " ".join(s.text for s in segments).strip()
            return text, int((time.monotonic() - t0) * 1000)
        except Exception as e:
            print(f"Error en transcripción Whisper: {e}")
            return "", int((time.monotonic() - t0) * 1000)
        finally:
            if os.path.exists(wav_file):
                try:
                    os.remove(wav_file)
                except OSError:
                    pass

    def ask_llm_structured(self, user_text: str) -> dict[str, Any]:
        """Envía la orden al proveedor activo (Antigravity, Claude Code, Codex o Local)."""
        prompt = build_system_prompt(user_text, self.env)
        pid = self.active_provider_id()
        return generate_command(prompt, pid, self.config)

    def ask_llm_from_audio(self, wav_file: str) -> dict[str, Any]:
        """Envía el WAV grabado directamente al harness (Antigravity / Codex) sin usar Whisper local."""
        try:
            pid = self.active_provider_id()
            prompt = build_audio_system_prompt(wav_file, self.env)
            return generate_command_from_audio(wav_file, prompt, pid, self.config)
        finally:
            if wav_file and os.path.exists(wav_file):
                try:
                    os.remove(wav_file)
                except OSError:
                    pass

    def ask_llm(self, user_text: str) -> str:
        res = self.ask_llm_structured(user_text)
        if not res.get("ok"):
            return "ERROR_CONEXION_LLM" if res.get("error_kind") == "network" else "ERROR_LLM"
        return res.get("text", "")

    def validate_command(self, command: str) -> tuple[str, str]:
        return validate_command(command)

    def execute_command(self, command: str, wait_short: bool = True) -> dict[str, Any]:
        """Ejecuta un comando validado en /bin/bash y captura salida breve para la vista de actividad."""
        cmd = (command or "").strip()
        if not cmd or cmd in ("CANCELAR", "ERROR_CONEXION_LLM", "ERROR_LLM"):
            return {"ok": False, "message": "Comando no ejecutado o cancelado", "exit_code": None, "stdout": "", "stderr": "", "duration_ms": 0}

        t0 = time.monotonic()
        is_background = cmd.endswith("&") and not cmd.endswith("&&")
        try:
            proc = subprocess.Popen(
                cmd,
                shell=True,
                executable="/bin/bash",
                stdout=subprocess.PIPE,
                stderr=subprocess.PIPE,
                text=True,
                start_new_session=is_background,
            )
            stdout_txt = ""
            stderr_txt = ""
            exit_code: int | None = None

            if wait_short and not is_background:
                try:
                    out, err = proc.communicate(timeout=4.0)
                    stdout_txt = (out or "").strip()[:400]
                    stderr_txt = (err or "").strip()[:400]
                    exit_code = proc.returncode
                except subprocess.TimeoutExpired:
                    # Sigue ejecutándose en segundo plano sin bloquear la UI
                    exit_code = None
            else:
                # Dar un instante para detectar fallos inmediatos de comandos inválidos
                time.sleep(0.08)
                rc = proc.poll()
                if rc is not None:
                    exit_code = rc
                    if rc != 0 and proc.stderr:
                        try:
                            stderr_txt = proc.stderr.read().strip()[:400]
                        except Exception:
                            pass

            ok = exit_code in (None, 0)
            msg = f"Ejecutado: {cmd}" if ok else (stderr_txt or f"Código de salida {exit_code}")
            return {
                "ok": ok,
                "message": msg,
                "exit_code": exit_code,
                "stdout": stdout_txt,
                "stderr": stderr_txt,
                "duration_ms": int((time.monotonic() - t0) * 1000),
            }
        except Exception as e:
            return {
                "ok": False,
                "message": f"Fallo al ejecutar: {e}",
                "exit_code": -1,
                "stdout": "",
                "stderr": str(e)[:300],
                "duration_ms": int((time.monotonic() - t0) * 1000),
            }

    # Helpers de proveedores y consumo
    def check_providers(self, force_refresh: bool = False) -> list[dict[str, Any]]:
        return check_all_providers(self.config, force_refresh=force_refresh)

    def check_provider(self, provider_id: str | None = None, force_refresh: bool = False) -> dict[str, Any]:
        return check_provider_status(provider_id or self.active_provider_id(), self.config, force_refresh=force_refresh)

    def get_models(self, provider_id: str | None = None, force_refresh: bool = False) -> list[dict[str, str]]:
        return list_provider_models(provider_id or self.active_provider_id(), self.config, force_refresh=force_refresh)

    def login_provider(self, provider_id: str) -> tuple[bool, str]:
        return launch_provider_login(provider_id)

    def logout_provider(self, provider_id: str) -> tuple[bool, str]:
        return logout_provider(provider_id)

    def open_native_voice(self, provider_id: str | None = None) -> tuple[bool, str]:
        return launch_native_voice(provider_id or self.active_provider_id())

    def get_quota(self, provider_id: str | None = None) -> dict[str, Any]:
        return fetch_provider_quota(provider_id or self.active_provider_id(), self.config)

    def shutdown(self) -> None:
        with self._worker_lock:
            if self._worker_proc and self._worker_proc.poll() is None:
                try:
                    if self._worker_proc.stdin:
                        self._worker_proc.stdin.write('{"cmd":"quit"}\n')
                        self._worker_proc.stdin.flush()
                    self._worker_proc.wait(timeout=2)
                except Exception:
                    try:
                        self._worker_proc.kill()
                    except Exception:
                        pass
            self._worker_proc = None

    def send_notification(self, title: str, message: str) -> None:
        if not self.config.get("enable_notifications", True):
            return
        try:
            subprocess.Popen(["notify-send", "-a", "No Hands PC", title, message])
        except Exception:
            pass

    def speak_feedback(self, text: str) -> None:
        if not self.config.get("enable_tts", False) or not text:
            return
        try:
            subprocess.Popen(["espeak-ng", "-v", "es-la", text], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        except Exception:
            pass
