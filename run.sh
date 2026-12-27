#!/usr/bin/env bash
# Lanzador auto-contenible para Linux (solo prepara Faster-Whisper si se usa Modelo Local)
set -e

REAL_SCRIPT="$(readlink -f "${BASH_SOURCE[0]}")"
APP_DIR="$(cd "$(dirname "$REAL_SCRIPT")" && pwd)"

# Si se invoca desde dentro de un entorno Flatpak (ej. IDE), delegar al sistema anfitrión
if [ -f /.flatpak-info ] && command -v flatpak-spawn >/dev/null 2>&1; then
    exec flatpak-spawn --host "$REAL_SCRIPT" "$@"
fi

# Elegir intérprete con GTK4 + WebKit 6.0 + requests
GUI_PY="/usr/bin/python3"
VENV_DIR="${NOHANDSPC_VENV:-$HOME/.local/share/nohandspc/venv}"
if [ -x "$VENV_DIR/bin/python3" ] && "$VENV_DIR/bin/python3" -c "import gi, requests" >/dev/null 2>&1; then
    GUI_PY="$VENV_DIR/bin/python3"
fi

# Solo instalar Faster-Whisper aislado si el usuario configuró proveedor "local"
CONFIG_FILE="$HOME/.config/nohandspc/config.json"
USE_LOCAL=0
if [ -f "$CONFIG_FILE" ] && grep -q '"provider"[[:space:]]*:[[:space:]]*"local"' "$CONFIG_FILE"; then
    USE_LOCAL=1
fi

WHISPER_VENV="$HOME/.local/share/nohandspc/whisper-venv"
if [ "$USE_LOCAL" -eq 1 ] && ! "$GUI_PY" -c "import faster_whisper, numpy" >/dev/null 2>&1; then
    if [ ! -x "$WHISPER_VENV/bin/python3" ] || ! "$WHISPER_VENV/bin/python3" -c "import faster_whisper, numpy" >/dev/null 2>&1; then
        UV_BIN="$(command -v uv || true)"
        [ -z "$UV_BIN" ] && [ -x "$HOME/.hermes/bin/uv" ] && UV_BIN="$HOME/.hermes/bin/uv"
        if [ -n "$UV_BIN" ]; then
            notify-send -a "No Hands PC" "Preparando voz local..." "Instalando Faster-Whisper para el modo local..." 2>/dev/null || true
            mkdir -p "$(dirname "$WHISPER_VENV")"
            PY_VER="3.12"
            for v in 3.14 3.13 3.12 3.11; do
                if "$UV_BIN" python find "$v" >/dev/null 2>&1; then
                    PY_VER="$v"
                    break
                fi
            done
            "$UV_BIN" venv --python "$PY_VER" "$WHISPER_VENV" >/dev/null 2>&1 || true
            "$UV_BIN" pip install --python "$WHISPER_VENV/bin/python3" faster-whisper numpy >/dev/null 2>&1 || true
        fi
    fi
fi

exec "$GUI_PY" "$APP_DIR/main.py" "$@"
