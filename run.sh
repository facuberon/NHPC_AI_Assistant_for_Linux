#!/usr/bin/env bash
# Lanzador auto-contenible de No Hands PC para Linux / Fedora Workstation
set -e

REAL_SCRIPT="$(readlink -f "${BASH_SOURCE[0]}")"
APP_DIR="$(cd "$(dirname "$REAL_SCRIPT")" && pwd)"

# Si se invoca desde dentro de un entorno Flatpak (ej. IDE), delegar al sistema anfitrión
if [ -f /.flatpak-info ] && command -v flatpak-spawn >/dev/null 2>&1; then
    exec flatpak-spawn --host "$REAL_SCRIPT" "$@"
fi

VENV_DIR="${NOHANDSPC_VENV:-$HOME/.local/share/nohandspc/venv}"

# Si existe un .venv local en la carpeta del proyecto, usarlo preferentemente
if [ -d "$APP_DIR/.venv" ] && [ -x "$APP_DIR/.venv/bin/python3" ]; then
    VENV_DIR="$APP_DIR/.venv"
fi

# Auto-bootstrap en la primera ejecución si el entorno aún no existe
if [ ! -x "$VENV_DIR/bin/python3" ]; then
    mkdir -p "$(dirname "$VENV_DIR")"
    notify-send -a "No Hands PC" "Inicializando entorno por primera vez..." "Preparando motor Faster-Whisper local..." 2>/dev/null || true
    if command -v uv >/dev/null 2>&1; then
        uv venv --python /usr/bin/python3 --system-site-packages "$VENV_DIR"
        uv pip install --python "$VENV_DIR/bin/python3" faster-whisper requests numpy
    elif [ -x "$HOME/.hermes/bin/uv" ]; then
        "$HOME/.hermes/bin/uv" venv --python /usr/bin/python3 --system-site-packages "$VENV_DIR"
        "$HOME/.hermes/bin/uv" pip install --python "$VENV_DIR/bin/python3" faster-whisper requests numpy
    else
        /usr/bin/python3 -m venv --system-site-packages "$VENV_DIR"
        "$VENV_DIR/bin/pip" install --upgrade pip
        "$VENV_DIR/bin/pip" install faster-whisper requests numpy
    fi
fi

exec "$VENV_DIR/bin/python3" "$APP_DIR/main.py" "$@"
