import os
import shutil
import subprocess
from pathlib import Path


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


def register_gnome_shortcuts(custom_key: str = "<Super>v") -> bool:
    """
    Configura automáticamente en GNOME (Fedora Workstation) los botones físicos
    de Micrófono (XF86AudioMicMute), Grabación (XF86AudioRecord) y un atajo personalizado
    para activar/detener No Hands PC desde cualquier lugar del escritorio.
    """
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
        # 1. Liberar XF86AudioMicMute del muteador nativo de GNOME para que active el asistente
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

        # Asegurar que el micrófono en PipeWire no haya quedado muteado
        subprocess.run(
            ["wpctl", "set-mute", "@DEFAULT_AUDIO_SOURCE@", "0"],
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
        )

        # 2. Leer lista actual de custom-keybindings para no borrar atajos previos del usuario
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

        # 3. Configurar cada entrada
        for path, name, key_accel in bindings:
            target = f"{item_schema}:{path}"
            subprocess.run(["gsettings", "set", target, "name", name], check=False)
            subprocess.run(["gsettings", "set", target, "command", cmd], check=False)
            subprocess.run(["gsettings", "set", target, "binding", key_accel], check=False)

        # 4. Guardar la lista actualizada
        formatted_list = "[" + ", ".join(f"'{p}'" for p in existing) + "]"
        subprocess.run(
            ["gsettings", "set", base_schema, "custom-keybindings", formatted_list],
            check=False,
        )
        return True
    except Exception as e:
        print(f"Aviso al registrar atajos de GNOME: {e}")
        return False
