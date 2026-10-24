import os
import sys
import wave
import time
import json
import signal
import subprocess
import threading
import numpy as np
from pathlib import Path

# Carga de configuración (prioriza ~/.config/nohandspc/config.json para instalaciones del sistema)
USER_CONFIG_DIR = Path.home() / ".config" / "nohandspc"
USER_CONFIG_PATH = USER_CONFIG_DIR / "config.json"
LOCAL_CONFIG_PATH = Path(__file__).parent / "config.json"

DEFAULT_CONFIG = {
    "ollama_url": "http://localhost:11434/api/generate",
    "ollama_model": "gemma4:latest",
    "whisper_model": "base",
    "whisper_language": "es",
    "enable_tts": False,
    "enable_notifications": True,
    "enable_handy_bridge": True,
    "handy_port": 5000,
    "custom_shortcut": "<Super>v"
}

def load_config():
    for path in (USER_CONFIG_PATH, LOCAL_CONFIG_PATH):
        if path.exists():
            try:
                with open(path, "r", encoding="utf-8") as f:
                    cfg = json.load(f)
                    return {**DEFAULT_CONFIG, **cfg}
            except Exception as e:
                print(f"Error cargando {path}: {e}")
    return DEFAULT_CONFIG.copy()

def save_config(cfg):
    try:
        USER_CONFIG_DIR.mkdir(parents=True, exist_ok=True)
        with open(USER_CONFIG_PATH, "w", encoding="utf-8") as f:
            json.dump(cfg, f, indent=2, ensure_ascii=False)
    except Exception as e:
        print(f"Error guardando configuración en {USER_CONFIG_PATH}: {e}")

# Prompt especializado para Fedora Workstation (GNOME / Wayland / PipeWire)
FEDORA_SYSTEM_PROMPT = """Eres un asistente de automatización y control del sistema por voz exclusivo para Linux Fedora Workstation (entorno GNOME con Wayland y PipeWire).
El usuario te ha dado esta orden: "{user_text}"

Tu única misión es traducir esta orden a un único comando ejecutable de Bash para Fedora.

Comandos y herramientas del sistema en Fedora Workstation:
- Control de audio y volumen (PipeWire / WirePlumber):
  * Subir volumen: wpctl set-volume @DEFAULT_AUDIO_SINK@ 5%+
  * Bajar volumen: wpctl set-volume @DEFAULT_AUDIO_SINK@ 5%-
  * Volumen específico: wpctl set-volume @DEFAULT_AUDIO_SINK@ 50%
  * Silenciar/Desmutear: wpctl set-mute @DEFAULT_AUDIO_SINK@ toggle
- Reproducción multimedia:
  * Pausar o reanudar reproducción: playerctl play-pause
  * Siguiente pista: playerctl next
  * Pista anterior: playerctl previous
- Aplicaciones habituales en Fedora Workstation (recuerda añadir '&' para abrirlas en segundo plano):
  * Terminal: ptyxis &
  * Gestor de archivos (Nautilus): nautilus &
  * Abrir carpetas de usuario: nautilus "$HOME/Descargas" & (o $HOME/Documentos, $HOME/Imágenes, etc.)
  * Abrir URLs o sitios web: xdg-open "https://..." &
  * Navegador: flatpak run com.brave.Browser &  o  xdg-open "https://google.com" &
  * Editor de texto GNOME: gnome-text-editor &
  * Monitor del sistema: gnome-system-monitor &
  * Centro de control / Configuración: gnome-control-center &
  * Calculadora: gnome-calculator &
  * Captura de pantalla interactiva: gnome-screenshot -i &
- Estado del sistema y sesión:
  * Bloquear pantalla: loginctl lock-session
  * Suspender equipo: systemctl suspend
- Notificaciones:
  * notify-send "Título" "Mensaje"

Reglas críticas de formato:
1. Usa siempre variables de entorno de Linux ($HOME, ~).
2. Responde ÚNICAMENTE con el comando Bash exacto.
3. NO incluyas explicaciones, NO uses markdown, NO uses bloques de código (```), NO pongas comillas al inicio ni al final de la respuesta.
4. Si la orden abre una aplicación gráfica, añade ' &' al final.
5. Si la orden es una conversación sin acción concreta en el sistema, no se comprende, o solicita algo destructivo o peligroso (ej: borrar /, formatear discos, borrar carpetas de usuario con rm -rf), responde ÚNICAMENTE con la palabra: CANCELAR
"""

class AssistantEngine:
    def __init__(self):
        self.config = load_config()
        self.whisper_model = None
        self.is_recording = False
        self.record_proc = None
        self.current_wav = "/tmp/no_hands_pc_record.wav"
        self._model_lock = threading.Lock()

    def get_whisper(self):
        with self._model_lock:
            if self.whisper_model is None:
                from faster_whisper import WhisperModel
                model_name = self.config.get("whisper_model", "base")
                print(f"🎙️ Cargando modelo Whisper ({model_name})...")
                self.whisper_model = WhisperModel(model_name, device="cpu", compute_type="int8")
                print("✅ Modelo Whisper listo.")
            return self.whisper_model

    def start_recording(self):
        """Inicia la grabación de audio desde el micrófono con pw-record o arecord"""
        if self.is_recording:
            return False

        # Asegurar que el micrófono esté desmuteado en PipeWire (útil si el botón físico de Mic tiene gancho ACPI)
        try:
            subprocess.run(
                ["wpctl", "set-mute", "@DEFAULT_AUDIO_SOURCE@", "0"],
                stdout=subprocess.DEVNULL,
                stderr=subprocess.DEVNULL
            )
        except Exception:
            pass

        if os.path.exists(self.current_wav):
            try:
                os.remove(self.current_wav)
            except OSError:
                pass

        # Preferir pw-record (nativo de PipeWire en Fedora)
        try:
            self.record_proc = subprocess.Popen(
                ["pw-record", "--channels=1", "--rate=16000", "--format=s16", self.current_wav],
                stdout=subprocess.DEVNULL,
                stderr=subprocess.DEVNULL
            )
            self.is_recording = True
            return True
        except FileNotFoundError:
            # Fallback a arecord
            try:
                self.record_proc = subprocess.Popen(
                    ["arecord", "-f", "S16_LE", "-r", "16000", "-c", "1", self.current_wav],
                    stdout=subprocess.DEVNULL,
                    stderr=subprocess.DEVNULL
                )
                self.is_recording = True
                return True
            except Exception as e:
                print(f"Error al iniciar grabador de audio: {e}")
                return False

    def stop_recording(self):
        """Detiene la grabación y devuelve la ruta del archivo WAV"""
        if not self.is_recording or self.record_proc is None:
            return None

        self.is_recording = False
        try:
            self.record_proc.terminate()
            self.record_proc.wait(timeout=2)
        except Exception:
            try:
                self.record_proc.kill()
            except Exception:
                pass

        self.record_proc = None

        if os.path.exists(self.current_wav) and os.path.getsize(self.current_wav) > 1000:
            return self.current_wav
        return None

    def transcribe_audio(self, wav_file):
        """Transcribe el archivo WAV usando faster-whisper en memoria"""
        if not wav_file or not os.path.exists(wav_file):
            return ""

        try:
            # Leer WAV nativamente a float32 numpy array para evitar incompatibilidades de decodificadores
            with wave.open(wav_file, "rb") as wf:
                framerate = wf.getframerate()
                frames = wf.readframes(wf.getnframes())
                audio_np = np.frombuffer(frames, dtype=np.int16).astype(np.float32) / 32768.0

            if len(audio_np) == 0:
                return ""

            model = self.get_whisper()
            lang = self.config.get("whisper_language", "es")
            segments, info = model.transcribe(audio_np, language=lang if lang != "auto" else None, beam_size=1)
            transcription = " ".join([s.text for s in segments]).strip()
            return transcription
        except Exception as e:
            print(f"Error en transcripción Whisper: {e}")
            return ""
        finally:
            if os.path.exists(wav_file):
                try:
                    os.remove(wav_file)
                except OSError:
                    pass

    def ask_llm(self, user_text):
        """Envía la orden a Ollama / LM Studio para obtener el comando Bash de Fedora"""
        import requests

        prompt = FEDORA_SYSTEM_PROMPT.format(user_text=user_text)
        url = self.config.get("ollama_url", "http://localhost:11434/api/generate")
        model = self.config.get("ollama_model", "gemma4:latest")

        try:
            # Verificar si es endpoint de Ollama (/api/generate)
            if "/api/generate" in url:
                resp = requests.post(
                    url,
                    json={
                        "model": model,
                        "prompt": prompt,
                        "stream": False
                    },
                    timeout=30
                )
                resp.raise_for_status()
                command = resp.json().get("response", "").strip()
            else:
                # Formato OpenAI (/v1/chat/completions) como LM Studio
                resp = requests.post(
                    url,
                    json={
                        "model": model,
                        "messages": [
                            {"role": "user", "content": prompt}
                        ],
                        "temperature": 0.1
                    },
                    timeout=30
                )
                resp.raise_for_status()
                data = resp.json()
                choices = data.get("choices", [])
                if choices:
                    command = choices[0].get("message", {}).get("content", "").strip()
                else:
                    command = ""

            # Limpiar posibles delimitadores de código
            if command.startswith("```"):
                lines = command.splitlines()
                if len(lines) >= 2:
                    command = lines[1].strip()
            command = command.strip().strip('"').strip("'")
            return command

        except requests.exceptions.ConnectionError:
            return "ERROR_CONEXION_LLM"
        except Exception as e:
            print(f"Error consultando LLM: {e}")
            return "ERROR_LLM"

    def execute_command(self, command):
        """Ejecuta el comando en Fedora Workstation usando Bash"""
        if not command or command in ("CANCELAR", "ERROR_CONEXION_LLM", "ERROR_LLM"):
            return False, "Comando no ejecutado o cancelado"

        try:
            # Ejecutar con /bin/bash explícito de Fedora
            proc = subprocess.Popen(
                command,
                shell=True,
                executable="/bin/bash",
                stdout=subprocess.PIPE,
                stderr=subprocess.PIPE,
                text=True
            )
            return True, f"Ejecutando: {command}"
        except Exception as e:
            return False, f"Fallo al ejecutar: {e}"

    def send_notification(self, title, message):
        """Envía notificación nativa a GNOME"""
        if not self.config.get("enable_notifications", True):
            return
        try:
            subprocess.Popen(["notify-send", "-a", "No Hands PC", title, message])
        except Exception:
            pass

    def speak_feedback(self, text):
        """Reproduce voz sintetizada opcionalmente"""
        if not self.config.get("enable_tts", False) or not text:
            return
        try:
            subprocess.Popen(["espeak-ng", "-v", "es-la", text], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        except Exception:
            pass
