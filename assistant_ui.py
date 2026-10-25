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


EAGLE_SVG_TEMPLATE = r"""
<svg class="eagle-svg" viewBox="100 85 312 330" xmlns="http://www.w3.org/2000/svg">
  <g class="eagle-whole">
    <!-- Domo superior -->
    <path class="eagle-crown" d="M 164 176 C 188 102, 324 102, 348 176"
          fill="none" stroke="#f26422" stroke-width="15" stroke-linecap="round"/>

    <!-- Plumas laterales izquierdas -->
    <g class="eagle-feathers-l">
      <path d="M 158 196 L 132 346 L 166 324 L 175 292"
            fill="none" stroke="#f26422" stroke-width="14" stroke-linecap="round" stroke-linejoin="round"/>
      <path d="M 171 312 L 180 378 L 216 338"
            fill="none" stroke="#f26422" stroke-width="14" stroke-linecap="round" stroke-linejoin="round"/>
      <path d="M 154 268 L 143 332"
            fill="none" stroke="#f7ead9" stroke-width="12" stroke-linecap="round"/>
      <path d="M 192 314 Q 189 332 192 346"
            fill="none" stroke="#f7a44c" stroke-width="10" stroke-linecap="round"/>
    </g>

    <!-- Plumas laterales derechas -->
    <g class="eagle-feathers-r">
      <path d="M 354 196 L 380 346 L 346 324 L 337 292"
            fill="none" stroke="#f26422" stroke-width="14" stroke-linecap="round" stroke-linejoin="round"/>
      <path d="M 341 312 L 332 378 L 296 338"
            fill="none" stroke="#f26422" stroke-width="14" stroke-linecap="round" stroke-linejoin="round"/>
      <path d="M 358 268 L 369 332"
            fill="none" stroke="#f7ead9" stroke-width="12" stroke-linecap="round"/>
      <path d="M 320 314 Q 323 332 320 346"
            fill="none" stroke="#f7a44c" stroke-width="10" stroke-linecap="round"/>
    </g>

    <!-- Pechera central en V -->
    <path class="eagle-chest" d="M 208 320 C 208 354, 232 372, 256 388 C 280 372, 304 354, 304 320"
          fill="none" stroke="#f7ead9" stroke-width="14" stroke-linecap="round" stroke-linejoin="round"/>

    <!-- Ojos y arcos oculares -->
    <g class="eagle-eyes">
      <path d="M 181 196 C 171 216, 182 238, 204 242"
            fill="none" stroke="#f7ead9" stroke-width="10" stroke-linecap="round"/>
      <path d="M 331 196 C 341 216, 330 238, 308 242"
            fill="none" stroke="#f7ead9" stroke-width="10" stroke-linecap="round"/>

      <g class="eagle-pupils">
        <circle class="eagle-iris" cx="204" cy="214" r="18" fill="#161820" stroke="#f26422" stroke-width="10"/>
        <circle class="eagle-glint" cx="197" cy="210" r="5" fill="#f7ead9"/>

        <circle class="eagle-iris" cx="308" cy="214" r="18" fill="#161820" stroke="#f26422" stroke-width="10"/>
        <circle class="eagle-glint" cx="315" cy="210" r="5" fill="#f7ead9"/>
      </g>
    </g>

    <!-- Cejas expresivas -->
    <path class="eagle-brows" d="M 180 184 L 228 206 C 242 192, 270 192, 284 206 L 332 184"
          fill="none" stroke="#f7ead9" stroke-width="13.5" stroke-linecap="round" stroke-linejoin="round"/>

    <!-- Mejillas ámbar -->
    <ellipse class="eagle-cheek" cx="177" cy="250" rx="12" ry="7" fill="#f7a44c"/>
    <ellipse class="eagle-cheek" cx="335" cy="250" rx="12" ry="7" fill="#f7a44c"/>

    <!-- Pico articulado (mandíbula inferior + pico ganchudo superior) -->
    <g class="eagle-beak-group">
      <g class="eagle-jaw-lower">
        <path d="M 204 264 C 216 270, 228 278, 236 288"
              fill="none" stroke="#f7a44c" stroke-width="8.5" stroke-linecap="round"/>
        <path d="M 308 264 C 296 270, 284 278, 276 288"
              fill="none" stroke="#f7a44c" stroke-width="8.5" stroke-linecap="round"/>
        <!-- Lengua/interior sutil cuando abre el pico al hablar/interactuar -->
        <path class="eagle-mouth-open" d="M 238 270 Q 256 292 274 270 Z" fill="#e03228" opacity="0"/>
      </g>

      <g class="eagle-beak-upper">
        <path d="M 256 210
                 C 238 210, 232 228, 226 244
                 C 220 256, 200 256, 200 262
                 C 200 266, 224 268, 236 278
                 C 246 286, 251 302, 256 312
                 C 261 302, 266 286, 276 278
                 C 288 268, 312 266, 312 262
                 C 312 256, 292 256, 286 244
                 C 280 228, 274 210, 256 210 Z"
              fill="#f7a44c"/>
        <ellipse cx="241" cy="233" rx="3.8" ry="6.5" transform="rotate(18 241 233)" fill="#161820"/>
        <ellipse cx="271" cy="233" rx="3.8" ry="6.5" transform="rotate(-18 271 233)" fill="#161820"/>
        <line x1="256" y1="228" x2="256" y2="288" stroke="#f7ead9" stroke-width="6.5" stroke-linecap="round"/>
      </g>
    </g>
  </g>
</svg>
"""


COUCOU_HTML = r"""<!DOCTYPE html>
<html lang="es">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1.0">
<style>
  :root {
    --bg-island: #161820;
    --bg-surface: rgba(255, 255, 255, 0.035);
    --bg-surface-hover: rgba(242, 100, 34, 0.09);
    --border-subtle: rgba(247, 234, 217, 0.09);
    --border-neon: rgba(242, 100, 34, 0.55);
    --text-primary: #f7ead9;
    --text-secondary: #a8a29e;
    --text-muted: #6b6661;
    --accent-orange: #f26422;
    --accent-amber: #f7a44c;
    --accent-red: #e03228;
    --accent-glow: rgba(242, 100, 34, 0.28);
    --recording: #ff453a;
    --recording-glow: rgba(255, 69, 58, 0.48);
    --thinking: #f7a44c;
    --thinking-glow: rgba(247, 164, 76, 0.38);
    --success: #34d399;
    --success-glow: rgba(52, 211, 153, 0.32);

    /* Variables reactivas para seguimiento de cursor del águila */
    --head-x: 0px;
    --head-y: 0px;
    --head-rot: 0deg;
    --eye-x: 0px;
    --eye-y: 0px;
    --beak-y: 0px;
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

  .island-wrapper {
    width: 100%;
    height: 100%;
    padding: 8px;
    display: flex;
    align-items: stretch;
    justify-content: center;
  }

  /* Contenedor minimalista inspirado en el marco neón del logo del águila */
  .island {
    position: relative;
    width: 100%;
    height: 100%;
    background: linear-gradient(160deg, #1b1d26 0%, #13151c 100%);
    border-radius: 30px;
    border: 1.5px solid var(--border-neon);
    box-shadow:
      0 14px 36px rgba(0, 0, 0, 0.72),
      0 0 18px var(--accent-glow),
      0 0 0 1px rgba(247, 164, 76, 0.08) inset;
    display: flex;
    flex-direction: column;
    overflow: hidden;
    transition: border-radius 0.28s cubic-bezier(0.22, 1, 0.36, 1),
                border-color 0.25s ease,
                box-shadow 0.25s ease;
  }

  .ambient-glow {
    position: absolute;
    top: -42px;
    left: 50%;
    transform: translateX(-50%);
    width: 200px;
    height: 68px;
    border-radius: 50%;
    background: radial-gradient(circle, rgba(242, 100, 34, 0.32) 0%, transparent 72%);
    filter: blur(18px);
    pointer-events: none;
    transition: all 0.35s ease;
    z-index: 0;
  }

  body[data-state="recording"] .island {
    border-color: #ff5733;
    box-shadow:
      0 14px 36px rgba(0, 0, 0, 0.75),
      0 0 26px var(--recording-glow);
  }
  body[data-state="recording"] .ambient-glow {
    background: radial-gradient(circle, rgba(255, 69, 58, 0.45) 0%, transparent 75%);
    width: 260px;
  }

  body[data-state="thinking"] .island,
  body[data-state="transcribing"] .island {
    border-color: var(--accent-amber);
    box-shadow:
      0 14px 36px rgba(0, 0, 0, 0.75),
      0 0 22px var(--thinking-glow);
  }

  body[data-state="success"] .island {
    border-color: rgba(52, 211, 153, 0.65);
    box-shadow:
      0 14px 36px rgba(0, 0, 0, 0.75),
      0 0 20px var(--success-glow);
  }

  /* =====================================================
     AVATAR DEL ÁGUILA INTERACTIVA Y SUS ANIMACIONES
     ===================================================== */
  .eagle-avatar {
    width: 44px;
    height: 44px;
    border-radius: 14px;
    background: linear-gradient(145deg, #1e202a 0%, #14161d 100%);
    border: 1.5px solid rgba(242, 100, 34, 0.65);
    box-shadow: 0 0 12px rgba(242, 100, 34, 0.22);
    display: flex;
    align-items: center;
    justify-content: center;
    position: relative;
    cursor: pointer;
    flex-shrink: 0;
    transition: transform 0.22s cubic-bezier(0.34, 1.56, 0.64, 1),
                border-color 0.25s ease,
                box-shadow 0.25s ease;
  }
  .eagle-avatar.large {
    width: 52px;
    height: 52px;
    border-radius: 16px;
  }
  .eagle-avatar:hover {
    transform: scale(1.06);
    border-color: var(--accent-amber);
    box-shadow: 0 0 16px rgba(247, 164, 76, 0.42);
  }
  .eagle-avatar:active {
    transform: scale(0.95);
  }

  .eagle-svg {
    width: 86%;
    height: 86%;
    overflow: visible;
  }

  /* Movimiento continuo de respiración y seguimiento del cursor */
  .eagle-whole {
    transform-origin: 256px 250px;
    transform: translate(var(--head-x), var(--head-y)) rotate(var(--head-rot));
    transition: transform 0.14s ease-out;
    animation: eagle-breathe 3.6s ease-in-out infinite;
  }

  @keyframes eagle-breathe {
    0%, 100% { transform: translate(var(--head-x), var(--head-y)) rotate(var(--head-rot)) scale(1); }
    50% { transform: translate(var(--head-x), calc(var(--head-y) - 4px)) rotate(var(--head-rot)) scale(1.02); }
  }

  .eagle-pupils {
    transform: translate(var(--eye-x), var(--eye-y));
    transition: transform 0.09s ease-out;
  }

  .eagle-eyes {
    transform-origin: 256px 214px;
    animation: eagle-blink 4.8s infinite;
  }

  @keyframes eagle-blink {
    0%, 93%, 100% { transform: scaleY(1); }
    96% { transform: scaleY(0.08); }
  }

  .eagle-brows {
    transform-origin: 256px 195px;
    transition: transform 0.22s cubic-bezier(0.34, 1.56, 0.64, 1);
  }

  .eagle-feathers-l {
    transform-origin: 170px 230px;
    transition: transform 0.22s ease;
  }
  .eagle-feathers-r {
    transform-origin: 342px 230px;
    transition: transform 0.22s ease;
  }

  .eagle-beak-upper {
    transform-origin: 256px 245px;
    transform: translateY(var(--beak-y));
    transition: transform 0.16s ease;
  }
  .eagle-jaw-lower {
    transform-origin: 256px 265px;
    transition: transform 0.16s ease;
  }

  /* Hover sobre el águila: frunce el ceño, eriza plumas y abre ligeramente el pico */
  .eagle-avatar:hover .eagle-brows {
    transform: translateY(4px) scaleY(1.08);
  }
  .eagle-avatar:hover .eagle-feathers-l {
    transform: rotate(6deg) translateX(-4px);
  }
  .eagle-avatar:hover .eagle-feathers-r {
    transform: rotate(-6deg) translateX(4px);
  }
  .eagle-avatar:hover .eagle-beak-upper {
    transform: translateY(-4px);
  }
  .eagle-avatar:hover .eagle-jaw-lower {
    transform: translateY(5px);
  }

  /* Reacción al interactuar (clic, escribir, ejecutar acción) */
  body.eagle-impulse .eagle-whole {
    animation: eagle-perk 0.48s cubic-bezier(0.34, 1.56, 0.64, 1);
  }
  body.eagle-impulse .eagle-feathers-l {
    transform: rotate(12deg) translateX(-7px);
  }
  body.eagle-impulse .eagle-feathers-r {
    transform: rotate(-12deg) translateX(7px);
  }
  body.eagle-impulse .eagle-beak-upper {
    transform: translateY(-7px) scale(1.05);
  }
  body.eagle-impulse .eagle-jaw-lower {
    transform: translateY(8px);
  }
  body.eagle-impulse .eagle-mouth-open {
    opacity: 0.95;
  }

  @keyframes eagle-perk {
    0% { transform: scale(1) rotate(0deg); }
    35% { transform: translateY(-10px) scale(1.1) rotate(-5deg); }
    70% { transform: translateY(2px) scale(1.04) rotate(4deg); }
    100% { transform: scale(1) rotate(0deg); }
  }

  /* ESTADO: ESCUCHANDO (Recording) */
  body[data-state="recording"] .eagle-avatar {
    border-color: var(--recording);
    box-shadow: 0 0 18px var(--recording-glow);
  }
  body[data-state="recording"] .eagle-brows {
    transform: translateY(7px) scaleX(1.03);
  }
  body[data-state="recording"] .eagle-iris {
    stroke: #ff3b30;
    animation: iris-pulse 0.65s infinite alternate;
  }
  body[data-state="recording"] .eagle-feathers-l {
    animation: feather-vibe-l 0.45s infinite alternate ease-in-out;
  }
  body[data-state="recording"] .eagle-feathers-r {
    animation: feather-vibe-r 0.45s infinite alternate ease-in-out;
  }
  body[data-state="recording"] .eagle-beak-upper {
    animation: beak-listen 0.55s infinite alternate ease-in-out;
  }

  @keyframes iris-pulse {
    from { stroke-width: 10; }
    to { stroke-width: 14; }
  }
  @keyframes feather-vibe-l {
    from { transform: rotate(2deg); }
    to { transform: rotate(10deg) translateX(-5px); }
  }
  @keyframes feather-vibe-r {
    from { transform: rotate(-2deg); }
    to { transform: rotate(-10deg) translateX(5px); }
  }
  @keyframes beak-listen {
    from { transform: translateY(0px); }
    to { transform: translateY(-5px); }
  }

  /* ESTADO: PENSANDO / TRANSCRIBIENDO */
  body[data-state="thinking"] .eagle-whole,
  body[data-state="transcribing"] .eagle-whole {
    animation: eagle-scan 1.4s ease-in-out infinite;
  }
  body[data-state="thinking"] .eagle-pupils,
  body[data-state="transcribing"] .eagle-pupils {
    animation: eyes-scan 1.4s ease-in-out infinite;
  }
  body[data-state="thinking"] .eagle-brows,
  body[data-state="transcribing"] .eagle-brows {
    animation: brows-think 1.4s ease-in-out infinite;
  }

  @keyframes eagle-scan {
    0%, 100% { transform: rotate(-6deg) translateY(-2px); }
    50% { transform: rotate(6deg) translateY(2px); }
  }
  @keyframes eyes-scan {
    0%, 100% { transform: translateX(-8px); }
    50% { transform: translateX(8px); }
  }
  @keyframes brows-think {
    0%, 100% { transform: rotate(-4deg) translateY(-3px); }
    50% { transform: rotate(4deg) translateY(-3px); }
  }

  /* ESTADO: EJECUTANDO / ÉXITO (El águila grazna/asiente con energía) */
  body[data-state="executing"] .eagle-beak-upper,
  body[data-state="success"] .eagle-beak-upper {
    animation: beak-squawk-up 0.32s ease-in-out 3;
  }
  body[data-state="executing"] .eagle-jaw-lower,
  body[data-state="success"] .eagle-jaw-lower {
    animation: beak-squawk-down 0.32s ease-in-out 3;
  }
  body[data-state="executing"] .eagle-mouth-open,
  body[data-state="success"] .eagle-mouth-open {
    animation: mouth-flash 0.32s ease-in-out 3;
  }

  @keyframes beak-squawk-up {
    0%, 100% { transform: translateY(0); }
    50% { transform: translateY(-8px); }
  }
  @keyframes beak-squawk-down {
    0%, 100% { transform: translateY(0); }
    50% { transform: translateY(9px); }
  }
  @keyframes mouth-flash {
    0%, 100% { opacity: 0; }
    50% { opacity: 0.9; }
  }

  /* ESTADO: ERROR / CANCELADO */
  body[data-state="error"] .eagle-whole,
  body[data-state="cancelled"] .eagle-whole {
    animation: eagle-shake 0.45s ease-in-out 2;
  }
  @keyframes eagle-shake {
    0%, 100% { transform: translateX(0); }
    25% { transform: translateX(-10px) rotate(-5deg); }
    75% { transform: translateX(10px) rotate(5deg); }
  }

  /* =====================================================
     MODO PÍLDORA COMPACTA
     ===================================================== */
  body.compact .island {
    border-radius: 999px;
    padding: 0 12px;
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

  .compact-center {
    flex: 1;
    min-width: 0;
    display: flex;
    flex-direction: column;
    padding: 0 2px;
    cursor: pointer;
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
    font-size: 13px;
  }
  .icon-pill:hover {
    background: var(--bg-surface-hover);
    border-color: var(--accent-orange);
    transform: translateY(-1px);
  }
  .icon-pill.mic-mini {
    background: rgba(242, 100, 34, 0.16);
    border-color: rgba(242, 100, 34, 0.48);
    color: var(--accent-amber);
  }
  body[data-state="recording"] .icon-pill.mic-mini {
    background: var(--recording);
    border-color: var(--recording);
    color: white;
    animation: pulse-ring 1.2s infinite;
  }

  @keyframes pulse-ring {
    0% { box-shadow: 0 0 0 0 rgba(242, 100, 34, 0.55); }
    70% { box-shadow: 0 0 0 9px rgba(242, 100, 34, 0); }
    100% { box-shadow: 0 0 0 0 rgba(242, 100, 34, 0); }
  }

  /* =====================================================
     MODO ISLA EXPANDIDA (ESTÉTICA MINIMALISTA)
     ===================================================== */
  .expanded-view {
    display: flex;
    flex-direction: column;
    height: 100%;
    padding: 14px 16px;
    z-index: 2;
    gap: 11px;
  }

  .island-header {
    display: flex;
    align-items: center;
    justify-content: space-between;
    height: 44px;
  }

  .header-left {
    display: flex;
    align-items: center;
    gap: 11px;
  }

  .brand-stack {
    display: flex;
    flex-direction: column;
    gap: 1px;
  }
  .brand-name {
    font-size: 13.5px;
    font-weight: 700;
    letter-spacing: -0.01em;
    color: var(--text-primary);
    display: flex;
    align-items: center;
    gap: 7px;
  }
  .drag-pill {
    width: 24px;
    height: 3.5px;
    border-radius: 99px;
    background: rgba(247, 234, 217, 0.18);
    display: inline-block;
  }
  .brand-status {
    font-size: 11px;
    color: var(--text-secondary);
  }

  .header-nav {
    display: flex;
    align-items: center;
    gap: 4px;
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
    background: var(--bg-surface-hover);
    color: var(--accent-amber);
    border-color: rgba(242, 100, 34, 0.32);
  }
  .nav-btn.close-btn:hover {
    background: rgba(224, 50, 40, 0.18);
    color: #fca5a5;
    border-color: rgba(224, 50, 40, 0.4);
  }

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

  /* Escenario de Voz Minimalista */
  .voice-stage {
    background: var(--bg-surface);
    border: 1px solid var(--border-subtle);
    border-radius: 18px;
    padding: 12px 14px;
    display: flex;
    align-items: center;
    justify-content: space-between;
    gap: 12px;
    transition: all 0.25s ease;
  }
  body[data-state="recording"] .voice-stage {
    border-color: rgba(242, 100, 34, 0.45);
    background: rgba(242, 100, 34, 0.08);
  }

  .stage-info {
    display: flex;
    flex-direction: column;
    gap: 2px;
    min-width: 0;
    flex: 1;
  }
  .stage-title {
    font-size: 13.5px;
    font-weight: 600;
    color: var(--text-primary);
  }
  .stage-subtitle {
    font-size: 11px;
    color: var(--text-secondary);
    white-space: nowrap;
    overflow: hidden;
    text-overflow: ellipsis;
  }

  /* Ondas de voz en tonos naranja/ámbar */
  .wave-bars {
    display: none;
    align-items: center;
    gap: 3px;
    height: 20px;
  }
  body[data-state="recording"] .wave-bars {
    display: flex;
  }
  .wave-bar {
    width: 3px;
    background: linear-gradient(180deg, var(--accent-amber), var(--accent-orange));
    border-radius: 99px;
    animation: wave 0.8s ease-in-out infinite;
  }
  .wave-bar:nth-child(1) { height: 8px; animation-delay: 0.0s; }
  .wave-bar:nth-child(2) { height: 18px; animation-delay: 0.15s; }
  .wave-bar:nth-child(3) { height: 12px; animation-delay: 0.3s; }
  .wave-bar:nth-child(4) { height: 19px; animation-delay: 0.1s; }
  .wave-bar:nth-child(5) { height: 9px; animation-delay: 0.25s; }

  @keyframes wave {
    0%, 100% { transform: scaleY(0.4); }
    50% { transform: scaleY(1.15); }
  }

  /* Botón principal de Hablar con gradiente naranja-coral del logo */
  .talk-pill-btn {
    height: 38px;
    padding: 0 16px;
    border-radius: 999px;
    border: 1px solid rgba(247, 164, 76, 0.5);
    background: linear-gradient(135deg, #f26422 0%, #e03228 100%);
    color: #fffaf5;
    font-size: 12.5px;
    font-weight: 600;
    display: flex;
    align-items: center;
    gap: 7px;
    cursor: pointer;
    box-shadow: 0 4px 14px rgba(242, 100, 34, 0.32);
    transition: all 0.18s cubic-bezier(0.22, 1, 0.36, 1);
    flex-shrink: 0;
  }
  .talk-pill-btn:hover {
    transform: translateY(-1px) scale(1.02);
    box-shadow: 0 6px 18px rgba(242, 100, 34, 0.48);
  }
  .talk-pill-btn:active {
    transform: scale(0.96);
  }
  body[data-state="recording"] .talk-pill-btn {
    background: linear-gradient(135deg, #ff453a 0%, #c81e1e 100%);
    border-color: #fca5a5;
    animation: pulse-ring 1.2s infinite;
  }

  /* Tarjeta minimalista de orden y comando */
  .result-card {
    background: var(--bg-surface);
    border: 1px solid var(--border-subtle);
    border-radius: 16px;
    padding: 10px 12px;
    display: flex;
    flex-direction: column;
    gap: 6px;
  }

  .result-top {
    display: flex;
    align-items: center;
    justify-content: space-between;
    gap: 8px;
  }
  .spoken-quote {
    font-size: 12px;
    font-weight: 500;
    color: var(--text-primary);
    white-space: nowrap;
    overflow: hidden;
    text-overflow: ellipsis;
  }
  .badge-status {
    font-size: 10px;
    padding: 2px 8px;
    border-radius: 99px;
    background: rgba(242, 100, 34, 0.12);
    border: 1px solid rgba(242, 100, 34, 0.25);
    color: var(--accent-amber);
    flex-shrink: 0;
  }

  .cmd-pill {
    background: rgba(0, 0, 0, 0.38);
    border: 1px solid rgba(247, 234, 217, 0.06);
    border-radius: 10px;
    padding: 6px 10px;
    display: flex;
    align-items: center;
    justify-content: space-between;
    gap: 8px;
  }
  .cmd-code {
    font-family: 'JetBrains Mono', 'Source Code Pro', monospace;
    font-size: 11px;
    color: var(--accent-amber);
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
    background: rgba(255, 255, 255, 0.05);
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
    border-color: rgba(242, 100, 34, 0.35);
    background: rgba(242, 100, 34, 0.14);
  }

  /* Acciones rápidas minimalistas */
  .quick-section {
    display: flex;
    flex-direction: column;
    gap: 5px;
  }
  .section-caption {
    font-size: 10px;
    text-transform: uppercase;
    letter-spacing: 0.07em;
    color: var(--text-muted);
    padding-left: 2px;
  }
  .chips-grid {
    display: flex;
    flex-wrap: wrap;
    gap: 5px;
  }
  .chip {
    background: rgba(255, 255, 255, 0.03);
    border: 1px solid var(--border-subtle);
    border-radius: 999px;
    padding: 5px 10px;
    font-size: 11px;
    color: var(--text-secondary);
    cursor: pointer;
    display: flex;
    align-items: center;
    gap: 5px;
    transition: all 0.15s ease;
  }
  .chip:hover {
    background: var(--bg-surface-hover);
    border-color: rgba(242, 100, 34, 0.45);
    color: var(--text-primary);
    transform: translateY(-1px);
  }
  .chip:active {
    transform: scale(0.96);
  }

  /* Barra inferior minimalista */
  .input-bar {
    margin-top: auto;
    display: flex;
    align-items: center;
    background: rgba(255, 255, 255, 0.04);
    border: 1px solid var(--border-subtle);
    border-radius: 999px;
    padding: 4px 5px 4px 14px;
    gap: 8px;
    transition: border-color 0.2s ease;
  }
  .input-bar:focus-within {
    border-color: var(--accent-orange);
    background: rgba(255, 255, 255, 0.06);
  }
  .input-bar input {
    flex: 1;
    background: transparent;
    border: none;
    outline: none;
    color: var(--text-primary);
    font-size: 12px;
    user-select: text;
    -webkit-user-select: text;
  }
  .input-bar input::placeholder {
    color: var(--text-muted);
  }
  .send-pill {
    width: 28px;
    height: 28px;
    border-radius: 50%;
    border: none;
    background: rgba(242, 100, 34, 0.2);
    color: var(--accent-amber);
    cursor: pointer;
    display: flex;
    align-items: center;
    justify-content: center;
    font-size: 12px;
    transition: all 0.16s ease;
  }
  .send-pill:hover {
    background: var(--accent-orange);
    color: white;
  }

  /* Historial y Ajustes */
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
    background: rgba(242, 100, 34, 0.25);
    border-radius: 99px;
  }
  .hist-item {
    background: var(--bg-surface);
    border: 1px solid var(--border-subtle);
    border-radius: 12px;
    padding: 8px 11px;
    display: flex;
    align-items: center;
    justify-content: space-between;
    gap: 8px;
    cursor: pointer;
    transition: all 0.15s;
  }
  .hist-item:hover {
    background: var(--bg-surface-hover);
    border-color: rgba(242, 100, 34, 0.35);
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
    color: var(--accent-amber);
    white-space: nowrap;
    overflow: hidden;
    text-overflow: ellipsis;
  }
  .hist-time {
    font-size: 10px;
    color: var(--text-muted);
    flex-shrink: 0;
  }

  .settings-group {
    display: flex;
    flex-direction: column;
    gap: 8px;
    overflow-y: auto;
    flex: 1;
  }
  .field-row {
    background: var(--bg-surface);
    border: 1px solid var(--border-subtle);
    border-radius: 12px;
    padding: 7px 11px;
    display: flex;
    flex-direction: column;
    gap: 4px;
  }
  .field-label {
    font-size: 10px;
    color: var(--text-secondary);
  }
  .field-input {
    background: rgba(0,0,0,0.35);
    border: 1px solid rgba(247, 234, 217, 0.08);
    border-radius: 7px;
    padding: 5px 8px;
    color: var(--text-primary);
    font-size: 11.5px;
    outline: none;
    user-select: text;
    -webkit-user-select: text;
  }
  .field-input:focus {
    border-color: var(--accent-orange);
  }
  .toggle-row {
    background: var(--bg-surface);
    border: 1px solid var(--border-subtle);
    border-radius: 12px;
    padding: 8px 11px;
    display: flex;
    align-items: center;
    justify-content: space-between;
    font-size: 11.5px;
  }
  .save-btn {
    margin-top: auto;
    height: 34px;
    border-radius: 999px;
    border: 1px solid rgba(247, 164, 76, 0.45);
    background: linear-gradient(135deg, #f26422 0%, #e03228 100%);
    color: white;
    font-weight: 600;
    font-size: 12px;
    cursor: pointer;
  }
</style>
</head>
<body data-state="ready">
<div class="island-wrapper">
  <div class="island">
    <div class="ambient-glow"></div>

    <!-- MODO PÍLDORA COMPACTA -->
    <div class="compact-bar">
      <div class="eagle-avatar" onclick="triggerEagleImpulse(); toggleCompact(false)" title="Expandir No Hands">
        __EAGLE_SVG__
      </div>
      <div class="compact-center" onclick="triggerEagleImpulse(); toggleCompact(false)">
        <div class="compact-title" id="compactTitle">No Hands · Listo</div>
        <div class="compact-sub" id="compactSub">Toca al águila para hablar o expandir</div>
      </div>
      <div class="compact-actions">
        <button class="icon-pill mic-mini" onclick="triggerEagleImpulse(); sendAction('toggle_mic')" title="Hablar / Detener">🎙️</button>
        <button class="icon-pill" onclick="triggerEagleImpulse(); toggleCompact(false)" title="Expandir">⌄</button>
      </div>
    </div>

    <!-- MODO ISLA EXPANDIDA -->
    <div class="expanded-view">
      <div class="island-header">
        <div class="header-left">
          <div class="eagle-avatar large" onclick="triggerEagleImpulse(); sendAction('toggle_mic')" title="Toca al águila para hablar">
            __EAGLE_SVG__
          </div>
          <div class="brand-stack">
            <div class="brand-name">
              No Hands
              <span class="drag-pill" title="Arrastra aquí para mover"></span>
            </div>
            <div class="brand-status" id="headerStatus">Fedora · En línea</div>
          </div>
        </div>

        <div class="header-nav">
          <button class="nav-btn active" id="btnTabMain" onclick="triggerEagleImpulse(); switchTab('main')" title="Asistente">✨</button>
          <button class="nav-btn" id="btnTabHist" onclick="triggerEagleImpulse(); switchTab('history')" title="Historial">🕒</button>
          <button class="nav-btn" id="btnTabSet" onclick="triggerEagleImpulse(); switchTab('settings')" title="Ajustes">⚙️</button>
          <button class="nav-btn" onclick="triggerEagleImpulse(); toggleCompact(true)" title="Modo Píldora">—</button>
          <button class="nav-btn close-btn" onclick="sendAction('close_app')" title="Ocultar">✕</button>
        </div>
      </div>

      <!-- TAB 1: ASISTENTE PRINCIPAL -->
      <div class="tab-panel active" id="tab-main">
        <div class="voice-stage">
          <div class="stage-info">
            <div class="stage-title" id="stageTitle">Listo para escucharte</div>
            <div class="stage-subtitle" id="stageSubtitle">Presiona Hablar o usa Espacio</div>
          </div>

          <div class="wave-bars">
            <div class="wave-bar"></div>
            <div class="wave-bar"></div>
            <div class="wave-bar"></div>
            <div class="wave-bar"></div>
            <div class="wave-bar"></div>
          </div>

          <button class="talk-pill-btn" id="mainMicBtn" onclick="triggerEagleImpulse(); sendAction('toggle_mic')">
            <span id="mainMicIcon">🎙️</span>
            <span id="mainMicLabel">Hablar</span>
          </button>
        </div>

        <!-- Última orden y comando -->
        <div class="result-card">
          <div class="result-top">
            <div class="spoken-quote" id="spokenQuote">«Esperando tu orden...»</div>
            <span class="badge-status" id="resultBadge">En espera</span>
          </div>
          <div class="cmd-pill">
            <span class="cmd-code" id="cmdCode"># Comando Bash</span>
            <div class="cmd-actions">
              <button class="mini-act-btn" onclick="triggerEagleImpulse(); sendAction('copy_cmd')" title="Copiar comando">📋</button>
              <button class="mini-act-btn" onclick="triggerEagleImpulse(); sendAction('rerun_cmd')" title="Re-ejecutar">▶</button>
            </div>
          </div>
        </div>

        <!-- Acciones rápidas minimalistas -->
        <div class="quick-section">
          <div class="section-caption">Acciones rápidas</div>
          <div class="chips-grid">
            <button class="chip" onclick="runQuick('Sube el volumen', 'wpctl set-volume @DEFAULT_AUDIO_SINK@ 5%+')">🔊 Vol +</button>
            <button class="chip" onclick="runQuick('Baja el volumen', 'wpctl set-volume @DEFAULT_AUDIO_SINK@ 5%-')">🔉 Vol -</button>
            <button class="chip" onclick="runQuick('Silenciar audio', 'wpctl set-mute @DEFAULT_AUDIO_SINK@ toggle')">🔇 Mute</button>
            <button class="chip" onclick="runQuick('Play / Pause', 'playerctl play-pause')">⏯️ Media</button>
            <button class="chip" onclick="runQuick('Siguiente pista', 'playerctl next')">⏭️ Sig.</button>
            <button class="chip" onclick="runQuick('Abrir terminal', 'ptyxis &')">💻 Terminal</button>
            <button class="chip" onclick="runQuick('Abrir archivos', 'nautilus &')">📁 Archivos</button>
            <button class="chip" onclick="runQuick('Bloquear pantalla', 'loginctl lock-session')">🔒 Bloquear</button>
          </div>
        </div>

        <!-- Input minimalista inferior -->
        <div class="input-bar">
          <input type="text" id="manualInput" placeholder="Escribe una orden o presiona Espacio..." onkeydown="onInputKey(event)" oninput="triggerEagleImpulse()" />
          <button class="send-pill" onclick="submitManualText()" title="Enviar">↵</button>
        </div>
      </div>

      <!-- TAB 2: HISTORIAL -->
      <div class="tab-panel" id="tab-history">
        <div style="display:flex;justify-content:space-between;align-items:center;">
          <span class="section-caption">Órdenes recientes</span>
          <button class="mini-act-btn" onclick="triggerEagleImpulse(); clearHistoryUI()">Limpiar</button>
        </div>
        <div class="scroll-list" id="historyContainer">
          <div style="font-size:11.5px;color:var(--text-muted);text-align:center;margin-top:40px;">
            Sin comandos en esta sesión.
          </div>
        </div>
      </div>

      <!-- TAB 3: AJUSTES -->
      <div class="tab-panel" id="tab-settings">
        <div class="settings-group">
          <div class="field-row">
            <span class="field-label">Servidor LLM (Ollama / LM Studio)</span>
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
            <span class="field-label">Atajo Global GNOME</span>
            <div style="display:flex;gap:6px;align-items:center;margin-top:2px;">
              <input class="field-input" id="cfgShortcut" type="text" value="<Super>v" style="flex:1;" />
              <button class="mini-act-btn" id="btnCaptureKey" onclick="startKeyCapture()">🎹 Capturar</button>
            </div>
          </div>
          <div class="toggle-row">
            <span>Notificaciones de escritorio</span>
            <input type="checkbox" id="cfgNotif" checked />
          </div>
          <div class="toggle-row">
            <span>Respuesta por voz (espeak-ng)</span>
            <input type="checkbox" id="cfgTts" />
          </div>
        </div>
        <div style="display:flex;gap:8px;margin-top:auto;">
          <button class="save-btn" style="flex:1;" onclick="triggerEagleImpulse(); saveSettingsUI()">Guardar</button>
          <button class="mini-act-btn" style="height:34px;padding:0 12px;border-radius:999px;color:#fca5a5;" onclick="sendAction('quit_app')">Salir</button>
        </div>
      </div>
    </div>
  </div>
</div>

<script>
  // Seguimiento interactivo del cursor para que el águila mire y mueva la cabeza
  document.addEventListener('mousemove', (e) => {
    const cx = window.innerWidth / 2;
    const cy = 50;
    const dx = (e.clientX - cx) / (window.innerWidth / 2);
    const dy = (e.clientY - cy) / window.innerHeight;

    const root = document.documentElement;
    root.style.setProperty('--head-x', (dx * 6).toFixed(1) + 'px');
    root.style.setProperty('--head-y', (dy * 5).toFixed(1) + 'px');
    root.style.setProperty('--head-rot', (dx * 5.5).toFixed(1) + 'deg');
    root.style.setProperty('--eye-x', (dx * 9).toFixed(1) + 'px');
    root.style.setProperty('--eye-y', (dy * 7).toFixed(1) + 'px');
  });

  document.addEventListener('mouseleave', () => {
    const root = document.documentElement;
    root.style.setProperty('--head-x', '0px');
    root.style.setProperty('--head-y', '0px');
    root.style.setProperty('--head-rot', '0deg');
    root.style.setProperty('--eye-x', '0px');
    root.style.setProperty('--eye-y', '0px');
  });

  let impulseTimer = null;
  function triggerEagleImpulse() {
    document.body.classList.remove('eagle-impulse');
    void document.body.offsetWidth;
    document.body.classList.add('eagle-impulse');
    if (impulseTimer) clearTimeout(impulseTimer);
    impulseTimer = setTimeout(() => {
      document.body.classList.remove('eagle-impulse');
    }, 480);
  }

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
    triggerEagleImpulse();
    sendAction('manual_text', { text });
  }

  function onInputKey(e) {
    if (e.key === 'Enter') {
      e.preventDefault();
      submitManualText();
    }
  }

  function runQuick(label, cmd) {
    triggerEagleImpulse();
    sendAction('quick_cmd', { label, cmd });
  }

  let capturingKey = false;
  window.startKeyCapture = function() {
    capturingKey = true;
    triggerEagleImpulse();
    const btn = document.getElementById('btnCaptureKey');
    btn.textContent = '🔴 Presiona...';
    sendAction('start_key_capture');
  };

  window.uiKeyCaptured = function(accel) {
    capturingKey = false;
    triggerEagleImpulse();
    document.getElementById('cfgShortcut').value = accel;
    document.getElementById('btnCaptureKey').textContent = '✅ Listo';
    setTimeout(() => {
      document.getElementById('btnCaptureKey').textContent = '🎹 Capturar';
    }, 1800);
  };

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
      triggerEagleImpulse();
      sendAction('toggle_mic');
      return;
    }
    const tag = document.activeElement ? document.activeElement.tagName.toLowerCase() : '';
    if (e.code === 'Space' && tag !== 'input' && tag !== 'textarea') {
      e.preventDefault();
      triggerEagleImpulse();
      sendAction('toggle_mic');
    }
  });

  window.uiSetState = function(state, title, subtitle) {
    document.body.setAttribute('data-state', state);
    triggerEagleImpulse();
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
    triggerEagleImpulse();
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
    item.onclick = () => {
      triggerEagleImpulse();
      sendAction('quick_cmd', { label: userText, cmd: command });
    };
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
      <div style="font-size:11.5px;color:var(--text-muted);text-align:center;margin-top:40px;">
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
""".replace("__EAGLE_SVG__", EAGLE_SVG_TEMPLATE)


class AssistantWindow(Gtk.ApplicationWindow):
    EXPANDED_WIDTH = 428
    EXPANDED_HEIGHT = 456
    COMPACT_WIDTH = 400
    COMPACT_HEIGHT = 78

    def __init__(self, app, engine: AssistantEngine):
        super().__init__(application=app)
        self.engine = engine
        self.last_command = ""
        self.last_user_text = ""

        self.set_title("No Hands PC")
        self.set_icon_name("nohandspc")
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
        drag_box.set_size_request(180, 44)
        self.drag_handle.set_child(drag_box)
        self.drag_handle.set_halign(Gtk.Align.START)
        self.drag_handle.set_valign(Gtk.Align.START)
        self.drag_handle.set_margin_start(68)
        self.drag_handle.set_margin_top(10)
        self.overlay.add_overlay(self.drag_handle)

        # Controlador de teclado nativo GDK
        self.capturing_key = False
        key_ctrl = Gtk.EventControllerKey()
        key_ctrl.set_propagation_phase(Gtk.PropagationPhase.CAPTURE)
        key_ctrl.connect("key-pressed", self._on_gdk_key_pressed)
        self.add_controller(key_ctrl)

    def _on_gdk_key_pressed(self, controller, keyval, keycode, state):
        if self.capturing_key:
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
