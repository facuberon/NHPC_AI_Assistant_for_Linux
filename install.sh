#!/usr/bin/env bash
# Instalador universal en 1 comando para cualquier distribución Linux (sin root)
set -e

PROJECT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
INSTALL_DIR="$HOME/.local/share/nohandspc"
BIN_DIR="$HOME/.local/bin"
APP_DIR="$HOME/.local/share/applications"
ICON_DIR="$HOME/.local/share/icons/hicolor/scalable/apps"
AUTOSTART_DIR="$HOME/.config/autostart"
GNOME_EXT_UUID="nohandspc-indicator@nohandspc.com"
GNOME_EXT_DEST="$HOME/.local/share/gnome-shell/extensions/$GNOME_EXT_UUID"

echo "=========================================================="
echo "  No Hands PC v2.0.0 — Instalador Linux"
echo "=========================================================="

mkdir -p "$INSTALL_DIR" "$BIN_DIR" "$APP_DIR" "$ICON_DIR" "$AUTOSTART_DIR"

# Limpiar archivos obsoletos de instalaciones anteriores
rm -f "$INSTALL_DIR/server.py" "$INSTALL_DIR/config.json"
[ -L "$INSTALL_DIR/.venv" ] && [ ! -e "$INSTALL_DIR/.venv" ] && rm -f "$INSTALL_DIR/.venv"

cp "$PROJECT_DIR/main.py" \
   "$PROJECT_DIR/engine.py" \
   "$PROJECT_DIR/whisper_worker.py" \
   "$PROJECT_DIR/providers.py" \
   "$PROJECT_DIR/system_env.py" \
   "$PROJECT_DIR/usage_store.py" \
   "$PROJECT_DIR/tray.py" \
   "$PROJECT_DIR/assistant_ui.py" \
   "$PROJECT_DIR/shortcuts.py" \
   "$PROJECT_DIR/run.sh" \
   "$PROJECT_DIR/nohandspc.svg" \
   "$PROJECT_DIR/README.md" \
   "$INSTALL_DIR/"

if [ -d "$PROJECT_DIR/gnome-extension" ]; then
    rm -rf "$INSTALL_DIR/gnome-extension"
    cp -r "$PROJECT_DIR/gnome-extension" "$INSTALL_DIR/gnome-extension"
fi

chmod +x "$INSTALL_DIR/run.sh" "$INSTALL_DIR/main.py" "$INSTALL_DIR/whisper_worker.py"
ln -sf "$INSTALL_DIR/run.sh" "$BIN_DIR/nohandspc"
cp "$INSTALL_DIR/nohandspc.svg" "$ICON_DIR/nohandspc.svg"

cat << DESKTOP > "$APP_DIR/com.nohandspc.assistant.desktop"
[Desktop Entry]
Name=No Hands PC
Comment=Asistente de voz Linux con Antigravity, Claude Code, Codex y modelos locales
Exec=$BIN_DIR/nohandspc
Icon=$ICON_DIR/nohandspc.svg
Terminal=false
Type=Application
Categories=Utility;AudioVideo;Audio;
StartupNotify=false
Actions=ToggleMic;Activity;Usage;

[Desktop Action ToggleMic]
Name=Hablar / Detener (Toggle Mic)
Exec=$BIN_DIR/nohandspc --toggle-mic

[Desktop Action Activity]
Name=Ver actividad en vivo
Exec=$BIN_DIR/nohandspc --tab activity

[Desktop Action Usage]
Name=Ver consumo y cuota
Exec=$BIN_DIR/nohandspc --tab usage
DESKTOP

cat << AUTOSTART > "$AUTOSTART_DIR/com.nohandspc.assistant.desktop"
[Desktop Entry]
Name=No Hands PC (Panel superior)
Comment=Inicia No Hands PC en el panel superior listo para usar con tu voz
Exec=$BIN_DIR/nohandspc --background
Icon=$ICON_DIR/nohandspc.svg
Terminal=false
Type=Application
X-GNOME-Autostart-enabled=true
AUTOSTART

update-desktop-database "$APP_DIR" 2>/dev/null || true

# Instalar extensión nativa junto al reloj en GNOME
if [ -d "$INSTALL_DIR/gnome-extension/$GNOME_EXT_UUID" ] && echo "${XDG_CURRENT_DESKTOP:-}" | grep -iqE "gnome|ubuntu|pop"; then
    if command -v gnome-extensions >/dev/null 2>&1; then
        TMP_EXT="$(mktemp -d)"
        if gnome-extensions pack "$INSTALL_DIR/gnome-extension/$GNOME_EXT_UUID" --force -o "$TMP_EXT" >/dev/null 2>&1; then
            gnome-extensions install --force "$TMP_EXT"/*.shell-extension.zip >/dev/null 2>&1 || true
        else
            mkdir -p "$(dirname "$GNOME_EXT_DEST")"
            rm -rf "$GNOME_EXT_DEST"
            cp -r "$INSTALL_DIR/gnome-extension/$GNOME_EXT_UUID" "$GNOME_EXT_DEST"
        fi
        rm -rf "$TMP_EXT"
        gnome-extensions enable "$GNOME_EXT_UUID" >/dev/null 2>&1 || true
    else
        mkdir -p "$(dirname "$GNOME_EXT_DEST")"
        rm -rf "$GNOME_EXT_DEST"
        cp -r "$INSTALL_DIR/gnome-extension/$GNOME_EXT_UUID" "$GNOME_EXT_DEST"
    fi
    python3 -c "import sys; sys.path.insert(0, '$INSTALL_DIR'); from tray import _preenable_gnome_extension_gsettings; _preenable_gnome_extension_gsettings()" 2>/dev/null || true
    echo "Indicador nativo GNOME pre-activado ($GNOME_EXT_UUID)."
fi

python3 "$INSTALL_DIR/shortcuts.py" 2>/dev/null || true

echo ""
echo "Instalación completada en: $INSTALL_DIR"
echo "Ejecuta 'nohandspc' (o pulsa Record / Super+V)."
