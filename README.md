<div align="center">

# 🎙️ No Hands PC
### **Multimodal AI Voice Assistant, Agent Orchestration & Native Linux Top-Bar HUD**
*Asistente de voz open source para Linux que orquesta harnesses de IA (**Antigravity**, **Claude Code**, **Codex**) o modelos **100% locales**, con guardrails deterministas, observabilidad de consumo y un núcleo holográfico estilo Jarvis en la barra superior.*

![Python](https://img.shields.io/badge/Python-3776AB?style=for-the-badge&logo=python&logoColor=white)
![Agentic AI](https://img.shields.io/badge/Agentic_AI-6D28D9?style=for-the-badge)
![Multimodal LLMs](https://img.shields.io/badge/Multimodal_LLMs-0EA5E9?style=for-the-badge&logo=googlegemini&logoColor=white)
![Edge AI & Whisper](https://img.shields.io/badge/Edge_AI_%26_Whisper-F97316?style=for-the-badge&logo=huggingface&logoColor=white)
![Antigravity](https://img.shields.io/badge/Antigravity-8E44AD?style=for-the-badge&logo=google&logoColor=white)
![Claude Code](https://img.shields.io/badge/Claude_Code-D97757?style=for-the-badge&logo=anthropic&logoColor=white)
![Codex](https://img.shields.io/badge/Codex-000000?style=for-the-badge&logo=openai&logoColor=white)
![Ollama](https://img.shields.io/badge/Ollama-1F2937?style=for-the-badge&logo=ollama&logoColor=white)
![Linux](https://img.shields.io/badge/Linux-FCC624?style=for-the-badge&logo=linux&logoColor=black)
![GTK4](https://img.shields.io/badge/GTK4-4A86CF?style=for-the-badge&logo=gtk&logoColor=white)
![GNOME Shell](https://img.shields.io/badge/GNOME_Shell-294172?style=for-the-badge&logo=gnome&logoColor=white)
![JavaScript](https://img.shields.io/badge/JavaScript-F7DF1E?style=for-the-badge&logo=javascript&logoColor=black)
![Bash](https://img.shields.io/badge/Bash-4EAA25?style=for-the-badge&logo=gnubash&logoColor=white)

[Instalación](#-instalación-rápida) • [Ingeniería de IA & Datos](#-ingeniería-de-ia--ciencia-de-datos-aplicada) • [Arquitectura](#-arquitectura-del-sistema) • [Conectores](#-conectores-voz-y-modelos-soportados) • [Seguridad](#-seguridad-privacidad--limitaciones) • [Contribuir](#-contribuir-open-source) • [Autor](#-autor--contacto)

</div>

---

## 💡 Visión del Proyecto

Controlar un sistema operativo **Linux** mediante lenguaje natural plantea desafíos reales de **ingeniería de IA aplicada**: latencia de audio, precisión en generación de comandos del sistema, control de costos y cuotas, seguridad ante alucinaciones y fricción de uso diario.

**No Hands PC** nació como una herramienta **open source lista para la comunidad Linux** y a la vez como un caso de ingeniería end-to-end que resuelve esos problemas combinando:
- **Setup de 1 solo paso:** inicias sesión una vez con la CLI oficial que ya usas (**Antigravity**, **Claude Code**, **Codex**) o conectas **Ollama / LM Studio** sin pegar API keys ni editar archivos manualmente.
- **Presencia nativa en la barra superior:** vive como un **núcleo holográfico animado estilo Jarvis** junto al reloj en GNOME (y `StatusNotifierItem` en KDE, XFCE, Hyprland, Sway y Ubuntu), reaccionando al volumen real de tu voz sin abrir ventanas innecesarias.
- **Control y trazabilidad total:** guardrails deterministas antes de tocar el sistema, trazas paso a paso con tiempos en milisegundos y panel analítico de tokens, costos y cuota.

> **Open Source para Linux • Orquestación Multi-Harness • Voz Nativa + Edge INT8 • Observabilidad & FinOps de IA**

---

## 🚀 Instalación Rápida

### Opción A: Desde el repositorio (cualquier distro Linux, sin `root`)
```bash
git clone https://github.com/facuberon/NHPC_AI_Assistant_for_Linux.git
cd NHPC_AI_Assistant_for_Linux
chmod +x ./install.sh
./install.sh
nohandspc
```

### Opción B: Instalador universal auto-extraíble (`.run`, sin `root`)
```bash
chmod +x ./dist/NoHandsPC-2.0.0-Linux-x86_64.run
./dist/NoHandsPC-2.0.0-Linux-x86_64.run
```

### Opción C: Paquete nativo Fedora / RHEL (`.rpm`)
```bash
sudo dnf install ./dist/NoHandsPC-2.0.0-Fedora.noarch.rpm
```

> **Nota para GNOME Wayland:** el instalador copia y pre-activa la extensión nativa `nohandspc-indicator@nohandspc.com` en `org.gnome.shell enabled-extensions`. En sesiones Wayland, GNOME Shell carga extensiones locales nuevas o actualizadas al **cerrar sesión y volver a entrar una vez**.

### 🎹 Atajos Globales y CLI
En **GNOME** se registran automáticamente las teclas físicas **Micrófono** (`XF86AudioMicMute`), **Record** (`XF86AudioRecord`) y **`Super + V`** (personalizable). En KDE, XFCE, Hyprland o Sway asigna tu tecla favorita a `nohandspc --toggle-mic`.

```bash
nohandspc                    # Abre el panel flotante (la 1ra vez muestra el setup de 1 paso)
nohandspc --background       # Corre silenciosamente conectado a la barra superior
nohandspc --toggle-mic       # Inicia / detiene captura de voz
nohandspc --tab activity     # Abre directamente Actividad, Consumo (usage) o Ajustes (settings)
nohandspc --quit             # Detiene la aplicación y el worker limpiamente
```

---

## 🧠 Ingeniería de IA Aplicada

Más allá de la interfaz de escritorio, el proyecto implementa patrones reales de **AI Engineering**, **MLOps / Edge AI** y **Analytics**:

### 1. Orquestación Multimodal & Structured Outputs (`providers.py`, `system_env.py`)
- **Enrutamiento inteligente de voz por capacidad del harness:**
  - En **Antigravity (`agy`)** y **Codex (`codex`)**, el audio `.wav` capturado viaja **directamente al modelo multimodal** usando contratos estrictos de salida (**JSON Schema** vía `--json-schema` / `--output-schema`) para obtener `{transcript, command}` en una sola inferencia — eliminando latencia y peso de transcripción local redundante.
  - En **Claude Code (`claude`)**, delega a su flujo interactivo nativo `/voice` para voz y a `claude -p --output-format json` para órdenes de texto.
  - En **Modelo Local (Ollama / LM Studio)**, activa el pipeline 100% offline con **Faster-Whisper cuantizado a INT8 (`CTranslate2`)** para inferencia eficiente en CPU.
- **Descubrimiento dinámico de modelos desde conectores:** consulta en vivo `agy models`, `codex app-server` (JSON-RPC `model/list`) + `~/.codex/models_cache.json`, `~/.claude/settings.json` + alias oficiales, y los endpoints locales `/api/tags` y `/v1/models`.

### 2. Prompt Grounding Contextual & Reducción de Alucinaciones (`system_env.py`)
- Antes de construir el prompt, el motor inspecciona el host (`/etc/os-release`, entorno de escritorio, servidor de audio `wpctl` / `pactl` / `amixer`, reproductor `playerctl`, terminal y gestor de archivos instalados).
- Inyecta únicamente herramientas verificadas presentes en esa máquina, reduciendo fallos de ejecución entre Fedora, Ubuntu, Arch, KDE o Hyprland y restringiendo respuestas fuera de dominio mediante salida `CANCELAR`.

### 3. AI Safety Guardrails & Human-in-the-Loop (`validate_command`)
- Capa determinista de validación de salida previa a cualquier ejecución en `/bin/bash`, clasificando cada comando en tres políticas:
  - **`safe`**: acciones benignas de escritorio (volumen, multimedia, apertura de apps) → ejecución inmediata.
  - **`needs_confirm` (HITL)**: operaciones sensibles (`sudo`, `rm`, reinicio/apagado, desinstalación de paquetes) → pausa el pipeline y exige confirmación explícita de 1 clic en pantalla.
  - **`blocked`**: patrones destructivos (`rm -rf /`, `mkfs`, escritura directa con `dd` a `/dev/`, ejecución remota `curl | sh`, comandos multilínea) → bloqueo inmediato y registro en trazas.

### 4. Observabilidad, Trazabilidad & FinOps de IA (`usage_store.py`)
- **Telemetría por etapa:** cada interacción registra tiempos de ejecución por paso en milisegundos (`Captura → Transcripción/Audio → IA → Seguridad → Ejecución Bash`), código de salida (`exit_code`) y vista previa de `stdout`/`stderr`.
- **Analítica de consumo y cuotas:** ingesta de cuotas reales de suscripción en vivo (`agy usage --json` con ventanas semanales y de 5 horas) combinada con un almacén local estructurado (`~/.local/share/nohandspc/activity.json`) que agrega métricas por ventana temporal (**Hoy / 7 días / 30 días / Total**), volumen de tokens (`input`, `output`, `cached`, `thinking`), costo reportado en USD y latencia media desglosada por proveedor.

### 5. Procesamiento de Señal en Tiempo Real & Aislamiento Multi-Runtime (`engine.py`, `whisper_worker.py`, `tray.py`)
- **Streaming PCM + envolvente de energía:** captura en vivo desde `pw-record --raw` (16 kHz, s16le mono) calculando amplitud **RMS con compresión logarítmica y suavizado ataque/caída** en Python puro (`array`) sin dependencias pesadas, emitida a ~20 Hz vía D-Bus (`LevelChanged`) para animar el **núcleo Cairo estilo Jarvis** en la barra superior y el ecualizador de la isla.
- **Arquitectura multi-runtime resiliente:** la interfaz corre sobre el Python del sistema (aprovechando `GTK4`, `Libadwaita` y `WebKit 6.0` nativos incluso en **Python 3.15**), mientras que el modo local aísla `faster-whisper` en un worker JSONL persistente (`whisper-venv`, Python 3.11–3.14) para evitar incompatibilidades de wheels nativos tras actualizaciones de la distro.

---

## 🏗️ Arquitectura del Sistema

```mermaid
flowchart TD
    subgraph Audio_HUD ["1. Procesamiento de Señal & HUD Nativo"]
        MIC["🎙️ Micrófono"] --> PW["PipeWire pw-record --raw / arecord\n(16 kHz · 16-bit mono PCM)"]
        PW -->|Envolvente RMS ~20 Hz| DBUS["D-Bus com.nohandspc.assistant.Indicator\n(LevelChanged / StateChanged)"]
        DBUS --> JARVIS["🌀 Extensión GNOME Jarvis v3 (Cairo)\n+ StatusNotifierItem + Notif. en vivo"]
    end

    subgraph AI_Core ["2. Orquestación Multimodal & Prompt Grounding"]
        PW -->|WAV temporal| ROUTE{"Router por Harness"}
        ROUTE -->|Antigravity / Codex| NATIVE["Audio Directo + JSON Schema\n(agy -p / codex exec · sin Whisper)"]
        ROUTE -->|Claude Code| CLAUDE["Modo nativo /voice\n(texto vía claude -p JSON)"]
        ROUTE -->|Modelo Local| WHISPER["Worker Aislado Faster-Whisper INT8\n(whisper_worker.py)"] --> LOCAL["Ollama / LM Studio\n(API local)"]
    end

    subgraph Governance_Obs ["3. Guardrails, Ejecución & Observabilidad FinOps"]
        NATIVE --> GUARD["🛡️ Guardrails Deterministas\n(safe / needs_confirm / blocked)"]
        CLAUDE --> GUARD
        LOCAL --> GUARD
        GUARD -->|safe / aprobado| BASH["Subprocess /bin/bash\n(exit_code · stdout/stderr · ms)"]
        GUARD -->|needs_confirm| UI["🪟 Isla Obsidian Glass\n(GTK4 + WebKit 6.0 · HITL)"]
        BASH --> LEDGER["📊 UsageStore (activity.json · 0600)\nTrazas · Tokens · Costos · Latencia"]
        LEDGER --> UI
        LEDGER --> JARVIS
    end

    style Audio_HUD fill:#11131c,stroke:#22d3ee,stroke-width:1.5px,color:#f4f4f6
    style AI_Core fill:#11131c,stroke:#a855f7,stroke-width:1.5px,color:#f4f4f6
    style Governance_Obs fill:#11131c,stroke:#34d399,stroke-width:1.5px,color:#f4f4f6
```

---

## 🔌 Conectores, Voz y Modelos Soportados

| Conector | Autenticación Oficial | Pipeline de Voz | Descubrimiento de Modelos | Consumo y Cuota |
| :--- | :--- | :--- | :--- | :--- |
| **Antigravity (`agy`)** | `agy login` / `--status` | Audio `.wav` directo con `--json-schema` (sin Whisper) | En vivo vía `agy models` (20+ modelos con nombre legible) | Cuota real en vivo (`agy usage --json`) + métricas locales |
| **Claude Code (`claude`)** | `claude auth login` / `status` | Modo nativo `/voice` (sin Whisper); texto vía `claude -p` | `~/.claude/settings.json` + alias oficiales (`opus`, `sonnet`, `haiku`, `fable`, `best`) e IDs (`claude-opus-5-6`, `claude-sonnet-5-6`, `claude-fable-5-2`, `claude-haiku-5-5`) | Tokens y `total_cost_usd` reales por orden |
| **Codex (`codex`)** | `codex login` / `status` | Audio `.wav` directo con `--output-schema` (sin Whisper) | `codex app-server` (`model/list`), `~/.codex/models_cache.json`, `config.toml` y catálogo vigente (`gpt-6.3-astra`, `gpt-6.2-sol`, `gpt-6.2-astra`, `gpt-6.1-sol`, `gpt-6.1-terra`, `gpt-6-luna`) | Tokens reales (`turn.completed`) por orden |
| **Modelo Local** | Sin login (100% offline) | **Faster-Whisper (INT8)** en worker aislado | Autodetección desde **Ollama** (`/api/tags`) y **LM Studio** (`/v1/models`) | 100% local (`$0`), tokens y latencia por orden |

---

## ⚡ Stack Tecnológico

| Capa | Tecnología | Rol Técnico |
| :--- | :--- | :--- |
| **Core & Orquestación** | `Python 3.11–3.15`, `subprocess`, `threading` | Pipeline asíncrono, adaptadores de CLIs, streaming PCM y guardrails |
| **IA Multimodal & Edge** | `Antigravity`, `Claude Code`, `Codex`, `Ollama`, `Faster-Whisper (INT8)` | Structured outputs, inferencia en la nube vía cuenta propia o 100% local |
| **Interfaz Flotante** | `PyGObject`, `GTK 4`, `Libadwaita`, `WebKit 6.0` | Isla transparente *Obsidian Glass* sin dependencias externas ni CDNs |
| **HUD Barra Superior** | `GJS (ESM)`, `St.DrawingArea`, `Cairo` | Núcleo holográfico reactivo estilo Jarvis (~28 FPS activo, ~10 FPS reposo) |
| **IPC & Integración Linux** | `Gio.DBus` (`StatusNotifierItem`, `DBusMenu`, `Notifications`), `gsettings` | Tray universal sin conflictos GTK3/GTK4, notificaciones en vivo y atajos |
| **Empaquetado** | `Bash`, `rpmbuild`, `uv` | Instalador universal (`install.sh`), binario `.run` y paquete `.rpm` |

---

## 📂 Estructura del Repositorio

```text
No hands PC/
├── main.py                      # Entrypoint single-instance Adw.Application y modo barra superior silencioso
├── engine.py                    # Streaming PipeWire/ALSA, RMS en vivo, ejecución Bash y persistencia
├── providers.py                 # Conectores (Antigravity, Claude Code, Codex, Ollama/LM Studio) y modelos
├── system_env.py                # Detección de distro/DE, prompt grounding (texto/audio) y guardrails
├── usage_store.py               # Almacén local de trazas, tokens, costos y latencia por ventana temporal
├── tray.py                      # StatusNotifierItem, DBusMenu, servicio D-Bus Indicator y notif. en vivo
├── assistant_ui.py              # Frontend Obsidian Glass (GTK4 + WebKit 6.0) con desplegables dinámicos
├── whisper_worker.py            # Worker persistente aislado de Faster-Whisper (solo modo local)
├── shortcuts.py                 # Registro automático de teclas multimedia en GNOME y guía multi-DE
├── gnome-extension/
│   └── nohandspc-indicator@nohandspc.com/
│       ├── extension.js         # Núcleo holográfico animado estilo Jarvis en Cairo (GNOME 45–51)
│       ├── stylesheet.css       # Estilos dinámicos por estado de actividad
│       └── metadata.json        # Manifiesto de extensión (v3)
├── dist/
│   ├── NoHandsPC-2.0.0-Fedora.noarch.rpm
│   └── NoHandsPC-2.0.0-Linux-x86_64.run
├── install.sh                   # Instalador universal sin root
├── build_packages.sh            # Generador de paquetes .run y .rpm
├── run.sh                       # Lanzador multi-runtime (solo instala Whisper si se usa modo local)
├── nohandspc.svg                # Ícono vectorial
├── requirements.txt             # Dependencias opcionales para modo local
└── README.md
```

---

## 🛡️ Seguridad, Privacidad & Limitaciones

- **Cero almacenamiento de credenciales:** No Hands PC nunca solicita, copia ni guarda tokens, contraseñas ni claves API; toda autenticación reside en los almacenes oficiales de `agy`, `claude` y `codex`.
- **Cero persistencia de audio:** el archivo `.wav` temporal en `/tmp` se borra automáticamente en un bloque `finally` apenas finaliza cada inferencia.
- **Permisos restringidos (`0600`):** `~/.config/nohandspc/config.json` y `~/.local/share/nohandspc/activity.json` solo son accesibles por tu usuario local (historial acotado a los últimos 120 registros).
- **Transparencia sobre cuotas y limitaciones:**
  - La cuota global en porcentaje se muestra cuando el conector la expone en vivo (`agy usage --json`); en `claude` y `codex` (que reportan uso por ejecución) el panel muestra los tokens y costos reales acumulados sin fabricar porcentajes.
  - La extensión nativa en el centro de la barra superior apunta a **GNOME Shell 45–51**; otros escritorios Linux (KDE, XFCE, Hyprland, Sway, Ubuntu) reciben automáticamente el indicador `StatusNotifierItem` y las notificaciones en vivo.

---

## 🤝 Contribuir (Open Source)

Las contribuciones, issues e ideas de la comunidad Linux son bienvenidas bajo licencia **MIT**:

1. Haz un *fork* del repositorio y crea tu rama (`git checkout -b feat/mi-mejora`).
2. Verifica sintaxis antes de abrir el PR:
   ```bash
   python3 -m py_compile *.py
   bash -n install.sh run.sh build_packages.sh
   ```
3. **Áreas abiertas para colaborar:** soporte nativo de atajos globales en KDE (`kglobalaccel`) / Hyprland, nuevos conectores CLI/API locales, paquetes `.deb` / AUR / Flatpak y mejoras de accesibilidad.

---


*Si este proyecto te sirve en tu escritorio Linux o te resultó interesante desde el enfoque de ingeniería de IA y sistemas, ¡una ⭐ en GitHub ayuda muchísimo!*

</div>
