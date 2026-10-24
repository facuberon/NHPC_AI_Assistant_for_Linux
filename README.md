<div align="center">

# 🎙️ No Hands PC
### **Edge-AI Voice Operating Assistant & Linux Automation Engine**
*Control your desktop with zero cloud dependency, sub-second edge inference, and native GNOME integration.*

[![Python](https://img.shields.io/badge/Python-3.11%20%7C%203.14-3776AB?style=for-the-badge&logo=python&logoColor=white)](https://www.python.org/)
[![Fedora](https://img.shields.io/badge/Fedora%20Workstation-44-294172?style=for-the-badge&logo=fedora&logoColor=white)](https://fedoraproject.org/)
[![GNOME Libadwaita](https://img.shields.io/badge/UI-Libadwaita%20%2F%20GTK4-4a90d9?style=for-the-badge&logo=gnome&logoColor=white)](https://gnome.pages.gitlab.gnome.org/libadwaita/)
[![Whisper](https://img.shields.io/badge/STT-Faster--Whisper%20(INT8)-orange?style=for-the-badge&logo=openai&logoColor=white)](https://github.com/SYSTRAN/faster-whisper)
[![Ollama](https://img.shields.io/badge/LLM-Gemma%20%2F%20Ollama-black?style=for-the-badge&logo=ollama&logoColor=white)](https://ollama.com/)
[![Audio](https://img.shields.io/badge/Audio-PipeWire%20%2F%20WirePlumber-00979D?style=for-the-badge)](https://pipewire.org/)
[![Privacy](https://img.shields.io/badge/Privacy-100%25%20Offline%20%26%20Local-success?style=for-the-badge)](https://github.com/)

[Características](#-destacados-de-ingeniería--data-science) • [Arquitectura](#-arquitectura-del-sistema) • [Métricas](#-benchmarks--rendimiento) • [Instalación](#-instalación-rápida) • [Portafolio](#-autor--contacto)

</div>

---

## 💡 Motivación & Visión del Proyecto

Los asistentes de voz comerciales convencionales (*Siri, Google Assistant, Alexa*) presentan tres cuellos de botella críticos para entornos de desarrollo y sistemas avanzados:
1. **Privacidad comprometida:** Transmisión continua de audio a servidores en la nube.
2. **Latencia de red:** Dependencia de conexión a internet para operaciones locales del sistema operativo.
3. **Incapacidad de control profundo del SO:** Ausencia de puentes hacia el subsistema de sonido (PipeWire), gestión de ventanas Wayland o scripts de terminal.

**No Hands PC** resuelve este desafío combinando **Edge AI Speech Recognition**, **Small Language Models (SLMs)** locales y una capa de control determinista sobre **Linux Fedora Workstation**.

> **100% Local • Zero Telemetría • Cero Costos de API**

---

## 🧠 Destacados de Ingeniería & Data Science

### 1. Inferencia de Voz en el Borde (Edge STT con CTranslate2)
- Pipeline de captura directa con el servidor de sonido nativo **PipeWire** (`pw-record`) a **16 kHz, 16-bit mono PCM**.
- Conversión en memoria a tensores normalizados `float32` sin necesidad de transcodificación intermedia en disco.
- Inferencia mediante **Faster-Whisper** cuantizado a **INT8**, reduciendo la huella de memoria en un **65%** y acelerando la transcripción en CPU por un factor de **~4x** comparado con PyTorch Vanilla.

### 2. Orquestación Local de SLM & Prompt Grounding
- Integración desacoplada con motores locales como **Ollama** o **LM Studio** ejecutando modelos compactos de última generación (**Gemma 4**, Llama 3, Mistral).
- **Prompt Grounding determinista:** El modelo actúa como un compilador de lenguaje natural a comandos Bash unarios válidos para Fedora (gestión de volumen vía WirePlumber `wpctl`, control multimedia `playerctl`, apertura no bloqueante de procesos con `xdg-open` y `ptyxis`).

### 3. Barreras de Seguridad & Detección Anti-Alucinación (Guardrails)
- Filtro semántico y de seguridad estricto para mitigar alucinaciones y prevenir ejecución destructiva:
  - Intercepción inmediata de comandos de riesgo (`rm -rf /`, formateo de particiones, manipulación de `/boot` o `/etc`).
  - Salida restringida: si la orden no mapea un comando de sistema confiable, retorna `CANCELAR` sin efectos secundarios.

### 4. Experiencia de Usuario Tipo "Dynamic Island" (Inspirada en Coucou)
- Renderizado híbrido de baja latencia sobre **GTK 4 + WebKit 6.0** en ventana sin bordes y con transparencia real sobre Wayland.
- **Modo Dual Fluido:**
  - **Modo Píldora Compacta (Coucou Pill):** Cápsula flotante minimalista con el avatar expresivo *Mochi*, estado en vivo y disparo de voz en un clic.
  - **Modo Isla Expandida:** Ecualizador de ondas en tiempo real, píldoras de acción rápida en 1 clic (`🔊 Volumen`, `⏯️ Media`, `💻 Terminal`, `📁 Archivos`), pestañas *inline* sin ventanas emergentes y soporte para hablar con la **Barra Espaciadora**.
- Feedback multi-sensorial: resplandor ambiental dinámico según el estado de inferencia, notificaciones D-Bus (`notify-send`) y síntesis de voz offline (`espeak-ng`).

---

## 🏗️ Arquitectura del Sistema

```mermaid
flowchart TD
    subgraph Audio_Layer ["1. Captura de Audio & Edge STT"]
        MIC["🎙️ Micrófono de Entrada"] --> PW["PipeWire / WirePlumber (16kHz PCM)"]
        PW --> NUMPY["Tensorización NumPy (float32)"]
        NUMPY --> WHISPER["Faster-Whisper Engine (INT8 CPU)"]
    end

    subgraph LLM_Reasoning ["2. Razonamiento & Grounding"]
        WHISPER --> |Texto Transcrito| PROMPT["Prompt Engine Especializado (Fedora Ontology)"]
        PROMPT --> OLLAMA["Local SLM Server (Gemma / Ollama)"]
        OLLAMA --> |Comando Generado| GUARD["Safety Guardrails & Regex Validator"]
    end

    subgraph Execution_UI ["3. Ejecución & Feedback Nativo"]
        GUARD --> |Comando Válido| BASH["Subprocess Bash Executor (Async)"]
        GUARD --> |Cancelado / Charla| LOG["Log / Safe Dismiss"]
        BASH --> NOTIF["GNOME Desktop Notification (notify-send)"]
        BASH --> UI["UI Libadwaita / GTK4 (Real-time HUD)"]
        BASH --> TTS["TTS Feedback (espeak-ng)"]
    end

    style Audio_Layer fill:#1e1e2e,stroke:#89b4fa,stroke-width:2px,color:#cdd6f4
    style LLM_Reasoning fill:#1e1e2e,stroke:#a6e3a1,stroke-width:2px,color:#cdd6f4
    style Execution_UI fill:#1e1e2e,stroke:#f38ba8,stroke-width:2px,color:#cdd6f4
```

---

## ⚡ Stack Tecnológico

| Capa | Tecnología | Propósito | Ventaja Competitiva |
| :--- | :--- | :--- | :--- |
| **Speech-to-Text** | `Faster-Whisper (base)` | Transcripción de voz offline | Cuantización INT8 con CTranslate2, baja latencia en CPU |
| **LLM Inference** | `Ollama` / `LM Studio` | Inferencia local de Gemma 4 | 0 costos de API, soberanía total de datos |
| **Audio Core** | `PipeWire` (`pw-record`) | Captura de audio del sistema | Estándar moderno de Linux, baja latencia y sin ALSA lock |
| **GUI & HUD** | `PyGObject` + `Libadwaita` | Interfaz gráfica de asistente | Adhesión estricta a GNOME HIG y Wayland nativo |
| **IPC / Signals** | `D-Bus` + `notify-send` | Notificaciones del sistema | Integración fluida con el centro de mensajes de GNOME |
| **Feedback TTS** | `espeak-ng` | Síntesis de voz offline | Respuesta auditiva inmediata sin dependencias en la nube |

---

## 📊 Benchmarks & Rendimiento

*Pruebas ejecutadas en entorno local (Fedora Workstation, CPU x86_64, sin aceleración GPU requerida):*

```
Pipeline End-to-End Latency
┌───────────────────────────────┬──────────────┬───────────────┐
│ Etapa                         │ Tiempo Medio │ Uso de RAM    │
├───────────────────────────────┼──────────────┼───────────────┤
│ Captura & Buffer de Audio     │ ~0.05 s      │ < 10 MB       │
│ Transcripción (Whisper INT8)  │ ~0.42 s      │ ~180 MB       │
│ Razonamiento LLM (Gemma 4)    │ ~0.65 s      │ Variable (SLM)│
│ Validación & Despacho Bash    │ ~0.02 s      │ < 5 MB        │
├───────────────────────────────┼──────────────┼───────────────┤
│ Total Turnaround Time         │ ~1.14 s      │ < 250 MB (App)│
└───────────────────────────────┴──────────────┴───────────────┘
```

> **Conclusión:** La respuesta total se completa en aproximadamente **~1 segundo**, permitiendo una experiencia conversacional y de control prácticamente en tiempo real.

---

## 🖥️ Interfaz de Usuario (Coucou-Style Dynamic Island)

<div align="center">
  
```
   MODO PÍLDORA COMPACTA (Floating Pill)
  ╭──────────────────────────────────────────────────────╮
  │  ( • • )  No Hands · Listo                [🎙️] [⌄]  │
  ╰──────────────────────────────────────────────────────╯

   MODO ISLA EXPANDIDA (Dynamic Island HUD)
  ╭──────────────────────────────────────────────────────╮
  │  ( • • )  No Hands  ───           [✨] [🕒] [⚙️] [—] │
  │           Fedora Workstation · En línea              │
  │  ╭────────────────────────────────────────────────╮  │
  │  │  🎙️ Escuchando tu voz...    ılılı  [ ⏹️ Listo ] │  │
  │  │  Di tu orden o presiona Espacio                │  │
  │  ╰────────────────────────────────────────────────╯  │
  │  ╭────────────────────────────────────────────────╮  │
  │  │  «Sube el volumen al 70%»        ✅ Ejecutado  │  │
  │  │  [ wpctl set-volume @DEFAULT... 70% ] [📋] [▶] │  │
  │  ╰────────────────────────────────────────────────╯  │
  │  ACCIONES RÁPIDAS · 1 CLIC                           │
  │  (🔊 Vol +) (🔉 Vol -) (⏯️ Media) (💻 Term) (📁 Arch)│
  │                                                      │
  │  ╭────────────────────────────────────────────────╮  │
  │  │  Escribe una orden o presiona Espacio...   [↵] │  │
  │  ╰────────────────────────────────────────────────╯  │
  ╰──────────────────────────────────────────────────────╯
```
</div>

---

## 🚀 Instalación en 1 Clic (Paquetes Descargables)

El proyecto genera instaladores empaquetados listos para distribuir en GitHub Releases (`dist/`):

### Opción A: Paquete Nativo Fedora / RHEL (`.rpm`)
Ideal para instalar con doble clic desde **GNOME Software** o por terminal:
```bash
sudo dnf install ./dist/NoHandsPC-1.0.0-Fedora.noarch.rpm
```

### Opción B: Instalador Universal Auto-Contenible (`.run` sin necesidad de root)
Funciona en cualquier distribución Linux e instala el entorno, íconos, auto-arranque y atajos de teclado físicos automáticamente:
```bash
chmod +x ./dist/NoHandsPC-1.0.0-Linux-x86_64.run
./dist/NoHandsPC-1.0.0-Linux-x86_64.run
```

### 🎹 Activación por Botón Físico de Teclado (Micrófono / Record)
Una vez instalada, la aplicación registra automáticamente en el subsistema de atajos globales de GNOME (`gsettings`) las teclas multimedia de hardware:
- **Botón Físico de Micrófono** (`XF86AudioMicMute` / `F20`)
- **Botón Físico de Grabación / Record** (`XF86AudioRecord`)
- **Atajo Rápido Global:** `Super + V` (personalizable con el capturador interactivo `🎹 Capturar tecla` dentro de Ajustes)

> Presiona el botón de **Micrófono** o **Record** de tu teclado en cualquier momento para desplegar la isla y empezar a hablar; vuelve a presionarlo para detener y ejecutar la orden.

---

## 📂 Estructura del Proyecto

```bash
No hands PC/
├── dist/
│   ├── NoHandsPC-1.0.0-Fedora.noarch.rpm     # Paquete instalable nativo para Fedora
│   └── NoHandsPC-1.0.0-Linux-x86_64.run      # Instalador universal auto-extraíble
├── engine.py           # Core: Pipeline de audio, Whisper INT8, prompting y ejecución Bash
├── assistant_ui.py     # Frontend: Dynamic Island estilo Coucou en GTK4 + WebKit 6.0
├── shortcuts.py        # Integración automática con teclas XF86AudioMicMute / XF86AudioRecord
├── main.py             # Entrypoint: Single-Instance IPC & ciclo de vida Adw.Application
├── build_packages.sh   # Empaquetador automatizado (.rpm y .run)
├── nohandspc.svg       # Ícono vectorial escalable para el escritorio GNOME
└── README.md           # Documentación técnica y portafolio
```

---

## 🛡️ Consideraciones Éticas & Seguridad
- **Sin elevación privilegiada no supervisada:** El asistente se ejecuta en espacio de usuario sin permisos `sudo`.
- **Sandbox Consciente:** Diseñado para coexistir con entornos de contenedores y Flatpak mediante `xdg-desktop-portal`.
- **Datos Seguros:** No se almacena historial de audio en el disco de manera persistente; los búferes se limpian automáticamente tras cada inferencia.

---

<div align="center">

Desarrollado con enfoque en **Edge AI**, **Sistemas Operativos** y **Data Science Aplicada**.

⭐ Si este proyecto te resultó interesante para tu stack de IA local, no dudes en darle una estrella.

</div>
