"""Capa unificada de proveedores IA: Antigravity (agy), Claude Code, Codex y Modelo Local."""

from __future__ import annotations

import glob
import json
import os
import re
import shutil
import subprocess
import time
from pathlib import Path
from typing import Any

from system_env import build_terminal_launch_argv

PROVIDER_META: dict[str, dict[str, Any]] = {
    "antigravity": {
        "id": "antigravity",
        "label": "Antigravity",
        "short": "AGY",
        "icon": "🛸",
        "binary": "agy",
        "login_cmd": "agy login",
        "logout_cmd": "agy logout",
        "install_hint": "Instala la CLI de Antigravity (agy) desde tu cuenta.",
        "voice_note": "Dictado local (Whisper) → Antigravity. Tus tokens solo se usan al interpretar la orden.",
        "native_voice_cmd": None,
        "native_voice_label": None,
        "default_models": [],
    },
    "claude": {
        "id": "claude",
        "label": "Claude Code",
        "short": "Claude",
        "icon": "✳️",
        "binary": "claude",
        "login_cmd": "claude auth login",
        "logout_cmd": "claude auth logout",
        "install_hint": "npm install -g @anthropic-ai/claude-code",
        "voice_note": "Dictado local (Whisper) → Claude Code, o abre /voice interactivo en terminal.",
        "native_voice_cmd": "claude",
        "native_voice_label": "Abrir Claude (/voice)",
        "default_models": ["sonnet", "opus", "haiku"],
    },
    "codex": {
        "id": "codex",
        "label": "Codex",
        "short": "Codex",
        "icon": "⬢",
        "binary": "codex",
        "login_cmd": "codex login",
        "logout_cmd": "codex logout",
        "install_hint": "npm install -g @openai/codex",
        "voice_note": "Dictado local (Whisper) → Codex CLI. No consume cuota durante la transcripción.",
        "native_voice_cmd": None,
        "native_voice_label": None,
        "default_models": [],
    },
    "local": {
        "id": "local",
        "label": "Modelo Local",
        "short": "Local",
        "icon": "🖥️",
        "binary": "ollama",
        "login_cmd": "",
        "logout_cmd": "",
        "install_hint": "Instala Ollama (ollama.com) o abre LM Studio con servidor local.",
        "voice_note": "100% offline: Whisper local + Ollama/LM Studio. Sin login ni costos.",
        "native_voice_cmd": None,
        "native_voice_label": None,
        "default_models": ["gemma4:latest"],
    },
}

PROVIDER_ORDER = ["antigravity", "claude", "codex", "local"]


def _extra_bin_dirs() -> list[str]:
    home = Path.home()
    dirs = [
        str(home / ".local" / "bin"),
        str(home / ".npm-global" / "bin"),
        str(home / ".cargo" / "bin"),
        str(home / ".volta" / "bin"),
        str(home / ".asdf" / "shims"),
        "/usr/local/bin",
        "/usr/bin",
    ]
    dirs.extend(sorted(glob.glob(str(home / ".nvm" / "versions" / "node" / "*" / "bin")), reverse=True))
    return dirs


def find_cli(name: str) -> str | None:
    """Encuentra el binario incluso cuando el proceso arranca desde .desktop/autostart con PATH mínimo."""
    found = shutil.which(name)
    if found:
        return found
    for d in _extra_bin_dirs():
        candidate = os.path.join(d, name)
        if os.path.isfile(candidate) and os.access(candidate, os.X_OK):
            return candidate
    return None


def _run_cli(args: list[str], timeout: int = 12) -> tuple[int, str, str]:
    env = os.environ.copy()
    existing_path = env.get("PATH", "")
    extra = [d for d in _extra_bin_dirs() if d not in existing_path.split(":")]
    if extra:
        env["PATH"] = ":".join([existing_path, *extra]).strip(":")
    try:
        proc = subprocess.run(
            args,
            capture_output=True,
            text=True,
            timeout=timeout,
            env=env,
        )
        return proc.returncode, (proc.stdout or "").strip(), (proc.stderr or "").strip()
    except subprocess.TimeoutExpired:
        return 124, "", f"Tiempo de espera agotado ({timeout}s)"
    except FileNotFoundError:
        return 127, "", "Ejecutable no encontrado"
    except Exception as e:
        return 1, "", str(e)


def _strip_code_fences(text: str) -> str:
    s = (text or "").strip()
    if s.startswith("```"):
        lines = [ln for ln in s.splitlines() if not ln.strip().startswith("```")]
        if lines:
            s = lines[0].strip() if len(lines) == 1 else "\n".join(lines).strip()
    # Si devolvió varias líneas, quedarse con la primera no vacía si parece comando único
    non_empty = [ln.strip() for ln in s.splitlines() if ln.strip()]
    if len(non_empty) == 1:
        s = non_empty[0]
    return s.strip().strip("`").strip('"').strip("'") if s.startswith(("`", '"', "'")) and s.endswith(("`", '"', "'")) else s.strip()


def _detect_local_backends(config: dict[str, Any]) -> dict[str, Any]:
    """Detecta Ollama y LM Studio locales sin bloquear la UI."""
    import requests

    ollama_base = (config.get("ollama_url") or "http://localhost:11434/api/generate").strip()
    if "/api/" in ollama_base:
        ollama_host = ollama_base.split("/api/")[0].rstrip("/")
    elif "/v1/" in ollama_base:
        ollama_host = ollama_base.split("/v1/")[0].rstrip("/")
    else:
        ollama_host = ollama_base.rstrip("/")

    lmstudio_host = (config.get("lmstudio_url") or "http://localhost:1234/v1/chat/completions").strip()
    if "/v1/" in lmstudio_host:
        lmstudio_host = lmstudio_host.split("/v1/")[0].rstrip("/")
    else:
        lmstudio_host = lmstudio_host.rstrip("/")

    # Si el usuario apuntó ollama_url a otro host OpenAI-compatible (ej. LM Studio / llama.cpp), probarlo también
    ollama_models: list[str] = []
    ollama_ok = False
    try:
        r = requests.get(f"{ollama_host}/api/tags", timeout=1.5)
        if r.ok:
            ollama_ok = True
            for m in r.json().get("models", []):
                name = m.get("name") or m.get("model")
                if name:
                    ollama_models.append(name)
    except Exception:
        pass

    lm_models: list[str] = []
    lm_ok = False
    for host in dict.fromkeys([lmstudio_host, ollama_host]):
        if host == ollama_host and ollama_ok:
            continue
        try:
            r = requests.get(f"{host}/v1/models", timeout=1.5)
            if r.ok:
                lm_ok = True
                for m in r.json().get("data", []):
                    mid = m.get("id")
                    if mid:
                        lm_models.append(mid)
                lmstudio_host = host
                break
        except Exception:
            continue

    return {
        "ollama_ok": ollama_ok,
        "ollama_host": ollama_host,
        "ollama_models": ollama_models,
        "lmstudio_ok": lm_ok,
        "lmstudio_host": lmstudio_host,
        "lmstudio_models": lm_models,
        "all_models": ollama_models + [m for m in lm_models if m not in ollama_models],
        "ollama_bin": find_cli("ollama"),
    }


def check_provider_status(provider_id: str, config: dict[str, Any]) -> dict[str, Any]:
    """Verifica instalación y estado de sesión usando exclusivamente los comandos oficiales."""
    meta = PROVIDER_META.get(provider_id, PROVIDER_META["local"])
    result: dict[str, Any] = {
        "id": meta["id"],
        "label": meta["label"],
        "short": meta["short"],
        "icon": meta["icon"],
        "installed": False,
        "logged_in": False,
        "binary_path": None,
        "auth_label": "No disponible",
        "account_hint": "",
        "install_hint": meta["install_hint"],
        "voice_note": meta["voice_note"],
        "native_voice_available": False,
        "native_voice_label": meta.get("native_voice_label"),
        "models": list(meta["default_models"]),
        "local_backend": None,
        "error": "",
    }

    if provider_id == "local":
        info = _detect_local_backends(config)
        result["installed"] = bool(info["ollama_bin"] or info["ollama_ok"] or info["lmstudio_ok"])
        result["local_backend"] = "ollama" if info["ollama_ok"] else ("lmstudio" if info["lmstudio_ok"] else None)
        result["models"] = info["all_models"] or [config.get("ollama_model", "gemma4:latest")]
        if info["ollama_ok"]:
            result["logged_in"] = True
            result["auth_label"] = "Ollama activo"
            result["account_hint"] = f"{len(info['ollama_models'])} modelo(s) local(es)"
        elif info["lmstudio_ok"]:
            result["logged_in"] = True
            result["auth_label"] = "LM Studio activo"
            result["account_hint"] = f"{len(info['lmstudio_models'])} modelo(s) local(es)"
        elif info["ollama_bin"]:
            result["logged_in"] = False
            result["auth_label"] = "Ollama detenido"
            result["account_hint"] = "Inicia Ollama (ollama serve)"
        else:
            result["logged_in"] = False
            result["auth_label"] = "Sin servidor local"
            result["account_hint"] = "Instala Ollama o LM Studio"
        return result

    cli = find_cli(meta["binary"])
    result["binary_path"] = cli
    if not cli:
        result["auth_label"] = "CLI no instalada"
        return result

    result["installed"] = True
    result["native_voice_available"] = bool(meta.get("native_voice_cmd"))

    if provider_id == "antigravity":
        rc, out, err = _run_cli([cli, "login", "--status"], timeout=8)
        combined = f"{out}\n{err}".strip()
        if rc == 0:
            result["logged_in"] = True
            result["auth_label"] = "Conectado"
            result["account_hint"] = _extract_account_hint(combined) or "Sesión Antigravity activa"
        else:
            result["logged_in"] = False
            result["auth_label"] = "Sin sesión"
            result["account_hint"] = "Haz clic en Iniciar sesión"
            result["error"] = combined[:160]
        return result

    if provider_id == "claude":
        rc, out, err = _run_cli([cli, "auth", "status"], timeout=8)
        combined = f"{out}\n{err}".strip()
        parsed = _try_parse_json(out)
        if parsed is not None:
            logged = bool(parsed.get("loggedIn") or parsed.get("authenticated") or rc == 0)
            result["logged_in"] = logged
            result["auth_label"] = "Conectado" if logged else "Sin sesión"
            hint = parsed.get("email") or parsed.get("authMethod") or parsed.get("subscriptionType") or ""
            result["account_hint"] = str(hint) if hint else ("Sesión Claude activa" if logged else "Haz clic en Iniciar sesión")
        elif rc == 0:
            result["logged_in"] = True
            result["auth_label"] = "Conectado"
            result["account_hint"] = _extract_account_hint(combined) or "Sesión Claude activa"
        else:
            result["logged_in"] = False
            result["auth_label"] = "Sin sesión"
            result["account_hint"] = "Haz clic en Iniciar sesión"
            result["error"] = combined[:160]
        return result

    if provider_id == "codex":
        rc, out, err = _run_cli([cli, "login", "status"], timeout=8)
        combined = f"{out}\n{err}".strip()
        low = combined.lower()
        if rc == 0 and "not logged in" not in low and "no autenticado" not in low:
            result["logged_in"] = True
            result["auth_label"] = "Conectado"
            result["account_hint"] = _extract_account_hint(combined) or combined.splitlines()[0][:60] if combined else "Sesión Codex activa"
        else:
            result["logged_in"] = False
            result["auth_label"] = "Sin sesión"
            result["account_hint"] = "Haz clic en Iniciar sesión"
            result["error"] = combined[:160]
        return result

    return result


def check_all_providers(config: dict[str, Any]) -> list[dict[str, Any]]:
    return [check_provider_status(pid, config) for pid in PROVIDER_ORDER]


def list_provider_models(provider_id: str, config: dict[str, Any]) -> list[str]:
    if provider_id == "local":
        info = _detect_local_backends(config)
        return info["all_models"] or [config.get("ollama_model", "gemma4:latest")]

    if provider_id == "antigravity":
        cli = find_cli("agy")
        if not cli:
            return []
        rc, out, _ = _run_cli([cli, "models"], timeout=20)
        if rc != 0 or not out:
            return []
        models: list[str] = []
        # `agy models` puede emitir frames de spinner separados por '\r'
        for chunk in re.split(r"[\r\n]+", out):
            clean = chunk.strip().lstrip("⠋⠙⠹⠸⠼⠴⠦⠧⠇⠏-*•").strip()
            if not clean:
                continue
            low = clean.lower()
            if low.startswith(("fetching", "available", "usage", "model", "name", "─", "=")):
                continue
            token = clean.split()[0].strip(",:")
            if re.match(r"^[a-z0-9][a-z0-9._-]{2,}$", token) and token not in models:
                models.append(token)
        return models[:35]

    return list(PROVIDER_META.get(provider_id, {}).get("default_models", []))


def launch_provider_login(provider_id: str) -> tuple[bool, str]:
    """Abre el login oficial del proveedor en la terminal del usuario (cero copia de credenciales)."""
    meta = PROVIDER_META.get(provider_id)
    if not meta:
        return False, "Proveedor desconocido"
    if provider_id == "local":
        ollama = find_cli("ollama")
        if not ollama:
            return False, meta["install_hint"]
        argv = build_terminal_launch_argv("ollama serve", title="No Hands PC — Ollama")
        if not argv:
            return False, "No se encontró una terminal para iniciar Ollama."
        subprocess.Popen(argv, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        return True, "Iniciando servidor local Ollama..."

    cli = find_cli(meta["binary"])
    if not cli:
        return False, f"No se encontró '{meta['binary']}'. Instálalo primero: {meta['install_hint']}"

    cmd_map = {
        "antigravity": f'"{cli}" login',
        "claude": f'"{cli}" auth login',
        "codex": f'"{cli}" login',
    }
    login_cmd = cmd_map[provider_id]
    argv = build_terminal_launch_argv(login_cmd, title=f"No Hands PC — Login {meta['label']}")
    if not argv:
        return False, f"No se encontró una terminal gráfica. Ejecuta en tu terminal: {login_cmd}"

    try:
        subprocess.Popen(argv, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        return True, f"Se abrió el inicio de sesión de {meta['label']}. Al terminar, se detectará automáticamente."
    except Exception as e:
        return False, f"No se pudo abrir la terminal: {e}"


def logout_provider(provider_id: str) -> tuple[bool, str]:
    meta = PROVIDER_META.get(provider_id)
    if not meta or provider_id == "local":
        return False, "El modelo local no requiere cerrar sesión."
    cli = find_cli(meta["binary"])
    if not cli:
        return False, "CLI no instalada."

    args_map = {
        "antigravity": [cli, "logout"],
        "claude": [cli, "auth", "logout"],
        "codex": [cli, "logout"],
    }
    rc, out, err = _run_cli(args_map[provider_id], timeout=12)
    if rc == 0:
        return True, f"Sesión de {meta['label']} cerrada."
    return False, (err or out or "No se pudo cerrar sesión.").strip()[:180]


def launch_native_voice(provider_id: str) -> tuple[bool, str]:
    """Abre la sesión interactiva de voz nativa si la CLI del proveedor la soporta (ej. Claude /voice)."""
    meta = PROVIDER_META.get(provider_id)
    if not meta or not meta.get("native_voice_cmd"):
        return False, "Este proveedor usa el dictado local (Faster-Whisper) integrado."
    cli = find_cli(meta["binary"])
    if not cli:
        return False, f"Instala {meta['label']} primero: {meta['install_hint']}"
    if provider_id == "claude":
        cmd = f'echo "Usa /voice dentro de Claude Code para dictar directamente."; echo ""; "{cli}"'
        argv = build_terminal_launch_argv(cmd, title="No Hands PC — Claude Voice")
        if argv:
            subprocess.Popen(argv, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
            return True, "Abriendo Claude Code. Escribe /voice para activar su dictado nativo."
    return False, "No se encontró una terminal para abrir la sesión de voz."


def fetch_provider_quota(provider_id: str, config: dict[str, Any]) -> dict[str, Any]:
    """Consulta la cuota real disponible desde la CLI oficial cuando existe."""
    meta = PROVIDER_META.get(provider_id, PROVIDER_META["local"])
    if provider_id == "local":
        info = _detect_local_backends(config)
        return {
            "provider": "local",
            "label": meta["label"],
            "quota_source": "unlimited_local",
            "status_text": "100% Local · Sin límites de suscripción ni costo por token",
            "items": [],
            "raw_text": "",
            "available": info["ollama_ok"] or info["lmstudio_ok"],
        }

    cli = find_cli(meta["binary"])
    if not cli:
        return {
            "provider": provider_id,
            "label": meta["label"],
            "quota_source": "unavailable",
            "status_text": f"CLI de {meta['label']} no instalada",
            "items": [],
            "raw_text": "",
            "available": False,
        }

    if provider_id == "antigravity":
        rc, out, err = _run_cli([cli, "usage", "--json"], timeout=15)
        if rc == 0 and out:
            parsed = _try_parse_json(out)
            if parsed is not None:
                items = _flatten_quota_items(parsed)
                return {
                    "provider": "antigravity",
                    "label": meta["label"],
                    "quota_source": "provider_cli",
                    "status_text": "Cuota obtenida en vivo desde `agy usage --json`",
                    "items": items,
                    "raw_text": json.dumps(parsed, ensure_ascii=False, indent=2)[:1500],
                    "available": True,
                }
            return {
                "provider": "antigravity",
                "label": meta["label"],
                "quota_source": "provider_cli",
                "status_text": "Cuota obtenida desde `agy usage`",
                "items": [],
                "raw_text": out[:1500],
                "available": True,
            }
        # Reintentar salida texto plano si --json falló por flags
        rc2, out2, err2 = _run_cli([cli, "usage"], timeout=15)
        if rc2 == 0 and out2:
            return {
                "provider": "antigravity",
                "label": meta["label"],
                "quota_source": "provider_cli",
                "status_text": "Cuota obtenida desde `agy usage`",
                "items": [],
                "raw_text": out2[:1500],
                "available": True,
            }
        return {
            "provider": "antigravity",
            "label": meta["label"],
            "quota_source": "error",
            "status_text": (err or err2 or "Inicia sesión para consultar la cuota").splitlines()[0][:140],
            "items": [],
            "raw_text": "",
            "available": False,
        }

    if provider_id == "claude":
        return {
            "provider": "claude",
            "label": meta["label"],
            "quota_source": "local_ledger",
            "status_text": "Claude Code CLI reporta tokens y costo real por cada orden ejecutada (sin porcentaje global de suscripción vía CLI).",
            "items": [],
            "raw_text": "",
            "available": True,
        }

    if provider_id == "codex":
        return {
            "provider": "codex",
            "label": meta["label"],
            "quota_source": "local_ledger",
            "status_text": "Codex CLI reporta tokens reales por cada orden (`codex exec --json`). El saldo global se consulta en tu cuenta de ChatGPT/OpenAI.",
            "items": [],
            "raw_text": "",
            "available": True,
        }

    return {
        "provider": provider_id,
        "label": meta["label"],
        "quota_source": "unavailable",
        "status_text": "Sin información de cuota disponible",
        "items": [],
        "raw_text": "",
        "available": False,
    }


def generate_command(prompt: str, provider_id: str, config: dict[str, Any]) -> dict[str, Any]:
    """Ejecuta una consulta al proveedor activo y devuelve respuesta y métricas reales."""
    meta = PROVIDER_META.get(provider_id, PROVIDER_META["local"])
    model = (config.get(f"model_{provider_id}") or "").strip()
    if provider_id == "local" and not model:
        model = (config.get("ollama_model") or "gemma4:latest").strip()

    t0 = time.monotonic()
    base = {
        "ok": False,
        "text": "",
        "error": "",
        "error_kind": "unknown",
        "provider": provider_id,
        "provider_label": meta["label"],
        "model": model or "default",
        "duration_ms": 0,
        "usage": {},
        "raw_meta": {},
    }

    if provider_id == "local":
        res = _generate_local(prompt, model, config)
    elif provider_id == "antigravity":
        res = _generate_antigravity(prompt, model)
    elif provider_id == "claude":
        res = _generate_claude(prompt, model)
    elif provider_id == "codex":
        res = _generate_codex(prompt, model)
    else:
        res = {"error": f"Proveedor desconocido: {provider_id}", "error_kind": "unknown"}

    base.update(res)
    base["duration_ms"] = int((time.monotonic() - t0) * 1000)
    if base.get("text"):
        base["text"] = _strip_code_fences(base["text"])
    return base


def _generate_local(prompt: str, model: str, config: dict[str, Any]) -> dict[str, Any]:
    import requests

    url = (config.get("ollama_url") or "http://localhost:11434/api/generate").strip()
    info = _detect_local_backends(config)

    # Auto-seleccionar LM Studio si Ollama no responde y LM Studio sí está activo
    use_openai = "/v1/chat/completions" in url or (not info["ollama_ok"] and info["lmstudio_ok"])
    if use_openai:
        if "/v1/chat/completions" not in url:
            url = f"{info['lmstudio_host']}/v1/chat/completions"
        if info["lmstudio_models"] and model not in info["lmstudio_models"]:
            model = info["lmstudio_models"][0]
    else:
        if "/api/generate" not in url:
            url = f"{info['ollama_host']}/api/generate"
        if info["ollama_models"] and model not in info["ollama_models"]:
            model = info["ollama_models"][0]

    try:
        if not use_openai:
            resp = requests.post(
                url,
                json={"model": model, "prompt": prompt, "stream": False, "options": {"temperature": 0.1}},
                timeout=45,
            )
            resp.raise_for_status()
            data = resp.json()
            inp = data.get("prompt_eval_count")
            out = data.get("eval_count")
            tot = (int(inp or 0) + int(out or 0)) if (inp is not None or out is not None) else None
            return {
                "ok": True,
                "text": data.get("response", ""),
                "model": model,
                "usage": {
                    "input_tokens": int(inp) if inp is not None else None,
                    "output_tokens": int(out) if out is not None else None,
                    "total_tokens": tot,
                    "cost_usd": 0.0,
                },
                "raw_meta": {"backend": "ollama", "url": url},
            }

        resp = requests.post(
            url,
            json={
                "model": model,
                "messages": [{"role": "user", "content": prompt}],
                "temperature": 0.1,
            },
            timeout=45,
        )
        resp.raise_for_status()
        data = resp.json()
        choices = data.get("choices") or []
        text = choices[0].get("message", {}).get("content", "") if choices else ""
        u = data.get("usage") or {}
        return {
            "ok": True,
            "text": text,
            "model": model,
            "usage": {
                "input_tokens": u.get("prompt_tokens"),
                "output_tokens": u.get("completion_tokens"),
                "total_tokens": u.get("total_tokens"),
                "cost_usd": 0.0,
            },
            "raw_meta": {"backend": "openai_local", "url": url},
        }
    except requests.exceptions.ConnectionError:
        return {
            "ok": False,
            "error": "No se detectó Ollama ni LM Studio encendido.",
            "error_kind": "network",
        }
    except requests.exceptions.Timeout:
        return {
            "ok": False,
            "error": "El modelo local tardó demasiado en responder.",
            "error_kind": "timeout",
        }
    except Exception as e:
        return {"ok": False, "error": str(e)[:220], "error_kind": "unknown"}


def _generate_antigravity(prompt: str, model: str) -> dict[str, Any]:
    cli = find_cli("agy")
    if not cli:
        return {
            "ok": False,
            "error": "CLI de Antigravity (agy) no instalada.",
            "error_kind": "not_installed",
        }

    args = [cli, "-p", prompt, "--output-format", "json", "--disable-slash-commands", "--print-timeout", "45s"]
    if model and model != "default":
        args.extend(["--model", model])

    rc, out, err = _run_cli(args, timeout=55)
    combined = f"{out}\n{err}".strip()
    if rc != 0:
        return _classify_cli_error(rc, combined, "Antigravity")

    parsed = _try_parse_json(out)
    if parsed is not None:
        text = (
            parsed.get("result")
            or parsed.get("response")
            or parsed.get("text")
            or parsed.get("content")
            or ""
        )
        if isinstance(text, dict):
            text = text.get("text") or json.dumps(text, ensure_ascii=False)
        usage = _extract_usage(parsed)
        return {
            "ok": bool(text),
            "text": str(text),
            "model": str(parsed.get("model") or model or "default"),
            "usage": usage,
            "raw_meta": {"backend": "agy", "keys": sorted(parsed.keys())[:10]},
            "error": "" if text else "Respuesta vacía de Antigravity",
        }

    return {
        "ok": bool(out),
        "text": out,
        "model": model or "default",
        "usage": {},
        "raw_meta": {"backend": "agy", "format": "text"},
        "error": "" if out else "Respuesta vacía de Antigravity",
    }


def _generate_claude(prompt: str, model: str) -> dict[str, Any]:
    cli = find_cli("claude")
    if not cli:
        return {
            "ok": False,
            "error": "CLI de Claude Code no instalada.",
            "error_kind": "not_installed",
        }

    args = [cli, "-p", prompt, "--output-format", "json", "--max-turns", "1"]
    if model and model != "default":
        args.extend(["--model", model])

    rc, out, err = _run_cli(args, timeout=55)
    combined = f"{out}\n{err}".strip()
    if rc != 0:
        return _classify_cli_error(rc, combined, "Claude Code")

    parsed = _try_parse_json(out)
    if parsed is not None:
        text = parsed.get("result") or parsed.get("text") or ""
        usage = _extract_usage(parsed)
        return {
            "ok": bool(text),
            "text": str(text),
            "model": str(parsed.get("model") or model or "default"),
            "usage": usage,
            "raw_meta": {
                "backend": "claude",
                "session_id": parsed.get("session_id"),
                "num_turns": parsed.get("num_turns"),
            },
            "error": "" if text else "Respuesta vacía de Claude Code",
        }

    return {
        "ok": bool(out),
        "text": out,
        "model": model or "default",
        "usage": {},
        "raw_meta": {"backend": "claude", "format": "text"},
        "error": "" if out else "Respuesta vacía de Claude Code",
    }


def _generate_codex(prompt: str, model: str) -> dict[str, Any]:
    cli = find_cli("codex")
    if not cli:
        return {
            "ok": False,
            "error": "CLI de Codex no instalada.",
            "error_kind": "not_installed",
        }

    args = [cli, "exec", "--json", "--ephemeral", "--sandbox", "read-only"]
    if model and model != "default":
        args.extend(["-m", model])
    args.append(prompt)

    rc, out, err = _run_cli(args, timeout=60)
    combined = f"{out}\n{err}".strip()
    if rc != 0 and not out:
        return _classify_cli_error(rc, combined, "Codex")

    # Parsear JSONL emitido por `codex exec --json`
    final_text = ""
    usage: dict[str, Any] = {}
    events = 0
    for line in out.splitlines():
        line = line.strip()
        if not line.startswith("{"):
            continue
        ev = _try_parse_json(line)
        if not ev:
            continue
        events += 1
        ev_type = ev.get("type", "")
        if ev_type == "item.completed":
            item = ev.get("item") or {}
            if item.get("type") in ("agent_message", "message"):
                t = item.get("text") or ""
                if not t and isinstance(item.get("content"), list):
                    t = " ".join(
                        c.get("text", "") for c in item["content"] if isinstance(c, dict)
                    ).strip()
                if t:
                    final_text = t
        elif ev_type == "turn.completed":
            u = ev.get("usage")
            if isinstance(u, dict):
                usage = _extract_usage({"usage": u})

    if not final_text and rc != 0:
        return _classify_cli_error(rc, combined, "Codex")
    if not final_text:
        final_text = out

    return {
        "ok": bool(final_text),
        "text": str(final_text),
        "model": model or "default",
        "usage": usage,
        "raw_meta": {"backend": "codex", "events": events},
        "error": "" if final_text else "Respuesta vacía de Codex",
    }


def _classify_cli_error(rc: int, text: str, label: str) -> dict[str, Any]:
    low = (text or "").lower()
    if rc == 124:
        return {"ok": False, "error": f"{label} tardó demasiado en responder.", "error_kind": "timeout"}
    if any(k in low for k in ("not signed in", "not logged in", "login", "unauthorized", "auth", "401")):
        return {
            "ok": False,
            "error": f"Sesión de {label} vencida o no iniciada. Pulsa Iniciar sesión.",
            "error_kind": "not_logged_in",
        }
    if any(k in low for k in ("rate limit", "quota", "429", "exceeded")):
        return {
            "ok": False,
            "error": f"Límite de cuota alcanzado en {label}.",
            "error_kind": "rate_limit",
        }
    first_line = next((ln.strip() for ln in text.splitlines() if ln.strip()), f"Error ({rc}) en {label}")
    return {"ok": False, "error": first_line[:220], "error_kind": "unknown"}


def _try_parse_json(raw: str) -> dict[str, Any] | None:
    s = (raw or "").strip()
    if not s:
        return None
    try:
        data = json.loads(s)
        return data if isinstance(data, dict) else None
    except Exception:
        # Intentar extraer último objeto JSON válido si hubo ruido previo
        m = re.search(r"(\{[\s\S]*\})\s*$", s)
        if m:
            try:
                data = json.loads(m.group(1))
                return data if isinstance(data, dict) else None
            except Exception:
                return None
    return None


def _extract_usage(parsed: dict[str, Any]) -> dict[str, Any]:
    u = parsed.get("usage") if isinstance(parsed.get("usage"), dict) else {}
    inp = u.get("input_tokens", u.get("prompt_tokens"))
    out = u.get("output_tokens", u.get("completion_tokens"))
    cached = u.get("cached_input_tokens", u.get("cache_read_input_tokens", u.get("cache_read_tokens")))
    thinking = u.get("thinking_tokens")
    tot = u.get("total_tokens")
    if tot is None and (isinstance(inp, (int, float)) or isinstance(out, (int, float))):
        tot = int(inp or 0) + int(out or 0)
    cost = parsed.get("total_cost_usd", parsed.get("cost_usd", u.get("cost_usd")))
    result: dict[str, Any] = {}
    if isinstance(inp, (int, float)):
        result["input_tokens"] = int(inp)
    if isinstance(out, (int, float)):
        result["output_tokens"] = int(out)
    if isinstance(cached, (int, float)):
        result["cached_tokens"] = int(cached)
    if isinstance(thinking, (int, float)) and thinking > 0:
        result["thinking_tokens"] = int(thinking)
    if isinstance(tot, (int, float)):
        result["total_tokens"] = int(tot)
    if isinstance(cost, (int, float)):
        result["cost_usd"] = round(float(cost), 6)
    return result


def _extract_account_hint(text: str) -> str:
    m = re.search(r"[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}", text or "")
    return m.group(0) if m else ""


def _flatten_quota_items(obj: Any, prefix: str = "") -> list[dict[str, Any]]:
    """Convierte la salida JSON de `agy usage --json` en barras limpias de cuota restante/usada."""
    items: list[dict[str, Any]] = []
    if isinstance(obj, dict):
        # Esquema oficial de `agy usage --json`: command.data.groups[].buckets[]
        groups = (
            obj.get("command", {}).get("data", {}).get("groups")
            if isinstance(obj.get("command"), dict) and isinstance(obj["command"].get("data"), dict)
            else None
        )
        if isinstance(groups, list) and groups:
            win_labels = {"weekly": "Semanal", "5h": "5 horas", "daily": "Diario", "monthly": "Mensual"}
            for grp in groups:
                if not isinstance(grp, dict):
                    continue
                g_name = str(grp.get("name") or "Cuota")
                for b in grp.get("buckets") or []:
                    if not isinstance(b, dict):
                        continue
                    rem_frac = b.get("remaining_fraction")
                    win_raw = str(b.get("window") or b.get("name") or "")
                    win_lbl = win_labels.get(win_raw.lower(), win_raw or "Límite")
                    entry: dict[str, Any] = {"label": f"{g_name} · {win_lbl}"}
                    if isinstance(rem_frac, (int, float)):
                        rem_pct = round(float(rem_frac) * 100.0, 1)
                        used_pct = round(max(0.0, 100.0 - rem_pct), 1)
                        entry["remaining_pct"] = rem_pct
                        entry["used_pct"] = used_pct
                        entry["detail"] = f"{rem_pct:.0f}% restante" if rem_pct == int(rem_pct) else f"{rem_pct:.1f}% restante"
                    reset_t = b.get("reset_time") or b.get("reset_at") or ""
                    if reset_t:
                        entry["reset"] = str(reset_t).replace("T", " ").replace("Z", " UTC")
                    items.append(entry)
            if items:
                return items[:18]

        # Fallback genérico para otros esquemas JSON
        for k, v in obj.items():
            label = f"{prefix}{k}" if not prefix else f"{prefix} · {k}"
            if isinstance(v, dict):
                pct = v.get("percent_used") or v.get("used_percent") or v.get("percentage")
                rem = v.get("remaining_percent") or v.get("remaining_fraction")
                used = v.get("used")
                limit = v.get("limit") or v.get("total")
                reset = v.get("reset_at") or v.get("resets_at") or v.get("reset")
                if any(x is not None for x in (pct, rem, used, limit)):
                    entry = {"label": label}
                    if isinstance(rem, (int, float)):
                        entry["remaining_pct"] = round(float(rem * 100 if 0 <= rem <= 1 and "fraction" in str(v.keys()) else rem), 1)
                    if isinstance(pct, (int, float)):
                        entry["used_pct"] = round(float(pct), 1)
                    elif used is not None and isinstance(limit, (int, float)) and limit > 0:
                        entry["used_pct"] = round(float(used) / float(limit) * 100, 1)
                    if used is not None and limit is not None:
                        entry["detail"] = f"{used} / {limit}"
                    elif entry.get("remaining_pct") is not None:
                        entry["detail"] = f"{entry['remaining_pct']}% restante"
                    elif entry.get("used_pct") is not None:
                        entry["detail"] = f"{entry['used_pct']}% usado"
                    if reset:
                        entry["reset"] = str(reset)
                    items.append(entry)
                else:
                    items.extend(_flatten_quota_items(v, label))
            elif isinstance(v, list):
                for idx, elem in enumerate(v[:12]):
                    if isinstance(elem, dict):
                        el_label = elem.get("name") or elem.get("model") or elem.get("bucket") or elem.get("label") or f"{label} #{idx+1}"
                        items.extend(_flatten_quota_items({str(el_label): elem}))
            elif isinstance(v, (int, float, str, bool)) and v != "":
                items.append({"label": label, "detail": str(v)})
    return items[:18]
