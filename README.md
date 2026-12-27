# No Hands PC

Asistente de control por voz para **Linux** (GNOME, KDE Plasma, XFCE, Cinnamon, Hyprland, Sway, etc.) con interfaz flotante estilo *Dynamic Island* (GTK4 + WebKit 6.0), indicador en vivo en el panel superior y soporte para tu cuenta ya logueada o modelos locales.

## Qué trae v2.0

- **Login 1 sola vez y configuración persistente** (`~/.config/nohandspc/config.json`):
  - **Antigravity** (`agy login` / `agy usage --json` / `agy -p`)
  - **Claude Code** (`claude auth login` / `claude -p --output-format json` + botón opcional para abrir `/voice` interactivo)
  - **Codex** (`codex login` / `codex exec --json --ephemeral`)
  - **Modelo local** (detección automática de **Ollama** y **LM Studio**, sin login ni costo)
  - Tus credenciales permanecen siempre en el almacenamiento oficial de cada CLI; No Hands PC nunca pide ni copia tokens ni contraseñas.
- **Voz propia de cada harness (Whisper solo en local)**:
  - **Antigravity** y **Codex**: el audio grabado (PipeWire `pw-record` / `arecord`) se envía directamente al harness con salida estructurada `{transcript, command}` — sin cargar Whisper local.
  - **Claude Code**: usa su modo interactivo nativo `/voice` (sin Whisper local).
  - **Modelo Local (Ollama / LM Studio)**: únicamente aquí se utiliza **Faster-Whisper (INT8)** local y offline.
- **Selector desplegable de modelos por harness**:
  - Lista automáticamente los modelos disponibles de cada harness (`agy models`, Ollama `/api/tags`, LM Studio `/v1/models`, y los modelos oficiales de Claude Code y Codex) para elegir con un clic sin escribir nombres a mano.
- **Actividad en tiempo real e historial paso a paso** (pestaña `📡 Actividad`):
  - Muestra cada etapa en vivo (`Voz → Texto → IA → Seguridad → Acción`), el comando exacto, el código de salida, la salida breve (`stdout`/`stderr`), la latencia y los tokens/costo reportados por el proveedor.
- **Consumo y cuota** (pestaña `📊 Consumo`):
  - Consulta la cuota en vivo cuando la CLI la expone (`agy usage --json`).
  - Para CLIs que reportan consumo por petición (`claude`, `codex`) o modelos locales (`ollama`, LM Studio), acumula el consumo real localmente (hoy / 7 días / total, por proveedor).
- **Indicador siempre visible en el panel superior de Linux**:
  - `org.kde.StatusNotifierItem` + `com.canonical.dbusmenu` en Python puro (KDE, XFCE, Cinnamon, Waybar, Ubuntu, y GNOME con AppIndicator).
  - Extensión nativa opcional para **GNOME Shell 45–51** (`gnome-extension/nohandspc-indicator@nohandspc.com/`) con estado en vivo (`● 0:04`, `Pensando…`, `Listo`) junto al reloj.
  - Notificación en vivo reemplazable (`org.freedesktop.Notifications`) para que cualquier escritorio Linux vea siempre cuándo está grabando o pensando.
- **Guardrails reales de seguridad**:
  - Bloquea comandos destructivos (`rm -rf /`, `mkfs`, `dd` a `/dev/`, `curl | sh`, etc.).
  - Pide confirmación de 1 clic para comandos sensibles (`sudo`, `rm`, reinicio/apagado, desinstalación de paquetes).
- **Adaptación automática a tu distro y escritorio**:
  - Detecta gestor de audio (`wpctl` / `pactl` / `amixer`), terminal (`ptyxis`, `konsole`, `gnome-terminal`, `kitty`, etc.) y gestor de archivos (`nautilus`, `dolphin`, `thunar`, `nemo`).

## Instalación rápida (cualquier Linux, sin root)

```bash
chmod +x ./install.sh
./install.sh
nohandspc
```

O con los paquetes en `dist/` (construidos con `./build_packages.sh`):

```bash
# Instalador universal (.run)
chmod +x ./dist/NoHandsPC-2.0.0-Linux-x86_64.run
./dist/NoHandsPC-2.0.0-Linux-x86_64.run

# Fedora / RHEL (.rpm)
sudo dnf install ./dist/NoHandsPC-2.0.0-Fedora.noarch.rpm
```

## Atajos y uso por CLI

- `nohandspc` — abre la isla (la primera vez muestra el asistente de 1 paso para elegir cuenta).
- `nohandspc --background` — inicia en segundo plano en el panel superior.
- `nohandspc --toggle-mic` — inicia/detiene la grabación de voz (atajo por defecto en GNOME: `Super + V`, tecla Micrófono y tecla Record).
- `nohandspc --tab activity|usage|settings` — abre directamente una pestaña.
- `nohandspc --quit` — cierra la aplicación.

## Privacidad y seguridad

- No guarda audio en disco (el WAV temporal se elimina apenas termina la transcripción).
- No almacena contraseñas ni tokens de sesión.
- Guarda solo metadatos livianos de actividad en `~/.local/share/nohandspc/activity.json` (permisos `0600`, últimos 120 registros).

## Estructura

```text
No hands PC/
├── main.py                # Single-instance Adw.Application y cableado D-Bus/tray
├── engine.py              # Audio PipeWire/ALSA, Whisper local, ejecución y config
├── whisper_worker.py      # Worker aislado de Faster-Whisper (compatible Python 3.15+)
├── providers.py           # Antigravity (agy), Claude Code, Codex y Ollama/LM Studio
├── system_env.py          # Detección de distro/DE, prompts adaptativos y seguridad
├── usage_store.py         # Historial de pasos y métricas reales de consumo
├── tray.py                # StatusNotifierItem, DBusMenu, D-Bus GNOME y notif. en vivo
├── assistant_ui.py        # Dynamic Island GTK4 + WebKit 6.0 (4 pestañas + onboarding)
├── shortcuts.py           # Atajos automáticos GNOME y guía para otros escritorios
├── gnome-extension/       # Píldora nativa junto al reloj para GNOME Shell 45–51
├── install.sh             # Instalador universal sin root
└── build_packages.sh      # Generador de paquetes .run y .rpm
```
