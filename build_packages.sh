#!/usr/bin/env bash
# Generador de paquetes descargables (.rpm y .run autoinstalable) para No Hands PC v2.0.0
set -e

PROJECT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
DIST_DIR="$PROJECT_DIR/dist"
VERSION="2.0.0"

mkdir -p "$DIST_DIR"

echo "[1/2] Construyendo instalador universal (.run)..."

PAYLOAD_DIR="$(mktemp -d)"
mkdir -p "$PAYLOAD_DIR/nohandspc"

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
   "$PAYLOAD_DIR/nohandspc/"

if [ -d "$PROJECT_DIR/gnome-extension" ]; then
    cp -r "$PROJECT_DIR/gnome-extension" "$PAYLOAD_DIR/nohandspc/gnome-extension"
fi

chmod +x "$PAYLOAD_DIR/nohandspc/run.sh" "$PAYLOAD_DIR/nohandspc/main.py" "$PAYLOAD_DIR/nohandspc/whisper_worker.py"

TARBALL="$PAYLOAD_DIR/payload.tar.gz"
tar -czf "$TARBALL" -C "$PAYLOAD_DIR" nohandspc

RUN_INSTALLER="$DIST_DIR/NoHandsPC-${VERSION}-Linux-x86_64.run"

cat << 'EOF' > "$RUN_INSTALLER"
#!/usr/bin/env bash
set -e

echo "=========================================================="
echo "  No Hands PC v2.0.0 — Instalador Linux Universal"
echo "=========================================================="

INSTALL_DIR="$HOME/.local/share/nohandspc"
BIN_DIR="$HOME/.local/bin"
APP_DIR="$HOME/.local/share/applications"
ICON_DIR="$HOME/.local/share/icons/hicolor/scalable/apps"
AUTOSTART_DIR="$HOME/.config/autostart"
GNOME_EXT_UUID="nohandspc-indicator@nohandspc.com"
GNOME_EXT_DEST="$HOME/.local/share/gnome-shell/extensions/$GNOME_EXT_UUID"

mkdir -p "$INSTALL_DIR" "$BIN_DIR" "$APP_DIR" "$ICON_DIR" "$AUTOSTART_DIR"
rm -f "$INSTALL_DIR/server.py" "$INSTALL_DIR/config.json"

ARCHIVE_LINE=$(awk '/^__ARCHIVE_BELOW__/ {print NR + 1; exit 0; }' "$0")
tail -n+$ARCHIVE_LINE "$0" | tar -xz -C "$HOME/.local/share/"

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
fi

python3 "$INSTALL_DIR/shortcuts.py" 2>/dev/null || true

echo "Instalación completada en: $INSTALL_DIR"
echo "Ejecuta 'nohandspc' o pulsa Record / Super+V."
exit 0
__ARCHIVE_BELOW__
EOF

cat "$TARBALL" >> "$RUN_INSTALLER"
chmod +x "$RUN_INSTALLER"
rm -rf "$PAYLOAD_DIR"

echo "Creado: $RUN_INSTALLER"

if command -v rpmbuild >/dev/null 2>&1; then
    echo "[2/2] Construyendo paquete Fedora (.rpm)..."
    RPM_TOP="$(mktemp -d)"
    RPM_TMP="$(mktemp -d)"
    mkdir -p "$RPM_TOP"/{BUILD,RPMS,SOURCES,SPECS,SRPMS}

    SRC_DIR="$RPM_TOP/nohandspc-$VERSION"
    mkdir -p "$SRC_DIR"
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
       "$SRC_DIR/"
    if [ -d "$PROJECT_DIR/gnome-extension" ]; then
        cp -r "$PROJECT_DIR/gnome-extension" "$SRC_DIR/gnome-extension"
    fi

    tar -czf "$RPM_TOP/SOURCES/nohandspc-$VERSION.tar.gz" -C "$RPM_TOP" "nohandspc-$VERSION"

    cat << SPEC > "$RPM_TOP/SPECS/nohandspc.spec"
Name:           nohandspc
Version:        $VERSION
Release:        1%{?dist}
Summary:        Asistente de voz Linux con login 1-clic, panel superior, actividad y consumo
License:        MIT
BuildArch:      noarch
Source0:        nohandspc-%{version}.tar.gz
Requires:       python3, python3-gobject, gtk4, libadwaita, webkitgtk6.0, pipewire-utils, libnotify, espeak-ng, python3-requests

%description
Asistente de control del sistema por voz para Linux con interfaz Dynamic Island,
login guardado con Antigravity, Claude Code, Codex o modelos locales (Ollama/LM Studio),
indicador en panel superior, seguimiento en vivo de actividad y panel de consumo.

%prep
%setup -q

%install
mkdir -p %{buildroot}/opt/nohandspc
mkdir -p %{buildroot}/usr/bin
mkdir -p %{buildroot}/usr/share/applications
mkdir -p %{buildroot}/usr/share/icons/hicolor/scalable/apps
mkdir -p %{buildroot}/etc/xdg/autostart

cp -r main.py engine.py whisper_worker.py providers.py system_env.py usage_store.py tray.py assistant_ui.py shortcuts.py run.sh nohandspc.svg README.md %{buildroot}/opt/nohandspc/
if [ -d gnome-extension ]; then
    cp -r gnome-extension %{buildroot}/opt/nohandspc/
fi
chmod +x %{buildroot}/opt/nohandspc/run.sh %{buildroot}/opt/nohandspc/main.py %{buildroot}/opt/nohandspc/whisper_worker.py
ln -s /opt/nohandspc/run.sh %{buildroot}/usr/bin/nohandspc
cp nohandspc.svg %{buildroot}/usr/share/icons/hicolor/scalable/apps/nohandspc.svg

cat << 'EOF_DESK' > %{buildroot}/usr/share/applications/com.nohandspc.assistant.desktop
[Desktop Entry]
Name=No Hands PC
Comment=Asistente de voz Linux con Antigravity, Claude Code, Codex y modelos locales
Exec=/usr/bin/nohandspc
Icon=nohandspc
Terminal=false
Type=Application
Categories=Utility;AudioVideo;Audio;
StartupNotify=false
EOF_DESK

cat << 'EOF_AUTO' > %{buildroot}/etc/xdg/autostart/com.nohandspc.assistant.desktop
[Desktop Entry]
Name=No Hands PC (Panel superior)
Comment=Inicia No Hands PC en el panel superior listo para usar con tu voz
Exec=/usr/bin/nohandspc --background
Icon=nohandspc
Terminal=false
Type=Application
X-GNOME-Autostart-enabled=true
EOF_AUTO

%files
/opt/nohandspc
/usr/bin/nohandspc
/usr/share/applications/com.nohandspc.assistant.desktop
/usr/share/icons/hicolor/scalable/apps/nohandspc.svg
/etc/xdg/autostart/com.nohandspc.assistant.desktop
SPEC

    rpmbuild --define "_topdir $RPM_TOP" --define "_tmppath $RPM_TMP" -bb "$RPM_TOP/SPECS/nohandspc.spec" >/dev/null
    find "$RPM_TOP/RPMS" -name "*.rpm" -exec cp {} "$DIST_DIR/NoHandsPC-${VERSION}-Fedora.noarch.rpm" \;
    rm -rf "$RPM_TOP" "$RPM_TMP"
    echo "Creado: $DIST_DIR/NoHandsPC-${VERSION}-Fedora.noarch.rpm"
fi
