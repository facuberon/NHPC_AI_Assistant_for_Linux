import os
import sys
import json
import threading
from datetime import datetime

import gi
gi.require_version("Gtk", "4.0")
gi.require_version("Adw", "1")
gi.require_version("WebKit", "6.0")
from gi.repository import Gtk, Adw, GLib, Gdk, WebKit

from engine import AssistantEngine, save_config
from shortcuts import register_gnome_shortcuts


COUCOU_HTML = r"""<!DOCTYPE html>
<html lang="es">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1.0">
<style>
  :root {
    --bg-island: rgba(11, 12, 18, 0.96);
    --bg-surface: rgba(255, 255, 255, 0.05);
    --bg-surface-hover: rgba(255, 255, 255, 0.09);
    --border-subtle: rgba(255, 255, 255, 0.09);
    --border-highlight: rgba(255, 255, 255, 0.16);
    --text-primary: #f3f4f6;
    --text-secondary: #9ca3af;
    --text-muted: #6b7280;
    --accent: #818cf8;
    --accent-glow: rgba(129, 140, 248, 0.35);
    --recording: #f43f5e;
    --recording-glow: rgba(244, 63, 94, 0.45);
    --thinking: #38bdf8;
    --thinking-glow: rgba(56, 189, 248, 0.4);
    --success: #34d399;
    --success-glow: rgba(52, 211, 153, 0.35);
    --warning: #fbbf24;
  }

  * {
    box-sizing: border-box;
    margin: 0;
    padding: 0;
    user-select: none;
    -webkit-user-select: none;
  }

  html, body {
    width: 100%;
    height: 100%;
    background: transparent;
    font-family: 'Inter', 'Cantarell', -apple-system, BlinkMacSystemFont, sans-serif;
    color: var(--text-primary);
    overflow: hidden;
  }

  /* Contenedor principal estilo Isla Dinámica de Coucou */
  .island-wrapper {
    width: 100%;
    height: 100%;
    padding: 6px;
    display: flex;
    align-items: stretch;
    justify-content: center;
  }

  .island {
    position: relative;
    width: 100%;
    height: 100%;
    background: var(--bg-island);
    border: 1px solid var(--border-subtle);
    border-radius: 28px;
    box-shadow:
      0 18px 40px rgba(0, 0, 0, 0.65),
      0 0 0 1px rgba(255, 255, 255, 0.04) inset;
    display: flex;
    flex-direction: column;
    overflow: hidden;
    transition: border-radius 0.28s cubic-bezier(0.22, 1, 0.36, 1),
                border-color 0.25s ease,
                box-shadow 0.25s ease;
  }

  /* Resplandor ambiental superior según estado */
  .ambient-glow {
    position: absolute;
    top: -35px;
    left: 50%;
    transform: translateX(-50%);
    width: 220px;
    height: 70px;
    border-radius: 50%;
    background: var(--accent-glow);
    filter: blur(26px);
    pointer-events: none;
    transition: background 0.35s ease, width 0.35s ease;
    z-index: 0;
  }

  body[data-state="recording"] .ambient-glow {
    background: var(--recording-glow);
    width: 280px;
  }
  body[data-state="recording"] .island {
    border-color: rgba(244, 63, 94, 0.38);
  }
  body[data-state="thinking"] .ambient-glow,
  body[data-state="transcribing"] .ambient-glow {
    background: var(--thinking-glow);
  }
  body[data-state="success"] .ambient-glow {
    background: var(--success-glow);
  }

  /* MODO PÍLDORA COMPACTA (Coucou Notch / Pill) */
  body.compact .island {
    border-radius: 999px;
    padding: 0 14px;
    flex-direction: row;
    align-items: center;
    justify-content: space-between;
  }

  .compact-bar {
    display: none;
    width: 100%;
    align-items: center;
    justify-content: space-between;
    gap: 10px;
    z-index: 2;
  }

  body.compact .compact-bar {
    display: flex;
  }

  body.compact .expanded-view {
    display: none;
  }

  /* Mascota Mochi / Orbe expresivo al estilo Coucou */
  .mochi-avatar {
    width: 38px;
    height: 38px;
    border-radius: 50%;
    background: linear-gradient(135deg, #1e1f2e 0%, #12131c 100%);
    border: 1px solid var(--border-highlight);
    display: flex;
    align-items: center;
    justify-content: center;
    position: relative;
    cursor: pointer;
    flex-shrink: 0;
    transition: transform 0.2s cubic-bezier(0.34, 1.56, 0.64, 1), border-color 0.25s ease;
  }
  .mochi-avatar:hover {
    transform: scale(1.07);
  }

  .mochi-face {
    display: flex;
    align-items: center;
    justify-content: center;
    gap: 6px;
  }

  .mochi-eye {
    width: 5px;
    height: 7px;
    background: #fff;
    border-radius: 99px;
    transition: all 0.2s ease;
    animation: blink 4.2s infinite;
  }

  @keyframes blink {
    0%, 94%, 100% { transform: scaleY(1); }
    97% { transform: scaleY(0.1); }
  }

  body[data-state="recording"] .mochi-avatar {
    border-color: var(--recording);
    box-shadow: 0 0 14px var(--recording-glow);
  }
  body[data-state="recording"] .mochi-eye {
    background: #fda4af;
    height: 8px;
    width: 6px;
    animation: pulse-eye 0.7s infinite alternate;
  }
  @keyframes pulse-eye {
    from { transform: scale(0.9); }
    to { transform: scale(1.2); }
  }

  body[data-state="thinking"] .mochi-eye,
  body[data-state="transcribing"] .mochi-eye {
    background: var(--thinking);
    border-radius: 2px;
    animation: spin-eye 1.1s infinite linear;
  }
  @keyframes spin-eye {
    0% { transform: translateY(-1px); }
    50% { transform: translateY(2px); }
    100% { transform: translateY(-1px); }
  }

  body[data-state="success"] .mochi-eye {
    background: var(--success);
    height: 4px;
    width: 7px;
    border-radius: 4px 4px 0 0;
  }

  /* Texto central en modo píldora */
  .compact-center {
    flex: 1;
    min-width: 0;
    display: flex;
    flex-direction: column;
    padding: 0 4px;
  }
  .compact-title {
    font-size: 13px;
    font-weight: 600;
    color: var(--text-primary);
    white-space: nowrap;
    overflow: hidden;
    text-overflow: ellipsis;
  }
  .compact-sub {
    font-size: 11px;
    color: var(--text-secondary);
    white-space: nowrap;
    overflow: hidden;
    text-overflow: ellipsis;
  }

  .compact-actions {
    display: flex;
    align-items: center;
    gap: 6px;
  }

  /* Botones circulares / píldora */
  .icon-pill {
    width: 34px;
    height: 34px;
    border-radius: 50%;
    border: 1px solid var(--border-subtle);
    background: var(--bg-surface);
    color: var(--text-primary);
    display: flex;
    align-items: center;
    justify-content: center;
    cursor: pointer;
    transition: all 0.18s ease;
    font-size: 14px;
  }
  .icon-pill:hover {
    background: var(--bg-surface-hover);
    border-color: var(--border-highlight);
    transform: translateY(-1px);
  }
  .icon-pill.mic-mini {
    background: rgba(129, 140, 248, 0.18);
    border-color: rgba(129, 140, 248, 0.4);
    color: #c7d2fe;
  }
  body[data-state="recording"] .icon-pill.mic-mini {
    background: var(--recording);
    border-color: var(--recording);
    color: white;
    animation: pulse-ring 1.2s infinite;
  }

  @keyframes pulse-ring {
    0% { box-shadow: 0 0 0 0 rgba(244, 63, 94, 0.55); }
    70% { box-shadow: 0 0 0 9px rgba(244, 63, 94, 0); }
    100% { box-shadow: 0 0 0 0 rgba(244, 63, 94, 0); }
  }

  /* ==========================================
     MODO ISLA EXPANDIDA (Expanded View)
     ========================================== */
  .expanded-view {
    display: flex;
    flex-direction: column;
    height: 100%;
    padding: 12px 16px 14px 16px;
    z-index: 2;
    gap: 11px;
  }

  /* Header de la Isla */
  .island-header {
    display: flex;
    align-items: center;
    justify-content: space-between;
    height: 36px;
  }

  .header-left {
    display: flex;
    align-items: center;
    gap: 10px;
  }

  .brand-stack {
    display: flex;
    flex-direction: column;
  }
  .brand-name {
    font-size: 13px;
    font-weight: 600;
    letter-spacing: -0.01em;
    display: flex;
    align-items: center;
    gap: 6px;
  }
  .drag-pill {
    width: 28px;
    height: 4px;
    border-radius: 99px;
    background: rgba(255, 255, 255, 0.16);
    display: inline-block;
  }
  .brand-status {
    font-size: 11px;
    color: var(--text-secondary);
  }

  .header-nav {
    display: flex;
    align-items: center;
    gap: 5px;
  }
  .nav-btn {
    width: 30px;
    height: 30px;
    border-radius: 10px;
    border: 1px solid transparent;
    background: transparent;
    color: var(--text-secondary);
    display: flex;
    align-items: center;
    justify-content: center;
    cursor: pointer;
    font-size: 13px;
    transition: all 0.16s ease;
  }
  .nav-btn:hover, .nav-btn.active {
    background: var(--bg-surface);
    color: var(--text-primary);
    border-color: var(--border-subtle);
  }
  .nav-btn.close-btn:hover {
    background: rgba(244, 63, 94, 0.18);
    color: #fda4af;
    border-color: rgba(244, 63, 94, 0.3);
  }

  /* Paneles intercambiables (Main / History / Settings) */
  .tab-panel {
    display: none;
    flex-direction: column;
    flex: 1;
    gap: 10px;
    min-height: 0;
  }
  .tab-panel.active {
    display: flex;
  }

  /* Centro de Voz & Ecualizador */
  .voice-stage {
    background: linear-gradient(180deg, rgba(255,255,255,0.03) 0%, rgba(255,255,255,0.06) 100%);
    border: 1px solid var(--border-subtle);
    border-radius: 20px;
    padding: 14px 16px;
    display: flex;
    align-items: center;
    justify-content: space-between;
    gap: 12px;
    transition: all 0.25s ease;
  }
  body[data-state="recording"] .voice-stage {
    border-color: rgba(244, 63, 94, 0.38);
    background: linear-gradient(180deg, rgba(244,63,94,0.07) 0%, rgba(244,63,94,0.14) 100%);
  }

  .stage-info {
    display: flex;
    flex-direction: column;
    gap: 3px;
    min-width: 0;
    flex: 1;
  }
  .stage-title {
    font-size: 14px;
    font-weight: 600;
    color: var(--text-primary);
  }
  .stage-subtitle {
    font-size: 11.5px;
    color: var(--text-secondary);
    white-space: nowrap;
    overflow: hidden;
    text-overflow: ellipsis;
  }

  /* Ecualizador animado */
  .wave-bars {
    display: none;
    align-items: center;
    gap: 3px;
    height: 22px;
    margin-right: 4px;
  }
  body[data-state="recording"] .wave-bars {
    display: flex;
  }
  .wave-bar {
    width: 3px;
    background: var(--recording);
    border-radius: 99px;
    animation: wave 0.85s ease-in-out infinite;
  }
  .wave-bar:nth-child(1) { height: 8px; animation-delay: 0.0s; }
  .wave-bar:nth-child(2) { height: 18px; animation-delay: 0.15s; }
  .wave-bar:nth-child(3) { height: 12px; animation-delay: 0.3s; }
  .wave-bar:nth-child(4) { height: 20px; animation-delay: 0.1s; }
  .wave-bar:nth-child(5) { height: 10px; animation-delay: 0.25s; }

  @keyframes wave {
    0%, 100% { transform: scaleY(0.45); }
    50% { transform: scaleY(1.15); }
  }

  /* Botón principal de Hablar */
  .talk-pill-btn {
    height: 42px;
    padding: 0 18px;
    border-radius: 999px;
    border: 1px solid rgba(129, 140, 248, 0.45);
    background: linear-gradient(135deg, #6366f1 0%, #4f46e5 100%);
    color: white;
    font-size: 13px;
    font-weight: 600;
    display: flex;
    align-items: center;
    gap: 8px;
    cursor: pointer;
    box-shadow: 0 6px 18px rgba(99, 102, 241, 0.35);
    transition: all 0.2s cubic-bezier(0.22, 1, 0.36, 1);
    flex-shrink: 0;
  }
  .talk-pill-btn:hover {
    transform: translateY(-1px) scale(1.02);
    box-shadow: 0 8px 22px rgba(99, 102, 241, 0.5);
  }
  .talk-pill-btn:active {
    transform: scale(0.97);
  }
  body[data-state="recording"] .talk-pill-btn {
    background: linear-gradient(135deg, #f43f5e 0%, #e11d48 100%);
    border-color: #fda4af;
    box-shadow: 0 6px 20px rgba(244, 63, 94, 0.45);
    animation: pulse-ring 1.3s infinite;
  }

  /* Tarjeta de Respuesta / Comando Bash */
  .result-card {
    background: var(--bg-surface);
    border: 1px solid var(--border-subtle);
    border-radius: 18px;
    padding: 11px 13px;
    display: flex;
    flex-direction: column;
    gap: 7px;
  }

  .result-top {
    display: flex;
    align-items: center;
    justify-content: space-between;
    gap: 8px;
  }
  .spoken-quote {
    font-size: 12.5px;
    font-weight: 500;
    color: var(--text-primary);
    white-space: nowrap;
    overflow: hidden;
    text-overflow: ellipsis;
  }
  .badge-status {
    font-size: 10.5px;
    padding: 2px 8px;
    border-radius: 99px;
    background: rgba(255, 255, 255, 0.07);
    color: var(--text-secondary);
    flex-shrink: 0;
  }

  .cmd-pill {
    background: rgba(0, 0, 0, 0.42);
    border: 1px solid rgba(255, 255, 255, 0.07);
    border-radius: 12px;
    padding: 7px 10px;
    display: flex;
    align-items: center;
    justify-content: space-between;
    gap: 8px;
  }
  .cmd-code {
    font-family: 'JetBrains Mono', 'Source Code Pro', monospace;
    font-size: 11.5px;
    color: #a5b4fc;
    white-space: nowrap;
    overflow: hidden;
    text-overflow: ellipsis;
    user-select: text;
    -webkit-user-select: text;
  }
  .cmd-actions {
    display: flex;
    gap: 4px;
    flex-shrink: 0;
  }
  .mini-act-btn {
    background: rgba(255, 255, 255, 0.06);
    border: 1px solid transparent;
    color: var(--text-secondary);
    border-radius: 7px;
    padding: 3px 7px;
    font-size: 11px;
    cursor: pointer;
    transition: all 0.15s;
  }
  .mini-act-btn:hover {
    color: var(--text-primary);
    background: rgba(255, 255, 255, 0.13);
  }

  /* Píldoras de Acción Rápida (1-Click Shortcuts) */
  .quick-section {
    display: flex;
    flex-direction: column;
    gap: 6px;
  }
  .section-caption {
    font-size: 10.5px;
    text-transform: uppercase;
    letter-spacing: 0.06em;
    color: var(--text-muted);
    padding-left: 2px;
  }
  .chips-grid {
    display: flex;
    flex-wrap: wrap;
    gap: 6px;
  }
  .chip {
    background: rgba(255, 255, 255, 0.045);
    border: 1px solid var(--border-subtle);
    border-radius: 999px;
    padding: 5px 11px;
    font-size: 11.5px;
    color: var(--text-secondary);
    cursor: pointer;
    display: flex;
    align-items: center;
    gap: 5px;
    transition: all 0.16s ease;
  }
  .chip:hover {
    background: rgba(129, 140, 248, 0.15);
    border-color: rgba(129, 140, 248, 0.4);
    color: var(--text-primary);
    transform: translateY(-1px);
  }
  .chip:active {
    transform: scale(0.96);
  }

  /* Barra inferior de texto minimalista */
  .input-bar {
    margin-top: auto;
    display: flex;
    align-items: center;
    background: rgba(255, 255, 255, 0.055);
    border: 1px solid var(--border-subtle);
    border-radius: 999px;
    padding: 4px 6px 4px 14px;
    gap: 8px;
    transition: border-color 0.2s ease;
  }
  .input-bar:focus-within {
    border-color: var(--accent);
    background: rgba(255, 255, 255, 0.08);
  }
  .input-bar input {
    flex: 1;
    background: transparent;
    border: none;
    outline: none;
    color: var(--text-primary);
    font-size: 12.5px;
    user-select: text;
    -webkit-user-select: text;
  }
  .input-bar input::placeholder {
    color: var(--text-muted);
  }
  .send-pill {
    width: 30px;
    height: 30px;
    border-radius: 50%;
    border: none;
    background: rgba(129, 140, 248, 0.22);
    color: #c7d2fe;
    cursor: pointer;
    display: flex;
    align-items: center;
    justify-content: center;
    font-size: 13px;
    transition: all 0.16s ease;
  }
  .send-pill:hover {
    background: var(--accent);
    color: white;
  }

  /* Historial y Ajustes Inline */
  .scroll-list {
    flex: 1;
    overflow-y: auto;
    display: flex;
    flex-direction: column;
    gap: 6px;
    padding-right: 2px;
  }
  .scroll-list::-webkit-scrollbar {
    width: 4px;
  }
  .scroll-list::-webkit-scrollbar-thumb {
    background: rgba(255,255,255,0.15);
    border-radius: 99px;
  }
  .hist-item {
    background: var(--bg-surface);
    border: 1px solid var(--border-subtle);
    border-radius: 14px;
    padding: 8px 12px;
    display: flex;
    align-items: center;
    justify-content: space-between;
    gap: 8px;
    cursor: pointer;
    transition: background 0.15s;
  }
  .hist-item:hover {
    background: var(--bg-surface-hover);
  }
  .hist-text {
    display: flex;
    flex-direction: column;
    min-width: 0;
  }
  .hist-title {
    font-size: 12px;
    font-weight: 500;
    color: var(--text-primary);
    white-space: nowrap;
    overflow: hidden;
    text-overflow: ellipsis;
  }
  .hist-cmd {
    font-size: 10.5px;
    font-family: monospace;
    color: #93c5fd;
    white-space: nowrap;
    overflow: hidden;
    text-overflow: ellipsis;
  }
  .hist-time {
    font-size: 10px;
    color: var(--text-muted);
    flex-shrink: 0;
  }

  /* Formulario de ajustes inline */
  .settings-group {
    display: flex;
    flex-direction: column;
    gap: 9px;
    overflow-y: auto;
    flex: 1;
  }
  .field-row {
    background: var(--bg-surface);
    border: 1px solid var(--border-subtle);
    border-radius: 14px;
    padding: 8px 12px;
    display: flex;
    flex-direction: column;
    gap: 4px;
  }
  .field-label {
    font-size: 10.5px;
    color: var(--text-secondary);
  }
  .field-input {
    background: rgba(0,0,0,0.35);
    border: 1px solid rgba(255,255,255,0.08);
    border-radius: 8px;
    padding: 5px 8px;
    color: var(--text-primary);
    font-size: 12px;
    outline: none;
    user-select: text;
    -webkit-user-select: text;
  }
  .toggle-row {
    background: var(--bg-surface);
    border: 1px solid var(--border-subtle);
    border-radius: 14px;
    padding: 9px 12px;
    display: flex;
    align-items: center;
    justify-content: space-between;
    font-size: 12px;
  }
  .save-btn {
    margin-top: auto;
    height: 36px;
    border-radius: 999px;
    border: none;
    background: var(--accent);
    color: white;
    font-weight: 600;
    font-size: 12.5px;
    cursor: pointer;
  }
</style>
</head>
<body data-state="ready">
<div class="island-wrapper">
  <div class="island">
    <div class="ambient-glow"></div>

    <!-- MODO PÍLDORA COMPACTA (Estilo Coucou Notch) -->
    <div class="compact-bar">
      <div class="mochi-avatar" onclick="toggleCompact(false)" title="Expandir Isla">
        <div class="mochi-face">
          <div class="mochi-eye"></div>
          <div class="mochi-eye"></div>
        </div>
      </div>
      <div class="compact-center" onclick="toggleCompact(false)">
        <div class="compact-title" id="compactTitle">No Hands · Listo</div>
        <div class="compact-sub" id="compactSub">Toca para hablar o expandir</div>
      </div>
      <div class="compact-actions">
        <button class="icon-pill mic-mini" onclick="sendAction('toggle_mic')" title="Hablar / Detener">🎙️</button>
        <button class="icon-pill" onclick="toggleCompact(false)" title="Expandir">⌄</button>
      </div>
    </div>

    <!-- MODO ISLA EXPANDIDA -->
    <div class="expanded-view">
      <div class="island-header">
        <div class="header-left">
          <div class="mochi-avatar" onclick="sendAction('toggle_mic')" title="Toca a Mochi para hablar">
            <div class="mochi-face">
              <div class="mochi-eye"></div>
              <div class="mochi-eye"></div>
            </div>
          </div>
          <div class="brand-stack">
            <div class="brand-name">
              No Hands
              <span class="drag-pill" title="Arrastra aquí para mover la isla"></span>
            </div>
            <div class="brand-status" id="headerStatus">Fedora Workstation · En línea</div>
          </div>
        </div>

        <div class="header-nav">
          <button class="nav-btn active" id="btnTabMain" onclick="switchTab('main')" title="Asistente">✨</button>
          <button class="nav-btn" id="btnTabHist" onclick="switchTab('history')" title="Historial">🕒</button>
          <button class="nav-btn" id="btnTabSet" onclick="switchTab('settings')" title="Ajustes">⚙️</button>
          <button class="nav-btn" onclick="toggleCompact(true)" title="Modo Píldora (Coucou)">—</button>
          <button class="nav-btn close-btn" onclick="sendAction('close_app')" title="Cerrar">✕</button>
        </div>
      </div>

      <!-- TAB 1: ASISTENTE PRINCIPAL -->
      <div class="tab-panel active" id="tab-main">
        <div class="voice-stage">
          <div class="stage-info">
            <div class="stage-title" id="stageTitle">Listo para escucharte</div>
            <div class="stage-subtitle" id="stageSubtitle">Presiona Hablar o usa la barra espaciadora</div>
          </div>

          <div class="wave-bars">
            <div class="wave-bar"></div>
            <div class="wave-bar"></div>
            <div class="wave-bar"></div>
            <div class="wave-bar"></div>
            <div class="wave-bar"></div>
          </div>

          <button class="talk-pill-btn" id="mainMicBtn" onclick="sendAction('toggle_mic')">
            <span id="mainMicIcon">🎙️</span>
            <span id="mainMicLabel">Hablar</span>
          </button>
        </div>

        <!-- Tarjeta de última orden y comando -->
        <div class="result-card">
          <div class="result-top">
            <div class="spoken-quote" id="spokenQuote">«Esperando tu orden...»</div>
            <span class="badge-status" id="resultBadge">En espera</span>
          </div>
          <div class="cmd-pill">
            <span class="cmd-code" id="cmdCode"># El comando Bash aparecerá aquí</span>
            <div class="cmd-actions">
              <button class="mini-act-btn" onclick="sendAction('copy_cmd')" title="Copiar comando">📋</button>
              <button class="mini-act-btn" onclick="sendAction('rerun_cmd')" title="Volver a ejecutar">▶</button>
            </div>
          </div>
        </div>

        <!-- Píldoras de acción rápida en 1 clic -->
        <div class="quick-section">
          <div class="section-caption">Acciones rápidas · 1 Clic</div>
          <div class="chips-grid">
            <button class="chip" onclick="runQuick('Sube el volumen', 'wpctl set-volume @DEFAULT_AUDIO_SINK@ 5%+')">🔊 Vol +</button>
            <button class="chip" onclick="runQuick('Baja el volumen', 'wpctl set-volume @DEFAULT_AUDIO_SINK@ 5%-')">🔉 Vol -</button>
            <button class="chip" onclick="runQuick('Silenciar audio', 'wpctl set-mute @DEFAULT_AUDIO_SINK@ toggle')">🔇 Mute</button>
            <button class="chip" onclick="runQuick('Play / Pause multimedia', 'playerctl play-pause')">⏯️ Media</button>
            <button class="chip" onclick="runQuick('Siguiente pista', 'playerctl next')">⏭️ Sig.</button>
            <button class="chip" onclick="runQuick('Abrir terminal', 'ptyxis &')">💻 Terminal</button>
            <button class="chip" onclick="runQuick('Abrir archivos', 'nautilus &')">📁 Archivos</button>
            <button class="chip" onclick="runQuick('Bloquear pantalla', 'loginctl lock-session')">🔒 Bloquear</button>
          </div>
        </div>

        <!-- Input minimalista inferior -->
        <div class="input-bar">
          <input type="text" id="manualInput" placeholder="Escribe una orden o presiona Espacio..." onkeydown="onInputKey(event)" />
          <button class="send-pill" onclick="submitManualText()" title="Enviar">↵</button>
        </div>
      </div>

      <!-- TAB 2: HISTORIAL -->
      <div class="tab-panel" id="tab-history">
        <div style="display:flex;justify-content:space-between;align-items:center;">
          <span class="section-caption">Órdenes recientes</span>
          <button class="mini-act-btn" onclick="clearHistoryUI()">Limpiar 🗑️</button>
        </div>
        <div class="scroll-list" id="historyContainer">
          <div style="font-size:12px;color:var(--text-muted);text-align:center;margin-top:40px;">
            Aún no hay comandos ejecutados en esta sesión.
          </div>
        </div>
      </div>

      <!-- TAB 3: AJUSTES -->
      <div class="tab-panel" id="tab-settings">
        <div class="settings-group">
          <div class="field-row">
            <span class="field-label">URL del servidor LLM (Ollama / LM Studio)</span>
            <input class="field-input" id="cfgUrl" type="text" value="http://localhost:11434/api/generate" />
          </div>
          <div class="field-row">
            <span class="field-label">Modelo Local</span>
            <input class="field-input" id="cfgModel" type="text" value="gemma4:latest" />
          </div>
          <div class="field-row">
            <span class="field-label">Idioma Whisper (es, en, auto)</span>
            <input class="field-input" id="cfgLang" type="text" value="es" />
          </div>
          <div class="field-row">
            <span class="field-label">Teclas físicas activas (Global GNOME)</span>
            <div style="display:flex;gap:6px;align-items:center;margin-top:2px;">
              <input class="field-input" id="cfgShortcut" type="text" value="<Super>v" style="flex:1;" placeholder="Ej: XF86AudioRecord o <Super>v" />
              <button class="mini-act-btn" id="btnCaptureKey" onclick="startKeyCapture()" title="Presiona para detectar la tecla de tu teclado">🎹 Capturar tecla</button>
            </div>
            <span style="font-size:10px;color:var(--text-muted);margin-top:2px;">
              Incluye por defecto: <b>Botón Micrófono</b> (XF86AudioMicMute) y <b>Botón Record</b> (XF86AudioRecord).
            </span>
          </div>
          <div class="toggle-row">
            <span>Notificaciones de escritorio GNOME</span>
            <input type="checkbox" id="cfgNotif" checked />
          </div>
          <div class="toggle-row">
            <span>Respuesta por voz (espeak-ng)</span>
            <input type="checkbox" id="cfgTts" />
          </div>
        </div>
        <div style="display:flex;gap:8px;margin-top:auto;">
          <button class="save-btn" style="flex:1;" onclick="saveSettingsUI()">Guardar Configuración</button>
          <button class="mini-act-btn" style="height:36px;padding:0 12px;border-radius:999px;color:#fda4af;" onclick="sendAction('quit_app')" title="Detener proceso en segundo plano">Apagar</button>
        </div>
      </div>
    </div>
  </div>
</div>

<script>
  function postToPy(payload) {
    if (window.webkit && window.webkit.messageHandlers && window.webkit.messageHandlers.pybridge) {
      window.webkit.messageHandlers.pybridge.postMessage(JSON.stringify(payload));
    }
  }

  function sendAction(action, data = {}) {
    postToPy({ action, ...data });
  }

  function toggleCompact(compact) {
    if (compact) {
      document.body.classList.add('compact');
    } else {
      document.body.classList.remove('compact');
    }
    sendAction('set_compact', { compact });
  }

  function switchTab(tabName) {
    ['main', 'history', 'settings'].forEach(t => {
      document.getElementById('tab-' + t).classList.toggle('active', t === tabName);
    });
    document.getElementById('btnTabMain').classList.toggle('active', tabName === 'main');
    document.getElementById('btnTabHist').classList.toggle('active', tabName === 'history');
    document.getElementById('btnTabSet').classList.toggle('active', tabName === 'settings');
  }

  function submitManualText() {
    const inp = document.getElementById('manualInput');
    const text = inp.value.trim();
    if (!text) return;
    inp.value = '';
    sendAction('manual_text', { text });
  }

  function onInputKey(e) {
    if (e.key === 'Enter') {
      e.preventDefault();
      submitManualText();
    }
  }

  function runQuick(label, cmd) {
    sendAction('quick_cmd', { label, cmd });
  }

  let capturingKey = false;
  window.startKeyCapture = function() {
    capturingKey = true;
    const btn = document.getElementById('btnCaptureKey');
    btn.textContent = '🔴 Presiona tu botón...';
    sendAction('start_key_capture');
  };

  window.uiKeyCaptured = function(accel) {
    capturingKey = false;
    document.getElementById('cfgShortcut').value = accel;
    document.getElementById('btnCaptureKey').textContent = '✅ Capturada';
    setTimeout(() => {
      document.getElementById('btnCaptureKey').textContent = '🎹 Capturar tecla';
    }, 1800);
  };

  // Atajo con Barra Espaciadora o teclas multimedia de Mic/Record cuando la ventana tiene foco
  document.addEventListener('keydown', (e) => {
    if (capturingKey) {
      e.preventDefault();
      let mods = '';
      if (e.metaKey) mods += '<Super>';
      if (e.ctrlKey) mods += '<Control>';
      if (e.altKey) mods += '<Alt>';
      if (e.shiftKey) mods += '<Shift>';
      const k = e.key === 'AudioMicMute' || e.code === 'F20' ? 'XF86AudioMicMute'
              : e.key === 'MediaRecord' ? 'XF86AudioRecord'
              : e.key.length === 1 ? mods + e.key.toLowerCase()
              : mods + e.key;
      window.uiKeyCaptured(k);
      return;
    }
    if (e.key === 'AudioMicMute' || e.key === 'MediaRecord' || e.code === 'F20') {
      e.preventDefault();
      sendAction('toggle_mic');
      return;
    }
    const tag = document.activeElement ? document.activeElement.tagName.toLowerCase() : '';
    if (e.code === 'Space' && tag !== 'input' && tag !== 'textarea') {
      e.preventDefault();
      sendAction('toggle_mic');
    }
  });

  // Funciones llamadas desde Python
  window.uiSetState = function(state, title, subtitle) {
    document.body.setAttribute('data-state', state);
    document.getElementById('stageTitle').textContent = title;
    document.getElementById('stageSubtitle').textContent = subtitle;
    document.getElementById('compactTitle').textContent = title;
    document.getElementById('compactSub').textContent = subtitle;

    const micIcon = document.getElementById('mainMicIcon');
    const micLabel = document.getElementById('mainMicLabel');
    if (state === 'recording') {
      micIcon.textContent = '⏹️';
      micLabel.textContent = 'Listo';
    } else {
      micIcon.textContent = '🎙️';
      micLabel.textContent = 'Hablar';
    }
  };

  window.uiUpdateInteraction = function(userText, command, statusText) {
    document.getElementById('spokenQuote').textContent = '«' + userText + '»';
    document.getElementById('cmdCode').textContent = command;
    document.getElementById('resultBadge').textContent = statusText;
    document.getElementById('compactSub').textContent = command !== '—' ? command : statusText;
  };

  let historyEmpty = true;
  window.uiAddHistory = function(userText, command, success, timeStr) {
    const container = document.getElementById('historyContainer');
    if (historyEmpty) {
      container.innerHTML = '';
      historyEmpty = false;
    }
    const item = document.createElement('div');
    item.className = 'hist-item';
    item.onclick = () => sendAction('quick_cmd', { label: userText, cmd: command });
    item.innerHTML = `
      <div class="hist-text">
        <div class="hist-title">${success ? '✅' : '⚠️'} ${userText}</div>
        <div class="hist-cmd">${command}</div>
      </div>
      <div class="hist-time">${timeStr}</div>
    `;
    container.prepend(item);
  };

  window.clearHistoryUI = function() {
    historyEmpty = true;
    document.getElementById('historyContainer').innerHTML = `
      <div style="font-size:12px;color:var(--text-muted);text-align:center;margin-top:40px;">
        Historial limpio.
      </div>
    `;
  };

  window.uiLoadConfig = function(cfg) {
    document.getElementById('cfgUrl').value = cfg.ollama_url || '';
    document.getElementById('cfgModel').value = cfg.ollama_model || '';
    document.getElementById('cfgLang').value = cfg.whisper_language || 'es';
    document.getElementById('cfgShortcut').value = cfg.custom_shortcut || '<Super>v';
    document.getElementById('cfgNotif').checked = !!cfg.enable_notifications;
    document.getElementById('cfgTts').checked = !!cfg.enable_tts;
  };

  window.saveSettingsUI = function() {
    const cfg = {
      ollama_url: document.getElementById('cfgUrl').value.trim(),
      ollama_model: document.getElementById('cfgModel').value.trim(),
      whisper_language: document.getElementById('cfgLang').value.trim(),
      custom_shortcut: document.getElementById('cfgShortcut').value.trim() || '<Super>v',
      enable_notifications: document.getElementById('cfgNotif').checked,
      enable_tts: document.getElementById('cfgTts').checked
    };
    sendAction('save_settings', { config: cfg });
    switchTab('main');
  };
</script>
</body>
</html>
"""


class AssistantWindow(Gtk.ApplicationWindow):
    EXPANDED_WIDTH = 436
    EXPANDED_HEIGHT = 472
    COMPACT_WIDTH = 410
    COMPACT_HEIGHT = 82

    def __init__(self, app, engine: AssistantEngine):
        super().__init__(application=app)
        self.engine = engine
        self.last_command = ""
        self.last_user_text = ""

        self.set_title("No Hands PC")
        self.set_decorated(False)
        self.set_resizable(False)
        self.set_default_size(self.EXPANDED_WIDTH, self.EXPANDED_HEIGHT)

        # Aplicar transparencia limpia al contenedor de ventana GTK4
        css_provider = Gtk.CssProvider()
        css_provider.load_from_data(b"""
            window, window.background {
                background-color: transparent;
                background-image: none;
                box-shadow: none;
                border: none;
            }
        """)
        Gtk.StyleContext.add_provider_for_display(
            Gdk.Display.get_default(),
            css_provider,
            Gtk.STYLE_PROVIDER_PRIORITY_APPLICATION
        )

        # Overlay con WebKit + zona superior de arrastre nativo Wayland
        self.overlay = Gtk.Overlay()
        self.overlay.set_size_request(self.EXPANDED_WIDTH, self.EXPANDED_HEIGHT)
        self.set_child(self.overlay)

        # Configurar puente JS -> Python en WebKit 6.0
        self.ucm = WebKit.UserContentManager()
        self.ucm.connect("script-message-received::pybridge", self._on_js_message)
        self.ucm.register_script_message_handler("pybridge", None)

        self.webview = WebKit.WebView(user_content_manager=self.ucm)
        rgba = Gdk.RGBA()
        rgba.parse("rgba(0,0,0,0)")
        self.webview.set_background_color(rgba)
        self.webview.load_html(COUCOU_HTML, None)
        self.webview.connect("load-changed", self._on_load_changed)
        self.overlay.set_child(self.webview)

        # Barra de arrastre nativa (WindowHandle) sobre el título de la isla
        self.drag_handle = Gtk.WindowHandle()
        drag_box = Gtk.Box()
        drag_box.set_size_request(195, 42)
        self.drag_handle.set_child(drag_box)
        self.drag_handle.set_halign(Gtk.Align.START)
        self.drag_handle.set_valign(Gtk.Align.START)
        self.drag_handle.set_margin_start(58)
        self.drag_handle.set_margin_top(6)
        self.overlay.add_overlay(self.drag_handle)

        # Controlador de teclado nativo GDK (para detectar XF86AudioMicMute / XF86AudioRecord y captura de teclas)
        self.capturing_key = False
        key_ctrl = Gtk.EventControllerKey()
        key_ctrl.set_propagation_phase(Gtk.PropagationPhase.CAPTURE)
        key_ctrl.connect("key-pressed", self._on_gdk_key_pressed)
        self.add_controller(key_ctrl)

    def _on_gdk_key_pressed(self, controller, keyval, keycode, state):
        if self.capturing_key:
            # Ignorar si solo es un modificador aislado
            if keyval in (
                Gdk.KEY_Shift_L, Gdk.KEY_Shift_R,
                Gdk.KEY_Control_L, Gdk.KEY_Control_R,
                Gdk.KEY_Alt_L, Gdk.KEY_Alt_R,
                Gdk.KEY_Super_L, Gdk.KEY_Super_R,
                Gdk.KEY_Meta_L, Gdk.KEY_Meta_R,
            ):
                return False
            self.capturing_key = False
            clean_mods = state & Gtk.accelerator_get_default_mod_mask()
            accel = Gtk.accelerator_name(keyval, clean_mods)
            if accel:
                self._eval_js(f"if(window.uiKeyCaptured) window.uiKeyCaptured({json.dumps(accel)});")
            return True

        # Si presiona la tecla física de Micrófono o Record con la ventana activa
        if keyval in (Gdk.KEY_AudioMicMute, Gdk.KEY_AudioRecord, Gdk.KEY_F20):
            self.on_mic_toggle()
            return True
        return False

    def _on_load_changed(self, webview, load_event):
        if load_event == WebKit.LoadEvent.FINISHED:
            cfg_json = json.dumps(self.engine.config)
            self._eval_js(f"if(window.uiLoadConfig) window.uiLoadConfig({cfg_json});")

    def _eval_js(self, script: str):
        GLib.idle_add(
            lambda: self.webview.evaluate_javascript(script, -1, None, None, None, None, None) or False
        )

    def _on_js_message(self, ucm, js_result):
        try:
            raw = js_result.to_string()
            data = json.loads(raw)
        except Exception as e:
            print(f"Error leyendo mensaje JS: {e}")
            return

        action = data.get("action")
        if action == "toggle_mic":
            self.on_mic_toggle()
        elif action == "manual_text":
            text = data.get("text", "").strip()
            if text:
                threading.Thread(target=self._process_command_pipeline, args=(text,), daemon=True).start()
        elif action == "quick_cmd":
            label = data.get("label", "Acción rápida")
            cmd = data.get("cmd", "").strip()
            if cmd and cmd != "CANCELADO":
                threading.Thread(target=self._execute_direct_command, args=(label, cmd), daemon=True).start()
        elif action == "copy_cmd":
            if self.last_command and self.last_command != "—":
                clipboard = self.get_display().get_clipboard()
                clipboard.set(self.last_command)
                self.engine.send_notification("Portapapeles", "Comando copiado al portapapeles")
        elif action == "rerun_cmd":
            if self.last_command and self.last_command not in ("—", "CANCELADO"):
                threading.Thread(
                    target=self._execute_direct_command,
                    args=(self.last_user_text or "Re-ejecución", self.last_command),
                    daemon=True
                ).start()
        elif action == "start_key_capture":
            self.capturing_key = True
        elif action == "set_compact":
            compact = bool(data.get("compact", False))
            self._set_compact_size(compact)
        elif action == "save_settings":
            new_cfg = data.get("config", {})
            self.engine.config.update(new_cfg)
            save_config(self.engine.config)
            register_gnome_shortcuts(self.engine.config.get("custom_shortcut", "<Super>v"))
            self.set_status("success", "Configuración guardada", "Atajos y preferencias actualizados")
        elif action == "close_app":
            # Oculta la isla manteniendo el proceso listo para responder al botón de Mic/Record al instante
            self.set_visible(False)
        elif action == "quit_app":
            app = self.get_application()
            if app:
                app.quit()

    def _set_compact_size(self, compact: bool):
        if compact:
            self.overlay.set_size_request(self.COMPACT_WIDTH, self.COMPACT_HEIGHT)
            self.set_default_size(self.COMPACT_WIDTH, self.COMPACT_HEIGHT)
        else:
            self.overlay.set_size_request(self.EXPANDED_WIDTH, self.EXPANDED_HEIGHT)
            self.set_default_size(self.EXPANDED_WIDTH, self.EXPANDED_HEIGHT)

    def set_status(self, state: str, title: str, subtitle: str = ""):
        js = f"if(window.uiSetState) window.uiSetState({json.dumps(state)}, {json.dumps(title)}, {json.dumps(subtitle)});"
        self._eval_js(js)

    def on_mic_toggle(self):
        if not self.engine.is_recording:
            ok = self.engine.start_recording()
            if ok:
                self.set_status("recording", "Escuchando tu voz...", "Di tu orden y presiona Listo o Espacio")
            else:
                self.set_status("error", "Error de micrófono", "No se pudo iniciar PipeWire / pw-record")
        else:
            self.set_status("transcribing", "Transcribiendo...", "Procesando voz con Faster-Whisper (INT8)")
            threading.Thread(target=self._process_recorded_audio, daemon=True).start()

    def _process_recorded_audio(self):
        wav_path = self.engine.stop_recording()
        if not wav_path:
            self.set_status("cancelled", "Audio muy corto", "Mantén un poco más al hablar")
            return

        user_text = self.engine.transcribe_audio(wav_path)
        if not user_text:
            self.set_status("cancelled", "Sin voz detectada", "Intenta hablar más cerca del micrófono")
            return

        self._process_command_pipeline(user_text)

    def _execute_direct_command(self, label: str, command: str):
        self.last_user_text = label
        self.last_command = command
        self.set_status("executing", "Ejecutando acción...", command)
        self._update_interaction_view(label, command, "Ejecutando...")
        success, msg = self.engine.execute_command(command)
        if success:
            self.set_status("success", "Acción completada", f"Ejecutado: {label}")
            self._update_interaction_view(label, command, "✅ Completado")
            self.engine.send_notification("No Hands PC", f"{label}\n→ {command}")
            self.engine.speak_feedback("Listo")
        else:
            self.set_status("error", "Error al ejecutar", msg)
            self._update_interaction_view(label, command, "❌ Error")
        self._add_to_history(label, command, success)

    def _process_command_pipeline(self, user_text: str):
        self.last_user_text = user_text
        self._update_interaction_view(user_text, "Analizando con Gemma...", "Pensando...")
        self.set_status("thinking", "Gemma pensando...", f"«{user_text}»")

        command = self.engine.ask_llm(user_text)

        if command == "ERROR_CONEXION_LLM":
            self.set_status("error", "LLM desconectado", "Inicia Ollama o LM Studio primero")
            self._update_interaction_view(user_text, "—", "Sin conexión LLM")
            return
        elif command == "ERROR_LLM" or not command:
            self.set_status("error", "Error del modelo", "No hubo respuesta válida del LLM")
            self._update_interaction_view(user_text, "—", "Error LLM")
            return
        elif command == "CANCELAR":
            self.set_status("cancelled", "Orden descartada", "No es un comando seguro de sistema")
            self._update_interaction_view(user_text, "CANCELADO", "Cancelado")
            self._add_to_history(user_text, "CANCELADO", False)
            return

        self.last_command = command
        self.set_status("executing", "Ejecutando en Fedora...", command)
        self._update_interaction_view(user_text, command, "Ejecutando...")

        success, msg = self.engine.execute_command(command)
        if success:
            self.set_status("success", "Acción completada", command)
            self._update_interaction_view(user_text, command, "✅ Ejecutado")
            self.engine.send_notification("Comando Ejecutado", f"{user_text}\n→ {command}")
            self.engine.speak_feedback("Comando ejecutado")
        else:
            self.set_status("error", "Fallo en ejecución", msg)
            self._update_interaction_view(user_text, command, "❌ Falló")

        self._add_to_history(user_text, command, success)

    def _update_interaction_view(self, user_text: str, command: str, status_text: str):
        js = (
            f"if(window.uiUpdateInteraction) "
            f"window.uiUpdateInteraction({json.dumps(user_text)}, {json.dumps(command)}, {json.dumps(status_text)});"
        )
        self._eval_js(js)

    def _add_to_history(self, user_text: str, command: str, success: bool):
        time_str = datetime.now().strftime("%H:%M")
        js = (
            f"if(window.uiAddHistory) "
            f"window.uiAddHistory({json.dumps(user_text)}, {json.dumps(command)}, {json.dumps(success)}, {json.dumps(time_str)});"
        )
        self._eval_js(js)
