#!/usr/bin/env bash
# Generador de paquetes descargables (.rpm y .run autoinstalable) para No Hands PC
set -e

PROJECT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
DIST_DIR="$PROJECT_DIR/dist"
VERSION="1.0.0"

mkdir -p "$DIST_DIR"

echo "📦 [1/2] Construyendo instalador universal auto-extraíble (.run)..."

PAYLOAD_DIR="$(mktemp -d)"
mkdir -p "$PAYLOAD_DIR/nohandspc"

cp "$PROJECT_DIR/main.py" \
   "$PROJECT_DIR/engine.py" \
   "$PROJECT_DIR/assistant_ui.py" \
   "$PROJECT_DIR/server.py" \
   "$PROJECT_DIR/shortcuts.py" \
   "$PROJECT_DIR/config.json" \
   "$PROJECT_DIR/run.sh" \
   "$PROJECT_DIR/nohandspc.svg" \
   "$PROJECT_DIR/README.md" \
   "$PAYLOAD_DIR/nohandspc/"

chmod +x "$PAYLOAD_DIR/nohandspc/run.sh"

TARBALL="$PAYLOAD_DIR/payload.tar.gz"
tar -czf "$TARBALL" -C "$PAYLOAD_DIR" nohandspc

RUN_INSTALLER="$DIST_DIR/NoHandsPC-${VERSION}-Linux-x86_64.run"

cat << 'EOF' > "$RUN_INSTALLER"
#!/usr/bin/env bash
set -e

echo "=========================================================="
echo "  🎙️ Instalador de No Hands PC v1.0.0 (Fedora / Linux)   "
echo "=========================================================="

INSTALL_DIR="$HOME/.local/share/nohandspc"
BIN_DIR="$HOME/.local/bin"
APP_DIR="$HOME/.local/share/applications"
ICON_DIR="$HOME/.local/share/icons/hicolor/scalable/apps"
AUTOSTART_DIR="$HOME/.config/autostart"

mkdir -p "$INSTALL_DIR" "$BIN_DIR" "$APP_DIR" "$ICON_DIR" "$AUTOSTART_DIR"

ARCHIVE_LINE=$(awk '/^__ARCHIVE_BELOW__/ {print NR + 1; exit 0; }' "$0")
tail -n+$ARCHIVE_LINE "$0" | tar -xz -C "$HOME/.local/share/"

chmod +x "$INSTALL_DIR/run.sh" "$INSTALL_DIR/main.py"
ln -sf "$INSTALL_DIR/run.sh" "$BIN_DIR/nohandspc"
cp "$INSTALL_DIR/nohandspc.svg" "$ICON_DIR/nohandspc.svg"

cat << DESKTOP > "$APP_DIR/com.nohandspc.assistant.desktop"
[Desktop Entry]
Name=No Hands PC
Comment=Asistente de control por voz estilo Coucou para Fedora Workstation
Exec=$BIN_DIR/nohandspc
Icon=$ICON_DIR/nohandspc.svg
Terminal=false
Type=Application
Categories=Utility;AudioVideo;Audio;
StartupNotify=false
Actions=ToggleMic;

[Desktop Action ToggleMic]
Name=Hablar / Detener (Toggle Mic)
Exec=$BIN_DIR/nohandspc --toggle-mic
DESKTOP

cat << AUTOSTART > "$AUTOSTART_DIR/com.nohandspc.assistant.desktop"
[Desktop Entry]
Name=No Hands PC (Background Listener)
Comment=Escucha el botón de Micrófono / Record del teclado
Exec=$BIN_DIR/nohandspc --background
Icon=$ICON_DIR/nohandspc.svg
Terminal=false
Type=Application
X-GNOME-Autostart-enabled=true
AUTOSTART

update-desktop-database "$APP_DIR" 2>/dev/null || true

# Configurar automáticamente las teclas físicas de Micrófono y Record en GNOME
python3 "$INSTALL_DIR/shortcuts.py" 2>/dev/null || true
python3 -c "import sys; sys.path.insert(0, '$INSTALL_DIR'); from shortcuts import register_gnome_shortcuts; register_gnome_shortcuts()" 2>/dev/null || true

echo "✅ Instalación completada en: $INSTALL_DIR"
echo "🎹 Teclas activadas globalmente:"
echo "   • Botón de Micrófono del teclado (XF86AudioMicMute)"
echo "   • Botón Record del teclado (XF86AudioRecord)"
echo "   • Atajo rápido: Super + V"
echo "🚀 Puedes presionar tu botón de Micrófono ahora mismo o ejecutar: nohandspc"
exit 0
__ARCHIVE_BELOW__
EOF

cat "$TARBALL" >> "$RUN_INSTALLER"
chmod +x "$RUN_INSTALLER"
rm -rf "$PAYLOAD_DIR"

echo "✅ Creado: $RUN_INSTALLER"

# 2. Construir paquete nativo .rpm para Fedora Workstation si rpmbuild está disponible
if command -v rpmbuild >/dev/null 2>&1; then
    echo "📦 [2/2] Construyendo paquete nativo Fedora (.rpm)..."
    RPM_TOP="$(mktemp -d)"
    mkdir -p "$RPM_TOP"/{BUILD,RPMS,SOURCES,SPECS,SRPMS}

    SRC_DIR="$RPM_TOP/nohandspc-$VERSION"
    mkdir -p "$SRC_DIR"
    cp "$PROJECT_DIR/main.py" \
       "$PROJECT_DIR/engine.py" \
       "$PROJECT_DIR/assistant_ui.py" \
       "$PROJECT_DIR/server.py" \
       "$PROJECT_DIR/shortcuts.py" \
       "$PROJECT_DIR/config.json" \
       "$PROJECT_DIR/run.sh" \
       "$PROJECT_DIR/nohandspc.svg" \
       "$PROJECT_DIR/README.md" \
       "$SRC_DIR/"

    tar -czf "$RPM_TOP/SOURCES/nohandspc-$VERSION.tar.gz" -C "$RPM_TOP" "nohandspc-$VERSION"

    cat << SPEC > "$RPM_TOP/SPECS/nohandspc.spec"
Name:           nohandspc
Version:        $VERSION
Release:        1%{?dist}
Summary:        Asistente de voz estilo Coucou para Linux Fedora Workstation
License:        MIT
BuildArch:      noarch
Source0:        nohandspc-%{version}.tar.gz
Requires:       python3, python3-gobject, gtk4, libadwaita, webkitgtk6.0, pipewire-utils, libnotify, espeak-ng, python3-requests

%description
Asistente de control del sistema por voz con interfaz estilo Dynamic Island (Coucou),
motor local Faster-Whisper (INT8) y soporte para teclas físicas de Micrófono y Record.

%prep
%setup -q

%install
mkdir -p %{buildroot}/opt/nohandspc
mkdir -p %{buildroot}/usr/bin
mkdir -p %{buildroot}/usr/share/applications
mkdir -p %{buildroot}/usr/share/icons/hicolor/scalable/apps
mkdir -p %{buildroot}/etc/xdg/autostart

cp -r main.py engine.py assistant_ui.py server.py shortcuts.py config.json run.sh nohandspc.svg README.md %{buildroot}/opt/nohandspc/
chmod +x %{buildroot}/opt/nohandspc/run.sh %{buildroot}/opt/nohandspc/main.py
ln -s /opt/nohandspc/run.sh %{buildroot}/usr/bin/nohandspc
cp nohandspc.svg %{buildroot}/usr/share/icons/hicolor/scalable/apps/nohandspc.svg

cat << 'EOF_DESK' > %{buildroot}/usr/share/applications/com.nohandspc.assistant.desktop
[Desktop Entry]
Name=No Hands PC
Comment=Asistente de control por voz estilo Coucou para Fedora Workstation
Exec=/usr/bin/nohandspc
Icon=nohandspc
Terminal=false
Type=Application
Categories=Utility;AudioVideo;Audio;
StartupNotify=false
EOF_DESK

cat << 'EOF_AUTO' > %{buildroot}/etc/xdg/autostart/com.nohandspc.assistant.desktop
[Desktop Entry]
Name=No Hands PC (Background Listener)
Comment=Activa No Hands PC con el botón de Micrófono o Record del teclado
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

    rpmbuild --define "_topdir $RPM_TOP" -bb "$RPM_TOP/SPECS/nohandspc.spec" >/dev/null
    find "$RPM_TOP/RPMS" -name "*.rpm" -exec cp {} "$DIST_DIR/NoHandsPC-${VERSION}-Fedora.noarch.rpm" \;
    rm -rf "$RPM_TOP"
    echo "✅ Creado: $DIST_DIR/NoHandsPC-${VERSION}-Fedora.noarch.rpm"
fi
