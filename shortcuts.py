"""Registro seguro de atajos globales en Linux (GNOME automático + guía para KDE/XFCE/Hyprland)."""

from __future__ import annotations

import os
import shutil
import subprocess
from pathlib import Path
from typing import Any


def get_launcher_command() -> str:
    """Devuelve el comando ejecutable instalado para invocar el toggle del micrófono."""
    user_bin = Path.home() / ".local" / "bin" / "nohandspc"
    if user_bin.exists():
        return f"{user_bin} --toggle-mic"
    if shutil.which("nohandspc"):
        return "nohandspc --toggle-mic"
    opt_bin = Path("/opt/nohandspc/run.sh")
    if opt_bin.exists():
        return f"{opt_bin} --toggle-mic"
    local_run = Path(__file__).resolve().parent / "run.sh"
    return f'"{local_run}" --toggle-mic'


def register_desktop_shortcuts(custom_key: str = "<Super>v") -> dict[str, Any]:
    """Registra atajos globales en GNOME; en otros escritorios devuelve guía clara sin tocar nada."""
    desktop_raw = (
        os.environ.get("XDG_CURRENT_DESKTOP")
        or os.environ.get("DESKTOP_SESSION")
        or ""
    ).lower()
    is_gnome = any(k in desktop_raw for k in ("gnome", "ubuntu", "pop"))
    cmd = get_launcher_command()

    if not is_gnome:
        return {
            "ok": False,
            "auto": False,
            "command": cmd,
            "message": f"En tu escritorio, asigna tu tecla preferida a: {cmd}",
        }

    ok = register_gnome_shortcuts(custom_key)
    return {
        "ok": ok,
        "auto": True,
        "command": cmd,
        "message": (
            f"Atajos activos en GNOME: Micrófono, Record y {custom_key or '<Super>v'}"
            if ok
            else f"No se pudo escribir en gsettings. Asigna manualmente: {cmd}"
        ),
    }


def register_gnome_shortcuts(custom_key: str = "<Super>v") -> bool:
    """Configura automáticamente en GNOME los botones de Micrófono, Record y el atajo personalizado."""
    if not shutil.which("gsettings"):
        return False

    cmd = get_launcher_command()
    base_schema = "org.gnome.settings-daemon.plugins.media-keys"
    item_schema = "org.gnome.settings-daemon.plugins.media-keys.custom-keybinding"

    bindings = [
        (
            "/org/gnome/settings-daemon/plugins/media-keys/custom-keybindings/nohandspc-mic/",
            "No Hands PC — Botón Micrófono",
            "XF86AudioMicMute",
        ),
        (
            "/org/gnome/settings-daemon/plugins/media-keys/custom-keybindings/nohandspc-record/",
            "No Hands PC — Botón Record",
            "XF86AudioRecord",
        ),
        (
            "/org/gnome/settings-daemon/plugins/media-keys/custom-keybindings/nohandspc-custom/",
            "No Hands PC — Atajo Personalizado",
            custom_key or "<Super>v",
        ),
    ]

    try:
        # Verificar que el esquema existe (evita errores en sistemas sin gnome-settings-daemon)
        chk = subprocess.run(
            ["gsettings", "list-keys", base_schema],
            capture_output=True,
            text=True,
        )
        if chk.returncode != 0:
            return False

        subprocess.run(
            ["gsettings", "set", base_schema, "mic-mute", "['']"],
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
        )
        subprocess.run(
            ["gsettings", "set", base_schema, "mic-mute-static", "['']"],
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
        )

        if shutil.which("wpctl"):
            subprocess.run(
                ["wpctl", "set-mute", "@DEFAULT_AUDIO_SOURCE@", "0"],
                stdout=subprocess.DEVNULL,
                stderr=subprocess.DEVNULL,
            )

        res = subprocess.run(
            ["gsettings", "get", base_schema, "custom-keybindings"],
            capture_output=True,
            text=True,
        )
        raw = res.stdout.strip()
        existing = []
        if raw and not raw.startswith("@as []") and raw != "[]":
            inner = raw.strip("[]")
            for part in inner.split(","):
                p = part.strip().strip("'").strip('"')
                if p:
                    existing.append(p)

        for path, _, _ in bindings:
            if path not in existing:
                existing.append(path)

        for path, name, key_accel in bindings:
            target = f"{item_schema}:{path}"
            subprocess.run(["gsettings", "set", target, "name", name], check=False)
            subprocess.run(["gsettings", "set", target, "command", cmd], check=False)
            subprocess.run(["gsettings", "set", target, "binding", key_accel], check=False)

        formatted_list = "[" + ", ".join(f"'{p}'" for p in existing) + "]"
        subprocess.run(
            ["gsettings", "set", base_schema, "custom-keybindings", formatted_list],
            check=False,
        )
        return True
    except Exception as e:
        print(f"Aviso al registrar atajos de GNOME: {e}")
        return False


if __name__ == "__main__":
    print(register_desktop_shortcuts()["message"])
