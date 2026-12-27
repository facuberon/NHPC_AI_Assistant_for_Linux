"""Detección del entorno Linux, generación de prompts adaptativos y validación de seguridad."""

from __future__ import annotations

import os
import re
import shutil
from pathlib import Path
from typing import Any


def read_os_release() -> dict[str, str]:
    data: dict[str, str] = {}
    for path in (Path("/etc/os-release"), Path("/usr/lib/os-release")):
        if path.exists():
            try:
                for line in path.read_text(encoding="utf-8", errors="ignore").splitlines():
                    line = line.strip()
                    if not line or line.startswith("#") or "=" not in line:
                        continue
                    k, v = line.split("=", 1)
                    data[k.strip()] = v.strip().strip('"').strip("'")
                break
            except OSError:
                continue
    return data


def _first_available(candidates: list[tuple[str, str]]) -> tuple[str | None, str]:
    for binary, launch_cmd in candidates:
        if shutil.which(binary):
            return binary, launch_cmd
    return None, ""


def detect_linux_env() -> dict[str, Any]:
    """Detecta distribución, escritorio, sesión, audio y apps nativas del usuario."""
    os_rel = read_os_release()
    distro_id = os_rel.get("ID", "linux").lower()
    distro_name = os_rel.get("PRETTY_NAME") or os_rel.get("NAME") or "Linux"

    desktop_raw = (
        os.environ.get("XDG_CURRENT_DESKTOP")
        or os.environ.get("DESKTOP_SESSION")
        or ""
    ).lower()

    if "gnome" in desktop_raw or "ubuntu" in desktop_raw or "pop" in desktop_raw:
        desktop = "gnome"
        desktop_label = "GNOME"
    elif "kde" in desktop_raw or "plasma" in desktop_raw:
        desktop = "kde"
        desktop_label = "KDE Plasma"
    elif "xfce" in desktop_raw:
        desktop = "xfce"
        desktop_label = "XFCE"
    elif "cinnamon" in desktop_raw:
        desktop = "cinnamon"
        desktop_label = "Cinnamon"
    elif "hyprland" in desktop_raw:
        desktop = "hyprland"
        desktop_label = "Hyprland"
    elif "sway" in desktop_raw:
        desktop = "sway"
        desktop_label = "Sway"
    elif "cosmic" in desktop_raw:
        desktop = "cosmic"
        desktop_label = "COSMIC"
    else:
        desktop = "generic"
        desktop_label = desktop_raw.upper() if desktop_raw else "Linux"

    session_type = os.environ.get("XDG_SESSION_TYPE", "unknown").lower()

    # Audio
    if shutil.which("wpctl"):
        audio_backend = "pipewire"
        vol_up = "wpctl set-volume @DEFAULT_AUDIO_SINK@ 5%+"
        vol_down = "wpctl set-volume @DEFAULT_AUDIO_SINK@ 5%-"
        vol_set_tpl = "wpctl set-volume @DEFAULT_AUDIO_SINK@ {pct}%"
        vol_mute = "wpctl set-mute @DEFAULT_AUDIO_SINK@ toggle"
    elif shutil.which("pactl"):
        audio_backend = "pulseaudio"
        vol_up = "pactl set-sink-volume @DEFAULT_SINK@ +5%"
        vol_down = "pactl set-sink-volume @DEFAULT_SINK@ -5%"
        vol_set_tpl = "pactl set-sink-volume @DEFAULT_SINK@ {pct}%"
        vol_mute = "pactl set-sink-mute @DEFAULT_SINK@ toggle"
    else:
        audio_backend = "alsa"
        vol_up = "amixer set Master 5%+"
        vol_down = "amixer set Master 5%-"
        vol_set_tpl = "amixer set Master {pct}%"
        vol_mute = "amixer set Master toggle"

    # Grabación de micrófono
    if shutil.which("pw-record"):
        recorder = "pw-record"
    elif shutil.which("arecord"):
        recorder = "arecord"
    else:
        recorder = None

    # Terminal, archivos, navegador, editor, monitor, configuración, captura
    term_bin, term_cmd = _first_available([
        ("ptyxis", "ptyxis &"),
        ("kgx", "kgx &"),
        ("gnome-terminal", "gnome-terminal &"),
        ("konsole", "konsole &"),
        ("xfce4-terminal", "xfce4-terminal &"),
        ("kitty", "kitty &"),
        ("alacritty", "alacritty &"),
        ("foot", "foot &"),
        ("tilix", "tilix &"),
        ("wezterm", "wezterm &"),
        ("xterm", "xterm &"),
    ])

    fm_bin, fm_cmd = _first_available([
        ("nautilus", "nautilus &"),
        ("dolphin", "dolphin &"),
        ("nemo", "nemo &"),
        ("thunar", "thunar &"),
        ("pcmanfm", "pcmanfm &"),
        ("xdg-open", 'xdg-open "$HOME" &'),
    ])

    editor_bin, editor_cmd = _first_available([
        ("gnome-text-editor", "gnome-text-editor &"),
        ("gedit", "gedit &"),
        ("kate", "kate &"),
        ("mousepad", "mousepad &"),
        ("kwrite", "kwrite &"),
    ])

    monitor_bin, monitor_cmd = _first_available([
        ("gnome-system-monitor", "gnome-system-monitor &"),
        ("plasma-systemmonitor", "plasma-systemmonitor &"),
        ("xfce4-taskmanager", "xfce4-taskmanager &"),
        ("missioncenter", "missioncenter &"),
    ])

    settings_bin, settings_cmd = _first_available([
        ("gnome-control-center", "gnome-control-center &"),
        ("systemsettings", "systemsettings &"),
        ("xfce4-settings-manager", "xfce4-settings-manager &"),
        ("cinnamon-settings", "cinnamon-settings &"),
    ])

    calc_bin, calc_cmd = _first_available([
        ("gnome-calculator", "gnome-calculator &"),
        ("kcalc", "kcalc &"),
        ("galculator", "galculator &"),
    ])

    shot_bin, shot_cmd = _first_available([
        ("gnome-screenshot", "gnome-screenshot -i &"),
        ("spectacle", "spectacle &"),
        ("flameshot", "flameshot gui &"),
        ("xfce4-screenshooter", "xfce4-screenshooter &"),
    ])

    has_playerctl = bool(shutil.which("playerctl"))
    has_espeak = bool(shutil.which("espeak-ng"))
    has_notify_send = bool(shutil.which("notify-send"))

    # Acciones rápidas adaptadas al entorno del usuario (iconos semánticos SVG)
    quick_actions = [
        {"label": "Vol +", "icon": "vol_up", "title": "Sube el volumen", "cmd": vol_up},
        {"label": "Vol -", "icon": "vol_down", "title": "Baja el volumen", "cmd": vol_down},
        {"label": "Mute", "icon": "mute", "title": "Silenciar audio", "cmd": vol_mute},
    ]
    if has_playerctl:
        quick_actions.extend([
            {"label": "Media", "icon": "media", "title": "Play / Pause", "cmd": "playerctl play-pause"},
            {"label": "Sig.", "icon": "next", "title": "Siguiente pista", "cmd": "playerctl next"},
        ])
    if term_cmd:
        quick_actions.append({"label": "Terminal", "icon": "terminal", "title": "Abrir terminal", "cmd": term_cmd})
    if fm_cmd:
        quick_actions.append({"label": "Archivos", "icon": "files", "title": "Abrir archivos", "cmd": fm_cmd})
    quick_actions.append({"label": "Bloquear", "icon": "lock", "title": "Bloquear pantalla", "cmd": "loginctl lock-session"})

    return {
        "distro_id": distro_id,
        "distro_name": distro_name,
        "desktop": desktop,
        "desktop_label": desktop_label,
        "session_type": session_type,
        "audio_backend": audio_backend,
        "recorder": recorder,
        "vol_up": vol_up,
        "vol_down": vol_down,
        "vol_set_tpl": vol_set_tpl,
        "vol_mute": vol_mute,
        "has_playerctl": has_playerctl,
        "has_espeak": has_espeak,
        "has_notify_send": has_notify_send,
        "terminal_bin": term_bin,
        "terminal_cmd": term_cmd,
        "file_manager_bin": fm_bin,
        "file_manager_cmd": fm_cmd,
        "editor_cmd": editor_cmd,
        "monitor_cmd": monitor_cmd,
        "settings_cmd": settings_cmd,
        "calc_cmd": calc_cmd,
        "screenshot_cmd": shot_cmd,
        "quick_actions": quick_actions,
        "summary_badge": f"{distro_name.split()[0]} · {desktop_label}",
    }


def build_terminal_launch_argv(command_str: str, title: str = "No Hands PC — Login") -> list[str] | None:
    """Construye el argv para abrir un comando interactivo en la terminal instalada del usuario."""
    bash_wrapped = f'{command_str}; echo ""; echo "Presiona Enter para cerrar..."; read -r _'
    for candidate in (
        ("ptyxis", ["ptyxis", "--title", title, "--", "bash", "-lc", bash_wrapped]),
        ("kgx", ["kgx", "--title", title, "--", "bash", "-lc", bash_wrapped]),
        ("gnome-terminal", ["gnome-terminal", "--title", title, "--", "bash", "-lc", bash_wrapped]),
        ("konsole", ["konsole", "-e", "bash", "-lc", bash_wrapped]),
        ("xfce4-terminal", ["xfce4-terminal", "--title", title, "-e", f"bash -lc '{bash_wrapped.replace(chr(39), chr(39)+chr(34)+chr(39)+chr(34)+chr(39))}'"]),
        ("kitty", ["kitty", "--title", title, "bash", "-lc", bash_wrapped]),
        ("alacritty", ["alacritty", "-t", title, "-e", "bash", "-lc", bash_wrapped]),
        ("foot", ["foot", "-T", title, "bash", "-lc", bash_wrapped]),
        ("tilix", ["tilix", "-e", "bash", "-lc", bash_wrapped]),
        ("xterm", ["xterm", "-T", title, "-e", "bash", "-lc", bash_wrapped]),
    ):
        if shutil.which(candidate[0]):
            return candidate[1]
    return None


def build_system_prompt(user_text: str, env: dict[str, Any]) -> str:
    """Construye un prompt del sistema adaptado a la distro y escritorio Linux reales."""
    fm_example = f'{env["file_manager_bin"]} "$HOME/Downloads" &' if env.get("file_manager_bin") else 'xdg-open "$HOME/Downloads" &'
    lines = [
        f'Eres un asistente de control del sistema por voz para Linux ({env["distro_name"]}, escritorio {env["desktop_label"]}, sesión {env["session_type"]}).',
        f'El usuario dijo: "{user_text}"',
        "",
        "Tu ÚNICA misión es traducir esta orden a un único comando ejecutable de Bash para este sistema.",
        "",
        "Herramientas detectadas en este equipo:",
        f'- Audio ({env["audio_backend"]}):',
        f'  * Subir volumen: {env["vol_up"]}',
        f'  * Bajar volumen: {env["vol_down"]}',
        f'  * Volumen exacto: {env["vol_set_tpl"].format(pct="50")}',
        f'  * Silenciar/activar: {env["vol_mute"]}',
    ]
    if env.get("has_playerctl"):
        lines.extend([
            "- Multimedia (playerctl): playerctl play-pause | playerctl next | playerctl previous",
        ])
    lines.append("- Aplicaciones (añade ' &' al final para no bloquear):")
    if env.get("terminal_cmd"):
        lines.append(f'  * Terminal: {env["terminal_cmd"]}')
    if env.get("file_manager_cmd"):
        lines.append(f'  * Archivos: {env["file_manager_cmd"]} (ej. {fm_example})')
    lines.append('  * URLs o sitios web: xdg-open "https://..." &')
    if env.get("editor_cmd"):
        lines.append(f'  * Editor de texto: {env["editor_cmd"]}')
    if env.get("monitor_cmd"):
        lines.append(f'  * Monitor del sistema: {env["monitor_cmd"]}')
    if env.get("settings_cmd"):
        lines.append(f'  * Configuración del sistema: {env["settings_cmd"]}')
    if env.get("calc_cmd"):
        lines.append(f'  * Calculadora: {env["calc_cmd"]}')
    if env.get("screenshot_cmd"):
        lines.append(f'  * Captura de pantalla: {env["screenshot_cmd"]}')
    lines.extend([
        "- Sesión y notificaciones:",
        "  * Bloquear pantalla: loginctl lock-session",
        "  * Suspender: systemctl suspend",
        '  * Notificación: notify-send "Título" "Mensaje"',
        "",
        "Reglas estrictas de salida:",
        "1. Usa siempre $HOME o ~ para carpetas del usuario.",
        "2. Responde ÚNICAMENTE con una sola línea: el comando Bash exacto.",
        "3. NO incluyas explicaciones, NO uses markdown, NO uses bloques ```, NO pongas comillas envolviendo todo.",
        "4. Si abre una app gráfica, añade ' &' al final.",
        "5. Si es charla sin acción concreta, es ambiguo, o pide algo destructivo/peligroso (borrar archivos, formatear, sudo, curl|sh), responde ÚNICAMENTE: CANCELAR",
    ])
    return "\n".join(lines)


def build_audio_system_prompt(wav_path: str, env: dict[str, Any]) -> str:
    """Construye un prompt multimodal para que el propio harness escuche el WAV y devuelva JSON {transcript, command}."""
    fm_example = f'{env["file_manager_bin"]} "$HOME/Downloads" &' if env.get("file_manager_bin") else 'xdg-open "$HOME/Downloads" &'
    lines = [
        f'Eres un asistente de control por voz para Linux ({env["distro_name"]}, escritorio {env["desktop_label"]}, sesión {env["session_type"]}).',
        f'Escucha el archivo de audio grabado por el usuario en: {wav_path}',
        "",
        "Haz dos cosas en un único objeto JSON con las claves exactas `transcript` y `command`:",
        "1. `transcript`: transcribe exactamente la frase hablada por el usuario (en su idioma original).",
        "2. `command`: traduce esa orden a un único comando ejecutable de Bash para este equipo.",
        "",
        "Herramientas detectadas en este equipo:",
        f'- Audio ({env["audio_backend"]}): subir `{env["vol_up"]}`, bajar `{env["vol_down"]}`, exacto `{env["vol_set_tpl"].format(pct="50")}`, silenciar `{env["vol_mute"]}`.',
    ]
    if env.get("has_playerctl"):
        lines.append("- Multimedia: `playerctl play-pause`, `playerctl next`, `playerctl previous`.")
    apps = []
    if env.get("terminal_cmd"):
        apps.append(f'terminal `{env["terminal_cmd"]}`')
    if env.get("file_manager_cmd"):
        apps.append(f'archivos `{env["file_manager_cmd"]}` (ej. `{fm_example}`)')
    apps.append('URLs `xdg-open "https://..." &`')
    if env.get("editor_cmd"):
        apps.append(f'editor `{env["editor_cmd"]}`')
    if env.get("monitor_cmd"):
        apps.append(f'monitor `{env["monitor_cmd"]}`')
    if env.get("settings_cmd"):
        apps.append(f'ajustes `{env["settings_cmd"]}`')
    if env.get("calc_cmd"):
        apps.append(f'calculadora `{env["calc_cmd"]}`')
    if env.get("screenshot_cmd"):
        apps.append(f'captura `{env["screenshot_cmd"]}`')
    lines.append("- Aplicaciones (añade ` &` al final): " + ", ".join(apps) + ".")
    lines.extend([
        "- Sesión: bloquear `loginctl lock-session`, suspender `systemctl suspend`.",
        "",
        "Reglas estrictas:",
        "- Usa $HOME o ~ para rutas de usuario.",
        "- `command` debe ser una sola línea sin markdown ni bloques de código.",
        "- Si el audio no tiene voz clara, es charla sin acción de sistema, o pide algo destructivo (rm -rf /, formatear, curl|sh), devuelve `command`: \"CANCELAR\".",
    ])
    return "\n".join(lines)


# Guardrails reales de seguridad
_BLOCKED_PATTERNS: list[tuple[re.Pattern[str], str]] = [
    (re.compile(r"\brm\s+-[a-zA-Z]*r[a-zA-Z]*f?[a-zA-Z]*\s+(/($|\s)|/\*|\$HOME/?($|\s)|~/?($|\s))"), "Intento de borrado recursivo crítico"),
    (re.compile(r"\bmkfs(\.[a-zA-Z0-9]+)?\b"), "Formateo de sistema de archivos bloqueado"),
    (re.compile(r"\bdd\b.*\bof=/dev/"), "Escritura directa en dispositivo de bloque bloqueada"),
    (re.compile(r">\s*/dev/(sd|nvme|hd|mmcblk|vd)[a-z0-9]*"), "Redirección destructiva a disco bloqueada"),
    (re.compile(r":\(\)\s*\{\s*:\|:&\s*\};:"), "Fork bomb detectada"),
    (re.compile(r"\b(curl|wget)\b.*\|\s*(sh|bash|zsh|python)"), "Descarga y ejecución remota bloqueada"),
    (re.compile(r"\bchmod\s+-R\s+777\s+/"), "Cambio peligroso de permisos raíz bloqueado"),
    (re.compile(r"\b(mv|cp)\b.*\s+(/boot|/etc/passwd|/etc/shadow)\b"), "Modificación crítica del sistema bloqueada"),
]

_CONFIRM_PATTERNS: list[tuple[re.Pattern[str], str]] = [
    (re.compile(r"\bsudo\b"), "Requiere privilegios de administrador (sudo)"),
    (re.compile(r"\bsystemctl\s+(poweroff|reboot|halt|suspend|hibernate)\b"), "Acción de energía o reinicio del equipo"),
    (re.compile(r"\b(shutdown|reboot|poweroff)\b"), "Acción de energía o reinicio del equipo"),
    (re.compile(r"\brm\s+"), "Eliminación de archivos o carpetas"),
    (re.compile(r"\b(dnf|apt|apt-get|pacman|zypper)\s+(remove|erase|purge|uninstall|-R)\b"), "Desinstalación de paquetes"),
    (re.compile(r"\bflatpak\s+uninstall\b"), "Desinstalación de aplicación Flatpak"),
    (re.compile(r"\bkillall\b|\bpkill\s+-9\b"), "Cierre forzado de procesos"),
]


def validate_command(command: str) -> tuple[str, str]:
    """
    Valida un comando generado por el LLM.
    Retorna (status, reason):
      - ('blocked', motivo)       -> No ejecutar nunca
      - ('needs_confirm', motivo) -> Pedir confirmación de 1 clic al usuario
      - ('safe', 'OK')            -> Seguro para ejecutar directamente
    """
    cmd = (command or "").strip()
    if not cmd:
        return "blocked", "Comando vacío"
    if "\n" in cmd or "\r" in cmd:
        return "blocked", "Múltiples líneas no permitidas"

    for pat, reason in _BLOCKED_PATTERNS:
        if pat.search(cmd):
            return "blocked", reason

    for pat, reason in _CONFIRM_PATTERNS:
        if pat.search(cmd):
            return "needs_confirm", reason

    return "safe", "Validado sin riesgos críticos"
