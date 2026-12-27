"""Frontend Dynamic Island (GTK4 + WebKit 6.0) con estética obsidian glass, iconos SVG y control total."""

from __future__ import annotations

import json
import threading
import time
from typing import Any

import gi
gi.require_version("Gtk", "4.0")
gi.require_version("Gdk", "4.0")
gi.require_version("Adw", "1")
gi.require_version("WebKit", "6.0")
from gi.repository import Gdk, GLib, Gtk, WebKit

from engine import AssistantEngine, save_config
from providers import PROVIDER_META
from shortcuts import register_desktop_shortcuts
from tray import TrayController, get_gnome_extension_status, install_gnome_extension

EAGLE_SVG_TEMPLATE = r"""
<svg class="eagle-svg" viewBox="100 85 312 330" xmlns="http://www.w3.org/2000/svg">
  <g class="eagle-whole">
    <path class="eagle-crown" d="M 164 176 C 188 102, 324 102, 348 176"
          fill="none" stroke="#f26422" stroke-width="15" stroke-linecap="round"/>
    <g class="eagle-feathers-l">
      <path d="M 158 196 L 132 346 L 166 324 L 175 292"
            fill="none" stroke="#f26422" stroke-width="14" stroke-linecap="round" stroke-linejoin="round"/>
      <path d="M 171 312 L 180 378 L 216 338"
            fill="none" stroke="#f26422" stroke-width="14" stroke-linecap="round" stroke-linejoin="round"/>
      <path d="M 154 268 L 143 332"
            fill="none" stroke="#f4f2ee" stroke-width="12" stroke-linecap="round"/>
      <path d="M 192 314 Q 189 332 192 346"
            fill="none" stroke="#f59e0b" stroke-width="10" stroke-linecap="round"/>
    </g>
    <g class="eagle-feathers-r">
      <path d="M 354 196 L 380 346 L 346 324 L 337 292"
            fill="none" stroke="#f26422" stroke-width="14" stroke-linecap="round" stroke-linejoin="round"/>
      <path d="M 341 312 L 332 378 L 296 338"
            fill="none" stroke="#f26422" stroke-width="14" stroke-linecap="round" stroke-linejoin="round"/>
      <path d="M 358 268 L 369 332"
            fill="none" stroke="#f4f2ee" stroke-width="12" stroke-linecap="round"/>
      <path d="M 320 314 Q 323 332 320 346"
            fill="none" stroke="#f59e0b" stroke-width="10" stroke-linecap="round"/>
    </g>
    <path class="eagle-chest" d="M 208 320 C 208 354, 232 372, 256 388 C 280 372, 304 354, 304 320"
          fill="none" stroke="#f4f2ee" stroke-width="14" stroke-linecap="round" stroke-linejoin="round"/>
    <g class="eagle-eyes">
      <path d="M 181 196 C 171 216, 182 238, 204 242"
            fill="none" stroke="#f4f2ee" stroke-width="10" stroke-linecap="round"/>
      <path d="M 331 196 C 341 216, 330 238, 308 242"
            fill="none" stroke="#f4f2ee" stroke-width="10" stroke-linecap="round"/>
      <g class="eagle-pupils">
        <circle class="eagle-iris" cx="204" cy="214" r="18" fill="#0d0f14" stroke="#f26422" stroke-width="10"/>
        <circle class="eagle-glint" cx="197" cy="210" r="5" fill="#f4f2ee"/>
        <circle class="eagle-iris" cx="308" cy="214" r="18" fill="#0d0f14" stroke="#f26422" stroke-width="10"/>
        <circle class="eagle-glint" cx="315" cy="210" r="5" fill="#f4f2ee"/>
      </g>
    </g>
    <path class="eagle-brows" d="M 180 184 L 228 206 C 242 192, 270 192, 284 206 L 332 184"
          fill="none" stroke="#f4f2ee" stroke-width="13.5" stroke-linecap="round" stroke-linejoin="round"/>
    <g class="eagle-beak-group">
      <g class="eagle-jaw-lower">
        <path d="M 204 264 C 216 270, 228 278, 236 288"
              fill="none" stroke="#f59e0b" stroke-width="8.5" stroke-linecap="round"/>
        <path d="M 308 264 C 296 270, 284 278, 276 288"
              fill="none" stroke="#f59e0b" stroke-width="8.5" stroke-linecap="round"/>
        <path class="eagle-mouth-open" d="M 238 270 Q 256 292 274 270 Z" fill="#ff453a" opacity="0"/>
      </g>
      <g class="eagle-beak-upper">
        <path d="M 256 210 C 238 210, 232 228, 226 244 C 220 256, 200 256, 200 262 C 200 266, 224 268, 236 278 C 246 286, 251 302, 256 312 C 261 302, 266 286, 276 278 C 288 268, 312 266, 312 262 C 312 256, 292 256, 286 244 C 280 228, 274 210, 256 210 Z"
              fill="#f59e0b"/>
        <ellipse cx="241" cy="233" rx="3.8" ry="6.5" transform="rotate(18 241 233)" fill="#0d0f14"/>
        <ellipse cx="271" cy="233" rx="3.8" ry="6.5" transform="rotate(-18 271 233)" fill="#0d0f14"/>
        <line x1="256" y1="228" x2="256" y2="288" stroke="#f4f2ee" stroke-width="6.5" stroke-linecap="round"/>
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
    --bg-0: #090a0e;
    --bg-1: #0f1117;
    --surface: rgba(255, 255, 255, 0.032);
    --surface-2: rgba(255, 255, 255, 0.055);
    --surface-hover: rgba(255, 255, 255, 0.075);
    --line: rgba(255, 255, 255, 0.08);
    --line-strong: rgba(255, 255, 255, 0.14);
    --text-1: #f4f4f6;
    --text-2: #9499a6;
    --text-3: #5d6270;
    --accent: #f97316;
    --accent-soft: rgba(249, 115, 22, 0.14);
    --amber: #f59e0b;
    --red: #ff453a;
    --green: #34d399;
    --cyan: #38bdf8;
    --head-x: 0px; --head-y: 0px; --head-rot: 0deg;
    --eye-x: 0px; --eye-y: 0px;
  }

  * { box-sizing: border-box; margin: 0; padding: 0; user-select: none; -webkit-user-select: none; }

  html, body {
    width: 100%; height: 100%;
    background: transparent;
    font-family: 'Adwaita Sans', 'Inter', -apple-system, BlinkMacSystemFont, sans-serif;
    color: var(--text-1);
    -webkit-font-smoothing: antialiased;
    overflow: hidden;
  }

  .mono {
    font-family: 'Adwaita Mono', 'JetBrains Mono', ui-monospace, monospace;
    font-variant-numeric: tabular-nums;
  }

  .svg-ico {
    width: 14px; height: 14px;
    display: inline-block; vertical-align: middle; flex-shrink: 0;
  }
  .svg-ico.sm { width: 12px; height: 12px; }
  .svg-ico.lg { width: 16px; height: 16px; }

  .island-wrapper { width: 100%; height: 100%; padding: 8px; display: flex; }

  /* Obsidian Glass Shell */
  .island {
    position: relative; width: 100%; height: 100%;
    background:
      radial-gradient(120% 60% at 50% 0%, rgba(255, 255, 255, 0.05) 0%, transparent 60%),
      linear-gradient(180deg, #12141c 0%, #0a0b0f 100%);
    border-radius: 26px;
    border: 1px solid var(--line-strong);
    box-shadow:
      0 22px 54px rgba(0, 0, 0, 0.78),
      0 2px 10px rgba(0, 0, 0, 0.5),
      inset 0 1px 0 rgba(255, 255, 255, 0.12);
    display: flex; flex-direction: column; overflow: hidden;
    transition: border-color 0.28s ease, box-shadow 0.28s ease, border-radius 0.24s ease;
  }

  .aurora {
    position: absolute; top: -54px; left: 50%; transform: translateX(-50%);
    width: 260px; height: 96px; border-radius: 50%;
    background: radial-gradient(circle, rgba(249, 115, 22, 0.18) 0%, transparent 72%);
    filter: blur(22px); pointer-events: none; z-index: 0;
    transition: all 0.35s ease;
  }
  body[data-state="recording"] .island {
    border-color: rgba(255, 69, 58, 0.52);
    box-shadow: 0 22px 54px rgba(0,0,0,0.82), 0 0 32px rgba(255,69,58,0.22), inset 0 1px 0 rgba(255,140,130,0.25);
  }
  body[data-state="recording"] .aurora {
    background: radial-gradient(circle, rgba(255, 69, 58, 0.45) 0%, transparent 72%);
    width: 340px;
  }
  body[data-state="thinking"] .island, body[data-state="transcribing"] .island {
    border-color: rgba(245, 158, 11, 0.48);
    box-shadow: 0 22px 54px rgba(0,0,0,0.82), 0 0 28px rgba(245,158,11,0.18), inset 0 1px 0 rgba(255,210,120,0.2);
  }
  body[data-state="thinking"] .aurora, body[data-state="transcribing"] .aurora {
    background: radial-gradient(circle, rgba(245, 158, 11, 0.38) 0%, transparent 72%);
    width: 310px;
  }
  body[data-state="executing"] .island { border-color: rgba(56, 189, 248, 0.45); }
  body[data-state="executing"] .aurora { background: radial-gradient(circle, rgba(56, 189, 248, 0.34) 0%, transparent 72%); }
  body[data-state="success"] .island { border-color: rgba(52, 211, 153, 0.45); }
  body[data-state="success"] .aurora { background: radial-gradient(circle, rgba(52, 211, 153, 0.30) 0%, transparent 72%); }
  body[data-state="error"] .island { border-color: rgba(239, 68, 68, 0.55); }

  /* Eagle emblem */
  .eagle-avatar {
    width: 38px; height: 38px; border-radius: 12px;
    background: linear-gradient(150deg, #191c26 0%, #0d0f15 100%);
    border: 1px solid rgba(255, 255, 255, 0.11);
    box-shadow: inset 0 1px 0 rgba(255,255,255,0.12), 0 4px 12px rgba(0,0,0,0.45);
    display: flex; align-items: center; justify-content: center;
    cursor: pointer; flex-shrink: 0; position: relative;
    transition: transform 0.2s cubic-bezier(0.22,1,0.36,1), border-color 0.25s;
  }
  .eagle-avatar:hover { transform: scale(1.05); border-color: rgba(249,115,22,0.55); }
  .eagle-svg { width: 82%; height: 82%; overflow: visible; }
  .eagle-whole { transform-origin: 256px 250px; transform: translate(var(--head-x), var(--head-y)) rotate(var(--head-rot)); transition: transform 0.14s ease-out; animation: eagle-breathe 4s ease-in-out infinite; }
  @keyframes eagle-breathe { 0%,100% { transform: translate(var(--head-x), var(--head-y)) rotate(var(--head-rot)) scale(1); } 50% { transform: translate(var(--head-x), calc(var(--head-y) - 3px)) rotate(var(--head-rot)) scale(1.015); } }
  .eagle-pupils { transform: translate(var(--eye-x), var(--eye-y)); transition: transform 0.08s ease-out; }
  .eagle-eyes { transform-origin: 256px 214px; animation: eagle-blink 5.2s infinite; }
  @keyframes eagle-blink { 0%,94%,100% { transform: scaleY(1); } 97% { transform: scaleY(0.08); } }
  body[data-state="recording"] .eagle-avatar { border-color: rgba(255,69,58,0.7); box-shadow: 0 0 16px rgba(255,69,58,0.35); }
  body[data-state="recording"] .eagle-iris { stroke: #ff453a; }
  body[data-state="thinking"] .eagle-pupils, body[data-state="transcribing"] .eagle-pupils { animation: eyes-scan 1.25s ease-in-out infinite; }
  @keyframes eyes-scan { 0%,100% { transform: translateX(-8px); } 50% { transform: translateX(8px); } }

  /* COMPACT DYNAMIC ISLAND PILL */
  body.compact .island {
    border-radius: 999px; padding: 0 10px;
    flex-direction: row; align-items: center;
    background: linear-gradient(180deg, #101219 0%, #07080c 100%);
  }
  .compact-bar { display: none; width: 100%; align-items: center; gap: 10px; z-index: 2; }
  body.compact .compact-bar { display: flex; }
  body.compact .expanded-view { display: none; }
  .compact-center { flex: 1; min-width: 0; cursor: pointer; display: flex; flex-direction: column; gap: 1px; }
  .compact-title { font-size: 12.5px; font-weight: 600; letter-spacing: -0.015em; white-space: nowrap; overflow: hidden; text-overflow: ellipsis; display: flex; align-items: center; gap: 6px; }
  .compact-sub { font-size: 10.5px; color: var(--text-2); white-space: nowrap; overflow: hidden; text-overflow: ellipsis; }
  .compact-actions { display: flex; align-items: center; gap: 5px; flex-shrink: 0; }

  .circle-btn {
    width: 32px; height: 32px; border-radius: 50%;
    border: 1px solid var(--line); background: var(--surface-2);
    color: var(--text-1); display: flex; align-items: center; justify-content: center;
    cursor: pointer; transition: all 0.16s ease;
  }
  .circle-btn:hover { background: var(--surface-hover); border-color: var(--line-strong); }
  .circle-btn.mic {
    background: linear-gradient(180deg, #f97316 0%, #ea580c 100%);
    border-color: rgba(255,255,255,0.22); color: #fff;
    box-shadow: inset 0 1px 0 rgba(255,255,255,0.3), 0 4px 12px rgba(249,115,22,0.35);
  }
  body[data-state="recording"] .circle-btn.mic {
    background: linear-gradient(180deg, #ff453a 0%, #dc2626 100%);
    animation: rec-pulse 1.3s infinite;
  }
  @keyframes rec-pulse {
    0% { box-shadow: 0 0 0 0 rgba(255,69,58,0.55); }
    70% { box-shadow: 0 0 0 9px rgba(255,69,58,0); }
    100% { box-shadow: 0 0 0 0 rgba(255,69,58,0); }
  }

  /* EXPANDED LAYOUT */
  .expanded-view { display: flex; flex-direction: column; height: 100%; padding: 14px 16px 14px; z-index: 2; gap: 11px; position: relative; }

  .top-header { display: flex; align-items: center; justify-content: space-between; min-height: 40px; }
  .brand-row { display: flex; align-items: center; gap: 10px; min-width: 0; }
  .brand-meta { display: flex; flex-direction: column; gap: 1px; min-width: 0; }
  .brand-title { font-size: 13.5px; font-weight: 650; letter-spacing: -0.025em; display: flex; align-items: center; gap: 7px; }
  .grab-bar { width: 20px; height: 3px; border-radius: 99px; background: rgba(255,255,255,0.14); }
  .brand-sub { font-size: 10.5px; color: var(--text-3); white-space: nowrap; overflow: hidden; text-overflow: ellipsis; }

  .win-actions { display: flex; align-items: center; gap: 4px; }
  .ghost-icon {
    width: 28px; height: 28px; border-radius: 8px; border: 1px solid transparent;
    background: transparent; color: var(--text-2);
    display: flex; align-items: center; justify-content: center; cursor: pointer; transition: all 0.14s;
  }
  .ghost-icon:hover { background: var(--surface-2); color: var(--text-1); border-color: var(--line); }
  .ghost-icon.close:hover { background: rgba(255,69,58,0.15); color: #fda4af; border-color: rgba(255,69,58,0.3); }

  /* Frosted Segmented Navigation */
  .seg-nav {
    display: grid; grid-template-columns: repeat(4, 1fr); gap: 3px;
    padding: 3px; border-radius: 12px;
    background: rgba(255, 255, 255, 0.03);
    border: 1px solid var(--line);
  }
  .seg-btn {
    height: 29px; border-radius: 9px; border: 1px solid transparent;
    background: transparent; color: var(--text-2);
    font-size: 11px; font-weight: 500; letter-spacing: -0.01em;
    display: flex; align-items: center; justify-content: center; gap: 5px;
    cursor: pointer; transition: all 0.16s ease;
  }
  .seg-btn:hover { color: var(--text-1); }
  .seg-btn.active {
    background: rgba(255, 255, 255, 0.09);
    border-color: rgba(255, 255, 255, 0.11);
    color: var(--text-1);
    box-shadow: inset 0 1px 0 rgba(255,255,255,0.12), 0 2px 8px rgba(0,0,0,0.35);
  }

  /* Context Pills */
  .meta-bar { display: flex; align-items: center; justify-content: space-between; gap: 6px; }
  .meta-pill {
    display: inline-flex; align-items: center; gap: 6px;
    height: 24px; padding: 0 9px; border-radius: 999px;
    background: var(--surface); border: 1px solid var(--line);
    font-size: 10.5px; color: var(--text-2); cursor: pointer;
    transition: all 0.15s; white-space: nowrap; overflow: hidden; text-overflow: ellipsis; max-width: 56%;
  }
  .meta-pill:hover { border-color: var(--line-strong); color: var(--text-1); background: var(--surface-2); }
  .dot { width: 6px; height: 6px; border-radius: 50%; background: var(--text-3); flex-shrink: 0; }
  .dot.ok { background: var(--green); box-shadow: 0 0 8px rgba(52,211,153,0.6); }
  .dot.warn { background: var(--amber); }
  .dot.err { background: var(--red); }

  .tab-panel { display: none; flex-direction: column; flex: 1; gap: 10px; min-height: 0; }
  .tab-panel.active { display: flex; }

  /* Hero Voice Stage */
  .voice-stage {
    position: relative;
    background: linear-gradient(180deg, rgba(255,255,255,0.045) 0%, rgba(255,255,255,0.018) 100%);
    border: 1px solid var(--line);
    box-shadow: inset 0 1px 0 rgba(255,255,255,0.08);
    border-radius: 18px; padding: 13px 14px;
    display: flex; align-items: center; justify-content: space-between; gap: 12px;
    transition: all 0.22s ease;
  }
  body[data-state="recording"] .voice-stage {
    border-color: rgba(255,69,58,0.45);
    background: linear-gradient(180deg, rgba(255,69,58,0.12) 0%, rgba(255,69,58,0.03) 100%);
  }
  body[data-state="thinking"] .voice-stage, body[data-state="transcribing"] .voice-stage {
    border-color: rgba(245,158,11,0.4);
    background: linear-gradient(180deg, rgba(245,158,11,0.09) 0%, rgba(245,158,11,0.02) 100%);
  }

  .stage-copy { flex: 1; min-width: 0; display: flex; flex-direction: column; gap: 3px; }
  .stage-title { font-size: 13.5px; font-weight: 600; letter-spacing: -0.02em; display: flex; align-items: center; gap: 7px; }
  .stage-sub { font-size: 11px; color: var(--text-2); white-space: nowrap; overflow: hidden; text-overflow: ellipsis; }

  .live-viz { display: flex; align-items: center; gap: 6px; }
  .eq { display: none; align-items: center; gap: 2.5px; height: 20px; }
  body[data-state="recording"] .eq { display: flex; }
  .eq span {
    width: 2.5px; border-radius: 99px;
    background: linear-gradient(180deg, #ff7b72, #ff453a);
    animation: eq-wave 0.72s ease-in-out infinite;
  }
  .eq span:nth-child(1) { height: 7px; animation-delay: 0.00s; }
  .eq span:nth-child(2) { height: 15px; animation-delay: 0.12s; }
  .eq span:nth-child(3) { height: 11px; animation-delay: 0.24s; }
  .eq span:nth-child(4) { height: 19px; animation-delay: 0.08s; }
  .eq span:nth-child(5) { height: 13px; animation-delay: 0.20s; }
  .eq span:nth-child(6) { height: 17px; animation-delay: 0.30s; }
  .eq span:nth-child(7) { height: 8px; animation-delay: 0.15s; }
  @keyframes eq-wave { 0%,100% { transform: scaleY(0.32); opacity: 0.7; } 50% { transform: scaleY(1.1); opacity: 1; } }

  .spin-ring {
    display: none; width: 16px; height: 16px; border-radius: 50%;
    border: 2px solid rgba(245,158,11,0.2); border-top-color: var(--amber);
    animation: spin 0.75s linear infinite;
  }
  body[data-state="thinking"] .spin-ring, body[data-state="transcribing"] .spin-ring, body[data-state="executing"] .spin-ring { display: inline-block; }
  @keyframes spin { to { transform: rotate(360deg); } }

  .cta-mic {
    height: 36px; padding: 0 15px; border-radius: 999px;
    border: 1px solid rgba(255,255,255,0.2);
    background: linear-gradient(180deg, #f97316 0%, #ea580c 100%);
    color: #fff; font-size: 12px; font-weight: 600; letter-spacing: -0.01em;
    display: inline-flex; align-items: center; gap: 7px; cursor: pointer; flex-shrink: 0;
    box-shadow: inset 0 1px 0 rgba(255,255,255,0.32), 0 6px 18px rgba(249,115,22,0.32);
    transition: transform 0.14s ease, box-shadow 0.2s ease;
  }
  .cta-mic:hover { transform: translateY(-1px); box-shadow: inset 0 1px 0 rgba(255,255,255,0.38), 0 8px 22px rgba(249,115,22,0.44); }
  .cta-mic:active { transform: scale(0.97); }
  body[data-state="recording"] .cta-mic {
    background: linear-gradient(180deg, #ff453a 0%, #dc2626 100%);
    box-shadow: inset 0 1px 0 rgba(255,255,255,0.28), 0 6px 20px rgba(255,69,58,0.42);
    animation: rec-pulse 1.3s infinite;
  }

  /* Minimalist Pipeline Rail */
  .rail {
    display: flex; align-items: center; justify-content: space-between;
    padding: 0 4px; position: relative;
  }
  .rail::before {
    content: ""; position: absolute; left: 16px; right: 16px; top: 5px; height: 1px;
    background: var(--line); z-index: 0;
  }
  .rail-node {
    position: relative; z-index: 1;
    display: flex; flex-direction: column; align-items: center; gap: 4px;
    font-size: 9.5px; color: var(--text-3); transition: color 0.2s;
  }
  .rail-dot {
    width: 10px; height: 10px; border-radius: 50%;
    background: #141720; border: 1.5px solid rgba(255,255,255,0.14);
    transition: all 0.22s ease;
  }
  .rail-node.active { color: var(--amber); font-weight: 600; }
  .rail-node.active .rail-dot { background: var(--amber); border-color: #fde68a; box-shadow: 0 0 10px rgba(245,158,11,0.65); }
  .rail-node.done { color: var(--text-2); }
  .rail-node.done .rail-dot { background: var(--green); border-color: #a7f3d0; }
  .rail-node.err { color: #fda4af; }
  .rail-node.err .rail-dot { background: var(--red); border-color: #fecaca; }

  /* Command Card */
  .cmd-card {
    background: var(--surface); border: 1px solid var(--line);
    border-radius: 15px; padding: 10px 12px;
    display: flex; flex-direction: column; gap: 7px;
  }
  .cmd-head { display: flex; align-items: center; justify-content: space-between; gap: 8px; }
  .quote { font-size: 11.5px; font-weight: 500; color: var(--text-1); white-space: nowrap; overflow: hidden; text-overflow: ellipsis; }
  .tag {
    font-size: 9.5px; font-weight: 500; padding: 2px 8px; border-radius: 999px;
    background: rgba(255,255,255,0.06); border: 1px solid var(--line);
    color: var(--text-2); flex-shrink: 0;
  }
  .cmd-line {
    background: rgba(0, 0, 0, 0.42); border: 1px solid rgba(255,255,255,0.06);
    border-radius: 10px; padding: 6px 8px 6px 10px;
    display: flex; align-items: center; justify-content: space-between; gap: 6px;
  }
  .cmd-code {
    font-size: 11px; color: #f8c471; white-space: nowrap; overflow: hidden; text-overflow: ellipsis;
    user-select: text; -webkit-user-select: text;
  }
  .btn-row { display: flex; align-items: center; gap: 4px; flex-shrink: 0; }
  .sm-btn {
    height: 24px; padding: 0 8px; border-radius: 7px;
    border: 1px solid var(--line); background: var(--surface-2);
    color: var(--text-2); font-size: 10.5px; font-weight: 500;
    display: inline-flex; align-items: center; gap: 4px; cursor: pointer; transition: all 0.14s;
  }
  .sm-btn:hover { color: var(--text-1); border-color: var(--line-strong); background: var(--surface-hover); }
  .sm-btn.accent {
    background: linear-gradient(180deg, #f97316, #ea580c);
    border-color: rgba(255,255,255,0.2); color: #fff; font-weight: 600;
  }
  .sm-btn.danger:hover { border-color: rgba(255,69,58,0.45); background: rgba(255,69,58,0.16); color: #fecaca; }

  .confirm-bar {
    display: none; background: rgba(245,158,11,0.10);
    border: 1px solid rgba(245,158,11,0.38); border-radius: 11px;
    padding: 8px 10px; align-items: center; justify-content: space-between; gap: 8px;
  }
  .confirm-bar.show { display: flex; }
  .confirm-copy { font-size: 10.5px; color: var(--text-1); line-height: 1.3; }

  /* Quick Chips */
  .section-lbl { font-size: 9.5px; font-weight: 600; text-transform: uppercase; letter-spacing: 0.08em; color: var(--text-3); padding-left: 2px; }
  .chips { display: flex; flex-wrap: wrap; gap: 5px; }
  .chip {
    height: 27px; padding: 0 10px; border-radius: 999px;
    background: var(--surface); border: 1px solid var(--line);
    color: var(--text-2); font-size: 11px; font-weight: 500;
    display: inline-flex; align-items: center; gap: 5px; cursor: pointer; transition: all 0.14s;
  }
  .chip:hover { color: var(--text-1); border-color: var(--line-strong); background: var(--surface-2); transform: translateY(-1px); }

  /* Command Input Bar */
  .input-bar {
    margin-top: auto; display: flex; align-items: center; gap: 8px;
    height: 38px; padding: 0 5px 0 14px; border-radius: 999px;
    background: rgba(255,255,255,0.04); border: 1px solid var(--line);
    transition: border-color 0.18s, background 0.18s;
  }
  .input-bar:focus-within { border-color: rgba(249,115,22,0.55); background: rgba(255,255,255,0.06); }
  .input-bar input {
    flex: 1; background: transparent; border: none; outline: none;
    color: var(--text-1); font-size: 11.5px; user-select: text; -webkit-user-select: text;
  }
  .input-bar input::placeholder { color: var(--text-3); }
  .send-btn {
    width: 28px; height: 28px; border-radius: 50%; border: none;
    background: rgba(255,255,255,0.09); color: var(--text-1);
    display: flex; align-items: center; justify-content: center; cursor: pointer; transition: all 0.14s;
  }
  .send-btn:hover { background: var(--accent); color: #fff; }

  /* Scroll areas */
  .scroll-list { flex: 1; overflow-y: auto; display: flex; flex-direction: column; gap: 7px; padding-right: 3px; min-height: 0; }
  .scroll-list::-webkit-scrollbar { width: 4px; }
  .scroll-list::-webkit-scrollbar-thumb { background: rgba(255,255,255,0.14); border-radius: 99px; }

  /* Activity Cards */
  .act-card {
    background: var(--surface); border: 1px solid var(--line);
    border-radius: 14px; padding: 9px 11px; cursor: pointer; transition: border-color 0.14s, background 0.14s;
  }
  .act-card:hover { border-color: var(--line-strong); background: var(--surface-2); }
  .act-top { display: flex; align-items: center; justify-content: space-between; gap: 8px; }
  .act-title { font-size: 11.5px; font-weight: 550; display: flex; align-items: center; gap: 6px; min-width: 0; }
  .act-title span.txt { white-space: nowrap; overflow: hidden; text-overflow: ellipsis; }
  .act-meta { font-size: 10px; color: var(--text-3); display: flex; gap: 8px; margin-top: 3px; flex-wrap: wrap; }
  .act-cmd { font-size: 10.5px; color: #f8c471; white-space: nowrap; overflow: hidden; text-overflow: ellipsis; margin-top: 4px; }
  .act-detail { display: none; margin-top: 8px; padding-top: 8px; border-top: 1px solid var(--line); flex-direction: column; gap: 6px; }
  .act-card.open .act-detail { display: flex; }
  .step-item { display: flex; align-items: flex-start; gap: 7px; font-size: 10.5px; color: var(--text-2); line-height: 1.35; }
  .step-item b { color: var(--text-1); font-weight: 600; }
  .trace-pre {
    background: rgba(0,0,0,0.45); border: 1px solid rgba(255,255,255,0.06);
    border-radius: 8px; padding: 7px 9px; font-size: 10px; color: #cbd5e1;
    white-space: pre-wrap; word-break: break-word; max-height: 92px; overflow-y: auto;
    user-select: text; -webkit-user-select: text;
  }

  /* Usage / Quota */
  .metrics-grid { display: grid; grid-template-columns: repeat(3, 1fr); gap: 7px; }
  .metric {
    background: var(--surface); border: 1px solid var(--line);
    border-radius: 14px; padding: 10px 11px; display: flex; flex-direction: column; gap: 3px;
  }
  .metric-k { font-size: 9.5px; font-weight: 600; text-transform: uppercase; letter-spacing: 0.06em; color: var(--text-3); }
  .metric-v { font-size: 18px; font-weight: 650; letter-spacing: -0.03em; color: var(--text-1); }
  .metric-s { font-size: 10px; color: var(--text-2); }

  .quota-box {
    background: var(--surface); border: 1px solid var(--line);
    border-radius: 15px; padding: 11px 12px; display: flex; flex-direction: column; gap: 9px;
  }
  .q-track { width: 100%; height: 5px; border-radius: 99px; background: rgba(255,255,255,0.08); overflow: hidden; margin-top: 4px; }
  .q-fill { height: 100%; border-radius: 99px; background: linear-gradient(90deg, #34d399, #10b981); transition: width 0.35s ease; }
  .q-fill.mid { background: linear-gradient(90deg, #f59e0b, #f97316); }
  .q-fill.low { background: linear-gradient(90deg, #ff453a, #ef4444); }

  /* Provider Cards */
  .prov-grid { display: grid; grid-template-columns: repeat(2, 1fr); gap: 7px; }
  .prov-card {
    background: var(--surface); border: 1px solid var(--line);
    border-radius: 14px; padding: 10px 11px; cursor: pointer;
    display: flex; flex-direction: column; gap: 5px; transition: all 0.16s ease;
  }
  .prov-card:hover { border-color: var(--line-strong); background: var(--surface-2); }
  .prov-card.selected {
    border-color: rgba(249,115,22,0.62);
    background: linear-gradient(180deg, rgba(249,115,22,0.13) 0%, rgba(249,115,22,0.04) 100%);
    box-shadow: inset 0 1px 0 rgba(255,255,255,0.1);
  }
  .prov-top { display: flex; align-items: center; justify-content: space-between; font-size: 12px; font-weight: 600; letter-spacing: -0.015em; }
  .prov-name { display: flex; align-items: center; gap: 7px; }
  .prov-sub { font-size: 10px; color: var(--text-2); }

  /* Settings Controls — Custom Switches & Segmented Controls */
  .card-field {
    background: var(--surface); border: 1px solid var(--line);
    border-radius: 13px; padding: 9px 11px; display: flex; flex-direction: column; gap: 6px;
  }
  .f-lbl { font-size: 10.5px; color: var(--text-2); font-weight: 500; }
  .f-inp {
    height: 30px; background: rgba(0,0,0,0.42); border: 1px solid var(--line);
    border-radius: 8px; padding: 0 9px; color: var(--text-1); font-size: 11.5px; outline: none;
    user-select: text; -webkit-user-select: text;
  }
  .f-inp:focus { border-color: rgba(249,115,22,0.6); }

  /* Custom Obsidian Dropdown */
  .dd-wrap { position: relative; width: 100%; }
  .dd-btn {
    width: 100%; height: 34px; padding: 0 10px; border-radius: 9px;
    background: rgba(0,0,0,0.44); border: 1px solid var(--line-strong);
    color: var(--text-1); font-size: 11.5px; font-weight: 500;
    display: flex; align-items: center; justify-content: space-between; gap: 8px;
    cursor: pointer; transition: border-color 0.15s, background 0.15s;
  }
  .dd-btn:hover, .dd-wrap.open .dd-btn { border-color: rgba(249,115,22,0.62); background: rgba(255,255,255,0.05); }
  .dd-btn-lbl { white-space: nowrap; overflow: hidden; text-overflow: ellipsis; text-align: left; }
  .dd-menu {
    display: none; position: absolute; left: 0; right: 0; top: calc(100% + 4px); z-index: 60;
    max-height: 196px; overflow-y: auto; padding: 4px;
    background: #141722; border: 1px solid var(--line-strong); border-radius: 12px;
    box-shadow: 0 16px 38px rgba(0,0,0,0.85), inset 0 1px 0 rgba(255,255,255,0.09);
  }
  .dd-wrap.open .dd-menu { display: flex; flex-direction: column; gap: 2px; }
  .dd-menu::-webkit-scrollbar { width: 4px; }
  .dd-menu::-webkit-scrollbar-thumb { background: rgba(255,255,255,0.16); border-radius: 99px; }
  .dd-item {
    width: 100%; padding: 7px 9px; border-radius: 8px; border: none;
    background: transparent; color: var(--text-2); text-align: left;
    display: flex; align-items: center; justify-content: space-between; gap: 8px;
    cursor: pointer; transition: background 0.12s, color 0.12s;
  }
  .dd-item:hover { background: rgba(255,255,255,0.07); color: var(--text-1); }
  .dd-item.active { background: rgba(249,115,22,0.16); color: var(--text-1); }
  .dd-item-main { display: flex; flex-direction: column; gap: 1px; min-width: 0; }
  .dd-item-title { font-size: 11.5px; font-weight: 550; white-space: nowrap; overflow: hidden; text-overflow: ellipsis; }
  .dd-item-id { font-size: 9.5px; color: var(--text-3); white-space: nowrap; overflow: hidden; text-overflow: ellipsis; }

  .seg-mini {
    display: flex; gap: 3px; padding: 2px; border-radius: 9px;
    background: rgba(0,0,0,0.38); border: 1px solid var(--line);
  }
  .seg-opt {
    flex: 1; height: 24px; border-radius: 7px; border: none;
    background: transparent; color: var(--text-2); font-size: 10.5px; font-weight: 500;
    cursor: pointer; transition: all 0.14s;
  }
  .seg-opt.active { background: rgba(255,255,255,0.11); color: var(--text-1); }

  .switch-row {
    background: var(--surface); border: 1px solid var(--line);
    border-radius: 12px; padding: 8px 11px;
    display: flex; align-items: center; justify-content: space-between; gap: 10px;
    font-size: 11.5px; color: var(--text-1);
  }
  .switch {
    position: relative; width: 34px; height: 19px; flex-shrink: 0; display: inline-block; cursor: pointer;
  }
  .switch input { opacity: 0; width: 0; height: 0; }
  .switch-track {
    position: absolute; inset: 0; border-radius: 999px;
    background: rgba(255,255,255,0.12); border: 1px solid rgba(255,255,255,0.1);
    transition: background 0.18s ease, border-color 0.18s ease;
  }
  .switch-track::after {
    content: ""; position: absolute; left: 2px; top: 2px; width: 13px; height: 13px;
    border-radius: 50%; background: #e5e7eb;
    box-shadow: 0 1px 3px rgba(0,0,0,0.45);
    transition: transform 0.18s cubic-bezier(0.22,1,0.36,1);
  }
  .switch input:checked + .switch-track { background: var(--accent); border-color: rgba(255,255,255,0.2); }
  .switch input:checked + .switch-track::after { transform: translateX(15px); background: #fff; }

  .primary-btn {
    height: 36px; border-radius: 999px;
    border: 1px solid rgba(255,255,255,0.2);
    background: linear-gradient(180deg, #f97316 0%, #ea580c 100%);
    color: #fff; font-weight: 600; font-size: 12px; letter-spacing: -0.01em;
    cursor: pointer; box-shadow: inset 0 1px 0 rgba(255,255,255,0.3), 0 6px 16px rgba(249,115,22,0.28);
    transition: all 0.14s;
  }
  .primary-btn:hover { filter: brightness(1.06); }
  .note { font-size: 10.5px; color: var(--text-2); line-height: 1.4; }
  .toast { font-size: 10.5px; color: var(--amber); min-height: 14px; }
  .empty { font-size: 11.5px; color: var(--text-3); text-align: center; margin-top: 38px; line-height: 1.5; }
  details.adv { background: var(--surface); border: 1px solid var(--line); border-radius: 12px; padding: 8px 11px; }
  details.adv summary { font-size: 10.5px; color: var(--text-2); cursor: pointer; }
  details.adv .adv-body { display: flex; flex-direction: column; gap: 6px; margin-top: 8px; }

  /* Onboarding Sheet */
  .onb {
    position: absolute; inset: 0; z-index: 25;
    background:
      radial-gradient(110% 55% at 50% 0%, rgba(249,115,22,0.12) 0%, transparent 65%),
      linear-gradient(180deg, #12141c 0%, #090a0e 100%);
    padding: 18px 17px 15px; display: none; flex-direction: column; gap: 12px;
  }
  .onb.show { display: flex; }
  .onb-head { display: flex; align-items: center; gap: 12px; }
  .onb-title { font-size: 15.5px; font-weight: 650; letter-spacing: -0.025em; }
  .onb-sub { font-size: 11px; color: var(--text-2); margin-top: 2px; line-height: 1.35; }
</style>
</head>
<body data-state="ready">
<div class="island-wrapper">
  <div class="island">
    <div class="aurora"></div>

    <!-- PÍLDORA COMPACTA (Dynamic Island) -->
    <div class="compact-bar">
      <div class="eagle-avatar" onclick="toggleCompact(false)" title="Expandir">__EAGLE_SVG__</div>
      <div class="compact-center" onclick="toggleCompact(false)">
        <div class="compact-title">
          <span class="spin-ring"></span>
          <span id="compactTitle">No Hands · Listo</span>
        </div>
        <div class="compact-sub" id="compactSub">Pulsa Record o Espacio para hablar</div>
      </div>
      <div class="eq" aria-hidden="true"><span></span><span></span><span></span><span></span><span></span></div>
      <div class="compact-actions">
        <button class="circle-btn mic" id="compactMicBtn" onclick="sendAction('toggle_mic')" title="Hablar / Detener"></button>
        <button class="circle-btn" id="compactExpBtn" onclick="toggleCompact(false)" title="Expandir"></button>
      </div>
    </div>

    <!-- VISTA EXPANDIDA -->
    <div class="expanded-view">
      <!-- ONBOARDING 1 PASO -->
      <div class="onb" id="onboardingOverlay">
        <div class="onb-head">
          <div class="eagle-avatar">__EAGLE_SVG__</div>
          <div>
            <div class="onb-title">Conecta tu IA una sola vez</div>
            <div class="onb-sub">Elige tu cuenta o un modelo local. Tu sesión y ajustes quedan guardados.</div>
          </div>
        </div>

        <div class="section-lbl">Proveedor</div>
        <div class="prov-grid" id="onbProviderGrid"></div>

        <div class="card-field">
          <div class="note" id="onbVoiceNote">Selecciona un proveedor.</div>
          <div class="btn-row" id="onbAuthControls" style="flex-wrap:wrap;"></div>
          <div id="onbModelRow" style="display:flex; flex-direction:column; gap:5px; margin-top:2px;">
            <span class="f-lbl">Modelo disponible</span>
            <div class="dd-wrap" id="ddOnbModel">
              <button type="button" class="dd-btn" onclick="toggleDropdown('ddOnbModel', event)">
                <span class="dd-btn-lbl" id="ddOnbModelLbl">Por defecto de tu cuenta</span>
                <span class="dd-chev"></span>
              </button>
              <div class="dd-menu" id="ddOnbModelMenu"></div>
            </div>
          </div>
          <div class="toast" id="onbToast"></div>
        </div>

        <div style="margin-top:auto; display:flex; flex-direction:column; gap:8px;">
          <div class="note" id="onbEnvHint" style="color:var(--text-3);"></div>
          <div style="display:flex; gap:8px;">
            <button class="primary-btn" style="flex:1;" onclick="finishOnboarding()">Continuar</button>
            <button class="sm-btn" style="height:36px; border-radius:999px; padding:0 13px;" id="onbRefreshBtn" onclick="refreshProviders()">Comprobar</button>
          </div>
        </div>
      </div>

      <!-- HEADER -->
      <div class="top-header">
        <div class="brand-row">
          <div class="eagle-avatar" onclick="sendAction('toggle_mic')" title="Hablar / Detener">__EAGLE_SVG__</div>
          <div class="brand-meta">
            <div class="brand-title">No Hands <span class="grab-bar" title="Arrastra para mover"></span></div>
            <div class="brand-sub" id="headerStatus">Linux · En línea</div>
          </div>
        </div>
        <div class="win-actions">
          <button class="ghost-icon" id="btnCompact" onclick="toggleCompact(true)" title="Modo Píldora"></button>
          <button class="ghost-icon close" id="btnClose" onclick="sendAction('close_app')" title="Ocultar al panel superior"></button>
        </div>
      </div>

      <!-- SEGMENTED NAV -->
      <div class="seg-nav">
        <button class="seg-btn active" id="btnTabMain" onclick="switchTab('main')"></button>
        <button class="seg-btn" id="btnTabActivity" onclick="switchTab('activity')"></button>
        <button class="seg-btn" id="btnTabUsage" onclick="switchTab('usage')"></button>
        <button class="seg-btn" id="btnTabSettings" onclick="switchTab('settings')"></button>
      </div>

      <!-- ACCOUNT + QUOTA PILLS -->
      <div class="meta-bar">
        <button class="meta-pill" onclick="switchTab('settings')" title="Cambiar cuenta o modelo">
          <span class="dot warn" id="activeProviderDot"></span>
          <span id="activeProviderText">Comprobando…</span>
        </button>
        <button class="meta-pill mono" onclick="switchTab('usage')" title="Ver consumo y cuota">
          <span id="activeQuotaText">Hoy: sin consultas</span>
        </button>
      </div>

      <!-- TAB 1: ASISTENTE -->
      <div class="tab-panel active" id="tab-main">
        <div class="voice-stage">
          <div class="stage-copy">
            <div class="stage-title">
              <span class="spin-ring"></span>
              <span id="stageTitle">Listo para escucharte</span>
            </div>
            <div class="stage-sub" id="stageSubtitle">Pulsa Hablar, Espacio o la tecla Record</div>
          </div>
          <div class="live-viz">
            <div class="eq" aria-hidden="true"><span></span><span></span><span></span><span></span><span></span><span></span><span></span></div>
            <button class="cta-mic" id="mainMicBtn" onclick="sendAction('toggle_mic')"></button>
          </div>
        </div>

        <div class="rail">
          <div class="rail-node" id="pipe-record"><span class="rail-dot"></span><span>Voz</span></div>
          <div class="rail-node" id="pipe-transcribe"><span class="rail-dot"></span><span>Texto</span></div>
          <div class="rail-node" id="pipe-llm"><span class="rail-dot"></span><span>IA</span></div>
          <div class="rail-node" id="pipe-safety"><span class="rail-dot"></span><span>Seguro</span></div>
          <div class="rail-node" id="pipe-exec"><span class="rail-dot"></span><span>Acción</span></div>
        </div>

        <div class="cmd-card">
          <div class="cmd-head">
            <div class="quote" id="spokenQuote">Esperando tu orden…</div>
            <span class="tag" id="resultBadge">En espera</span>
          </div>
          <div class="cmd-line">
            <span class="cmd-code mono" id="cmdCode"># Comando Bash</span>
            <div class="btn-row">
              <button class="sm-btn" id="btnCopyCmd" onclick="sendAction('copy_cmd')" title="Copiar"></button>
              <button class="sm-btn" id="btnRerunCmd" onclick="sendAction('rerun_cmd')" title="Re-ejecutar"></button>
            </div>
          </div>
          <div class="confirm-bar" id="confirmBar">
            <div class="confirm-copy" id="confirmText">¿Ejecutar este comando?</div>
            <div class="btn-row">
              <button class="sm-btn accent" onclick="sendAction('confirm_pending')">Ejecutar</button>
              <button class="sm-btn danger" onclick="sendAction('cancel_pending')">Cancelar</button>
            </div>
          </div>
        </div>

        <div style="display:flex; flex-direction:column; gap:6px;">
          <div class="section-lbl">Acciones rápidas</div>
          <div class="chips" id="quickChips"></div>
        </div>

        <div class="input-bar">
          <input type="text" id="manualInput" placeholder="Escribe una orden o presiona Espacio…" onkeydown="onInputKey(event)" />
          <button class="send-btn" id="btnSendText" onclick="submitManualText()" title="Enviar"></button>
        </div>
      </div>

      <!-- TAB 2: ACTIVIDAD -->
      <div class="tab-panel" id="tab-activity">
        <div style="display:flex; justify-content:space-between; align-items:center;">
          <span class="section-lbl">Trazas en vivo (clic para desplegar)</span>
          <button class="sm-btn" onclick="sendAction('clear_activity')">Limpiar</button>
        </div>
        <div class="scroll-list" id="activityContainer">
          <div class="empty">Sin interacciones registradas.<br/>Pide algo por voz o texto para inspeccionar cada paso.</div>
        </div>
      </div>

      <!-- TAB 3: CONSUMO -->
      <div class="tab-panel" id="tab-usage">
        <div class="scroll-list">
          <div class="quota-box">
            <div style="display:flex; justify-content:space-between; align-items:center; gap:8px;">
              <div>
                <div style="font-size:12.5px; font-weight:600; letter-spacing:-0.015em;" id="quotaProvTitle">Cuota</div>
                <div class="note" id="quotaStatusText">Consultando…</div>
              </div>
              <button class="sm-btn" id="btnRefreshQuota" onclick="sendAction('refresh_quota')">Refrescar</button>
            </div>
            <div id="quotaItemsContainer" style="display:flex; flex-direction:column; gap:8px;"></div>
            <pre class="trace-pre mono" id="quotaRawPre" style="display:none;"></pre>
          </div>

          <div class="section-lbl">Resumen local</div>
          <div class="metrics-grid" id="usageMetricsGrid"></div>

          <div class="section-lbl">Desglose por proveedor</div>
          <div id="usageByProvider" style="display:flex; flex-direction:column; gap:6px;"></div>
        </div>
      </div>

      <!-- TAB 4: AJUSTES -->
      <div class="tab-panel" id="tab-settings">
        <div class="scroll-list">
          <div class="section-lbl">Cuenta y proveedor</div>
          <div class="prov-grid" id="settingsProviderGrid"></div>
          <div class="card-field">
            <div style="display:flex; justify-content:space-between; align-items:center; gap:8px;">
              <span class="f-lbl" id="settingsAuthSummary" style="color:var(--text-1);">—</span>
              <div class="btn-row">
                <button class="sm-btn accent" id="btnSettingsLogin" onclick="loginSelectedProvider()">Iniciar sesión</button>
                <button class="sm-btn danger" id="btnSettingsLogout" onclick="logoutSelectedProvider()" style="display:none;">Salir</button>
                <button class="sm-btn" id="btnSettingsRefresh" onclick="refreshProviders()"></button>
              </div>
            </div>
            <div class="note" id="settingsVoiceNote"></div>
            <div class="btn-row" id="settingsExtraVoice" style="display:none;">
              <button class="sm-btn" onclick="sendAction('open_native_voice')" id="btnNativeVoice">Abrir voz nativa</button>
            </div>
            <div class="toast" id="settingsToast"></div>
          </div>

          <div class="card-field">
            <div style="display:flex; justify-content:space-between; align-items:center;">
              <span class="f-lbl">Modelo del harness</span>
              <span class="note mono" id="cfgModelCount" style="font-size:9.5px; color:var(--text-3);"></span>
            </div>
            <div class="dd-wrap" id="ddSettingsModel">
              <button type="button" class="dd-btn" onclick="toggleDropdown('ddSettingsModel', event)">
                <span class="dd-btn-lbl" id="ddSettingsModelLbl">Por defecto de tu cuenta</span>
                <span class="dd-chev"></span>
              </button>
              <div class="dd-menu" id="ddSettingsModelMenu"></div>
            </div>
          </div>

          <div id="whisperSection" style="display:none; flex-direction:column; gap:7px;">
            <div class="section-lbl">Voz local (solo para Modelo Local)</div>
            <div class="card-field" style="gap:8px;">
              <div style="display:flex; flex-direction:column; gap:4px;">
                <span class="f-lbl">Modelo Whisper</span>
                <div class="seg-mini" id="segWhisper">
                  <button class="seg-opt" data-val="tiny" onclick="pickSeg('whisper','tiny')">Tiny</button>
                  <button class="seg-opt" data-val="base" onclick="pickSeg('whisper','base')">Base</button>
                  <button class="seg-opt" data-val="small" onclick="pickSeg('whisper','small')">Small</button>
                </div>
              </div>
              <div style="display:flex; flex-direction:column; gap:4px;">
                <span class="f-lbl">Idioma</span>
                <div class="seg-mini" id="segLang">
                  <button class="seg-opt" data-val="es" onclick="pickSeg('lang','es')">Español</button>
                  <button class="seg-opt" data-val="en" onclick="pickSeg('lang','en')">English</button>
                  <button class="seg-opt" data-val="auto" onclick="pickSeg('lang','auto')">Auto</button>
                </div>
              </div>
            </div>
          </div>

          <div class="section-lbl">Panel superior y avisos</div>
          <label class="switch-row">
            <span>Solo barra superior al grabar (sin abrir ventana)</span>
            <span class="switch"><input type="checkbox" id="cfgSilentRec" checked /><span class="switch-track"></span></span>
          </label>
          <label class="switch-row">
            <span>Icono en panel superior (Tray Linux)</span>
            <span class="switch"><input type="checkbox" id="cfgTray" checked /><span class="switch-track"></span></span>
          </label>
          <label class="switch-row">
            <span>Aviso en vivo (grabando / pensando)</span>
            <span class="switch"><input type="checkbox" id="cfgLiveNotif" checked /><span class="switch-track"></span></span>
          </label>
          <label class="switch-row">
            <span>Notificación al completar orden</span>
            <span class="switch"><input type="checkbox" id="cfgNotif" checked /><span class="switch-track"></span></span>
          </label>
          <label class="switch-row">
            <span>Respuesta hablada (espeak-ng)</span>
            <span class="switch"><input type="checkbox" id="cfgTts" /><span class="switch-track"></span></span>
          </label>

          <div class="card-field" id="gnomeExtRow" style="display:none;">
            <div style="display:flex; justify-content:space-between; align-items:center; gap:8px;">
              <div>
                <div style="font-size:11.5px; font-weight:600;">Píldora junto al reloj (GNOME)</div>
                <div class="note" id="gnomeExtStatus">—</div>
              </div>
              <button class="sm-btn accent" id="btnInstallGnomeExt" onclick="sendAction('install_gnome_ext')">Instalar</button>
            </div>
          </div>

          <div class="card-field">
            <span class="f-lbl">Atajo global</span>
            <div class="btn-row" style="width:100%;">
              <input class="f-inp mono" id="cfgShortcut" type="text" value="<Super>v" style="flex:1;" />
              <button class="sm-btn" style="height:30px;" id="btnCaptureKey" onclick="startKeyCapture()">Capturar</button>
            </div>
            <div class="note" id="shortcutHint"></div>
          </div>

          <details class="adv">
            <summary>Opciones avanzadas (URLs locales)</summary>
            <div class="adv-body">
              <input class="f-inp mono" id="cfgUrl" type="text" placeholder="http://localhost:11434/api/generate" />
              <input class="f-inp mono" id="cfgLmUrl" type="text" placeholder="http://localhost:1234/v1/chat/completions" />
              <button class="sm-btn" onclick="openOnboarding()">Mostrar pantalla inicial</button>
            </div>
          </details>
        </div>

        <div style="display:flex; gap:8px; margin-top:auto;">
          <button class="primary-btn" style="flex:1;" onclick="saveSettingsUI()">Guardar cambios</button>
          <button class="sm-btn danger" style="height:36px; border-radius:999px; padding:0 14px;" onclick="sendAction('quit_app')">Salir</button>
        </div>
      </div>
    </div>
  </div>
</div>

<script>
  const ICONS = {
    mic: '<svg class="svg-ico" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><rect x="9" y="2" width="6" height="12" rx="3"/><path d="M5 10a7 7 0 0 0 14 0"/><line x1="12" y1="19" x2="12" y2="22"/></svg>',
    stop: '<svg class="svg-ico" viewBox="0 0 24 24" fill="currentColor"><rect x="6" y="6" width="12" height="12" rx="2.5"/></svg>',
    spark: '<svg class="svg-ico sm" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M12 3l2.2 6.2L20 12l-5.8 2.8L12 21l-2.2-6.2L4 12l5.8-2.8z"/></svg>',
    activity: '<svg class="svg-ico sm" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><polyline points="22 12 18 12 15 21 9 3 6 12 2 12"/></svg>',
    gauge: '<svg class="svg-ico sm" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M12 14l4-4"/><path d="M3.34 19a10 10 0 1 1 17.32 0"/></svg>',
    sliders: '<svg class="svg-ico sm" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><line x1="4" y1="21" x2="4" y2="14"/><line x1="4" y1="10" x2="4" y2="3"/><line x1="12" y1="21" x2="12" y2="12"/><line x1="12" y1="8" x2="12" y2="3"/><line x1="20" y1="21" x2="20" y2="16"/><line x1="20" y1="12" x2="20" y2="3"/><line x1="1" y1="14" x2="7" y2="14"/><line x1="9" y1="8" x2="15" y2="8"/><line x1="17" y1="16" x2="23" y2="16"/></svg>',
    minus: '<svg class="svg-ico" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round"><line x1="5" y1="12" x2="19" y2="12"/></svg>',
    close: '<svg class="svg-ico" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round"><line x1="18" y1="6" x2="6" y2="18"/><line x1="6" y1="6" x2="18" y2="18"/></svg>',
    expand: '<svg class="svg-ico" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><polyline points="6 9 12 15 18 9"/></svg>',
    copy: '<svg class="svg-ico sm" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><rect x="9" y="9" width="13" height="13" rx="2"/><path d="M5 15H4a2 2 0 0 1-2-2V4a2 2 0 0 1 2-2h9a2 2 0 0 1 2 2v1"/></svg>',
    play: '<svg class="svg-ico sm" viewBox="0 0 24 24" fill="currentColor"><polygon points="6 4 20 12 6 20 6 4"/></svg>',
    send: '<svg class="svg-ico sm" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.2" stroke-linecap="round" stroke-linejoin="round"><line x1="5" y1="12" x2="19" y2="12"/><polyline points="12 5 19 12 12 19"/></svg>',
    refresh: '<svg class="svg-ico sm" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M21 12a9 9 0 1 1-2.64-6.36"/><polyline points="21 3 21 9 15 9"/></svg>',
    vol_up: '<svg class="svg-ico sm" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><polygon points="11 5 6 9 2 9 2 15 6 15 11 19 11 5"/><path d="M15.5 8.5a5 5 0 0 1 0 7"/><path d="M19 5a9 9 0 0 1 0 14"/></svg>',
    vol_down: '<svg class="svg-ico sm" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><polygon points="11 5 6 9 2 9 2 15 6 15 11 19 11 5"/><path d="M15.5 8.5a5 5 0 0 1 0 7"/></svg>',
    mute: '<svg class="svg-ico sm" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><polygon points="11 5 6 9 2 9 2 15 6 15 11 19 11 5"/><line x1="23" y1="9" x2="17" y2="15"/><line x1="17" y1="9" x2="23" y2="15"/></svg>',
    media: '<svg class="svg-ico sm" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><polygon points="5 4 15 12 5 20 5 4"/><line x1="19" y1="5" x2="19" y2="19"/></svg>',
    next: '<svg class="svg-ico sm" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><polygon points="5 4 15 12 5 20 5 4"/><line x1="19" y1="5" x2="19" y2="19"/></svg>',
    terminal: '<svg class="svg-ico sm" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><polyline points="4 17 10 11 4 5"/><line x1="12" y1="19" x2="20" y2="19"/></svg>',
    files: '<svg class="svg-ico sm" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M22 19a2 2 0 0 1-2 2H4a2 2 0 0 1-2-2V5a2 2 0 0 1 2-2h5l2 3h9a2 2 0 0 1 2 2z"/></svg>',
    lock: '<svg class="svg-ico sm" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><rect x="3" y="11" width="18" height="11" rx="2"/><path d="M7 11V7a5 5 0 0 1 10 0v4"/></svg>',
    antigravity: '<svg class="svg-ico" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.9" stroke-linecap="round" stroke-linejoin="round"><path d="M12 3L4 20l8-4 8 4L12 3z"/></svg>',
    claude: '<svg class="svg-ico" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.9" stroke-linecap="round"><line x1="12" y1="3" x2="12" y2="21"/><line x1="4.2" y1="7.5" x2="19.8" y2="16.5"/><line x1="19.8" y1="7.5" x2="4.2" y2="16.5"/></svg>',
    codex: '<svg class="svg-ico" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.9" stroke-linejoin="round"><polygon points="12 2 21 7 21 17 12 22 3 17 3 7 12 2"/><circle cx="12" cy="12" r="3"/></svg>',
    local: '<svg class="svg-ico" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.9" stroke-linecap="round" stroke-linejoin="round"><rect x="2" y="4" width="20" height="14" rx="2"/><line x1="8" y1="21" x2="16" y2="21"/><line x1="12" y1="18" x2="12" y2="21"/></svg>',
  };

  function esc(v) {
    return String(v ?? '')
      .replace(/&/g, '&amp;').replace(/</g, '&lt;').replace(/>/g, '&gt;')
      .replace(/"/g, '&quot;').replace(/'/g, '&#39;');
  }

  // Inicializar iconos SVG estáticos
  document.getElementById('btnCompact').innerHTML = ICONS.minus;
  document.getElementById('btnClose').innerHTML = ICONS.close;
  document.getElementById('compactMicBtn').innerHTML = ICONS.mic;
  document.getElementById('compactExpBtn').innerHTML = ICONS.expand;
  document.getElementById('btnTabMain').innerHTML = ICONS.spark + '<span>Voz</span>';
  document.getElementById('btnTabActivity').innerHTML = ICONS.activity + '<span>Actividad</span>';
  document.getElementById('btnTabUsage').innerHTML = ICONS.gauge + '<span>Consumo</span>';
  document.getElementById('btnTabSettings').innerHTML = ICONS.sliders + '<span>Ajustes</span>';
  document.getElementById('mainMicBtn').innerHTML = ICONS.mic + '<span>Hablar</span>';
  document.getElementById('btnCopyCmd').innerHTML = ICONS.copy;
  document.getElementById('btnRerunCmd').innerHTML = ICONS.play;
  document.getElementById('btnSendText').innerHTML = ICONS.send;
  document.getElementById('btnSettingsRefresh').innerHTML = ICONS.refresh;
  document.querySelectorAll('.dd-chev').forEach(el => { el.innerHTML = ICONS.expand; });

  function toggleDropdown(id, ev) {
    if (ev) ev.stopPropagation();
    const target = document.getElementById(id);
    const wasOpen = target.classList.contains('open');
    document.querySelectorAll('.dd-wrap.open').forEach(el => el.classList.remove('open'));
    if (!wasOpen) target.classList.add('open');
  }
  document.addEventListener('click', () => {
    document.querySelectorAll('.dd-wrap.open').forEach(el => el.classList.remove('open'));
  });

  function selectModel(modelId) {
    const pid = appState.selectedProvider;
    appState.selectedModels[pid] = modelId;
    appState.config['model_' + pid] = modelId;
    if (pid === 'local' && modelId) appState.config.ollama_model = modelId;
    document.querySelectorAll('.dd-wrap.open').forEach(el => el.classList.remove('open'));
    renderModelDropdowns();
    renderActiveHeaderPill();
    sendAction('select_model', { provider: pid, model: modelId });
  }

  let appState = {
    config: {},
    providers: [],
    selectedProvider: 'antigravity',
    selectedModels: {},
    whisperModel: 'base',
    whisperLang: 'es',
    env: {},
    gnomeExt: {},
    quota: null,
    summary: null,
    activity: [],
  };

  document.addEventListener('mousemove', (e) => {
    const cx = window.innerWidth / 2;
    const dx = (e.clientX - cx) / (window.innerWidth / 2);
    const dy = (e.clientY - 52) / window.innerHeight;
    const r = document.documentElement.style;
    r.setProperty('--head-x', (dx * 4.5).toFixed(1) + 'px');
    r.setProperty('--head-y', (dy * 3.5).toFixed(1) + 'px');
    r.setProperty('--head-rot', (dx * 4).toFixed(1) + 'deg');
    r.setProperty('--eye-x', (dx * 7).toFixed(1) + 'px');
    r.setProperty('--eye-y', (dy * 5).toFixed(1) + 'px');
  });

  function sendAction(action, data = {}) {
    if (window.webkit && window.webkit.messageHandlers && window.webkit.messageHandlers.pybridge) {
      window.webkit.messageHandlers.pybridge.postMessage(JSON.stringify({ action, ...data }));
    }
  }

  function toggleCompact(compact) {
    document.body.classList.toggle('compact', compact);
    sendAction('set_compact', { compact });
  }
  window.uiSetCompact = function(compact) {
    document.body.classList.toggle('compact', !!compact);
  };

  function switchTab(tabName) {
    ['main', 'activity', 'usage', 'settings'].forEach(t => {
      document.getElementById('tab-' + t).classList.toggle('active', t === tabName);
    });
    document.getElementById('btnTabMain').classList.toggle('active', tabName === 'main');
    document.getElementById('btnTabActivity').classList.toggle('active', tabName === 'activity');
    document.getElementById('btnTabUsage').classList.toggle('active', tabName === 'usage');
    document.getElementById('btnTabSettings').classList.toggle('active', tabName === 'settings');
    if (tabName === 'usage') sendAction('refresh_quota');
    if (tabName === 'settings') sendAction('refresh_providers');
  }
  window.uiSwitchTab = switchTab;

  function pickSeg(kind, val) {
    if (kind === 'whisper') appState.whisperModel = val;
    if (kind === 'lang') appState.whisperLang = val;
    syncSegControls();
  }
  function syncSegControls() {
    document.querySelectorAll('#segWhisper .seg-opt').forEach(b => b.classList.toggle('active', b.dataset.val === appState.whisperModel));
    document.querySelectorAll('#segLang .seg-opt').forEach(b => b.classList.toggle('active', b.dataset.val === appState.whisperLang));
  }

  function openOnboarding() {
    document.getElementById('onboardingOverlay').classList.add('show');
    sendAction('refresh_providers');
  }
  function refreshProviders() {
    document.getElementById('onbToast').textContent = 'Actualizando cuentas y modelos…';
    document.getElementById('settingsToast').textContent = 'Actualizando cuentas y modelos…';
    sendAction('refresh_providers', { force: true });
  }
  function selectProvider(pid) {
    appState.selectedProvider = pid;
    renderProviderGrids();
    sendAction('select_provider', { provider: pid });
  }
  function loginSelectedProvider() { sendAction('login_provider', { provider: appState.selectedProvider }); }
  function logoutSelectedProvider() { sendAction('logout_provider', { provider: appState.selectedProvider }); }
  function finishOnboarding() {
    const pid = appState.selectedProvider;
    const chosenModel = (appState.selectedModels[pid] || appState.config['model_' + pid] || '').trim();
    document.getElementById('onboardingOverlay').classList.remove('show');
    sendAction('finish_onboarding', { provider: pid, model: chosenModel });
  }
  function submitManualText() {
    const inp = document.getElementById('manualInput');
    const text = inp.value.trim();
    if (!text) return;
    inp.value = '';
    sendAction('manual_text', { text });
  }
  function onInputKey(e) { if (e.key === 'Enter') { e.preventDefault(); submitManualText(); } }
  function copyText(txt) { sendAction('copy_text', { text: txt }); }

  let capturingKey = false;
  function startKeyCapture() {
    capturingKey = true;
    document.getElementById('btnCaptureKey').textContent = 'Presiona…';
    sendAction('start_key_capture');
  }
  window.uiKeyCaptured = function(accel) {
    capturingKey = false;
    document.getElementById('cfgShortcut').value = accel;
    document.getElementById('btnCaptureKey').textContent = 'Listo';
    setTimeout(() => { document.getElementById('btnCaptureKey').textContent = 'Capturar'; }, 1400);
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
      sendAction('toggle_mic');
      return;
    }
    const tag = document.activeElement ? document.activeElement.tagName.toLowerCase() : '';
    const onbVisible = document.getElementById('onboardingOverlay').classList.contains('show');
    if (e.code === 'Space' && !onbVisible && tag !== 'input' && tag !== 'textarea') {
      e.preventDefault();
      sendAction('toggle_mic');
    }
  });

  function _normalizeModels(list) {
    return (list || []).map(m => typeof m === 'string' ? { id: m, label: m } : m).filter(m => m && m.id);
  }

  function renderModelDropdowns() {
    const provs = appState.providers || [];
    const cur = provs.find(p => p.id === appState.selectedProvider);
    if (!cur) return;

    const models = _normalizeModels(cur.models);
    const chosenId = (appState.selectedModels[cur.id] ?? appState.config['model_' + cur.id] ?? (cur.id === 'local' ? (appState.config.ollama_model || '') : '')).trim();
    const matched = models.find(m => m.id === chosenId);
    const displayLbl = matched ? matched.label : (chosenId || (cur.id === 'local' && models[0] ? models[0].label : 'Por defecto de tu cuenta'));

    const options = [];
    if (cur.id !== 'local') {
      options.push({ id: '', label: 'Por defecto de tu cuenta', sub: 'Usa el modelo predeterminado del harness' });
    }
    models.forEach(m => options.push({ id: m.id, label: m.label, sub: m.id !== m.label ? m.id : '' }));

    const menuHtml = options.length
      ? options.map(opt => {
          const isAct = opt.id === chosenId;
          return `<button type="button" class="dd-item ${isAct ? 'active' : ''}" onclick="selectModel(${esc(JSON.stringify(opt.id))})">
            <span class="dd-item-main">
              <span class="dd-item-title">${esc(opt.label)}</span>
              ${opt.sub ? `<span class="dd-item-id mono">${esc(opt.sub)}</span>` : ''}
            </span>
            ${isAct ? '<span class="dot ok"></span>' : ''}
          </button>`;
        }).join('')
      : `<div class="note" style="padding:8px;">Sin modelos detectados. Inicia sesión y pulsa refrescar.</div>`;

    document.getElementById('ddSettingsModelLbl').textContent = displayLbl;
    document.getElementById('ddSettingsModelMenu').innerHTML = menuHtml;
    document.getElementById('ddOnbModelLbl').textContent = displayLbl;
    document.getElementById('ddOnbModelMenu').innerHTML = menuHtml;
    document.getElementById('cfgModelCount').textContent = models.length ? `${models.length} disponibles` : '';
  }

  function renderActiveHeaderPill() {
    const provs = appState.providers || [];
    const activeId = appState.config.provider || appState.selectedProvider;
    const active = provs.find(p => p.id === activeId);
    if (!active) return;
    const models = _normalizeModels(active.models);
    const chosenId = (appState.selectedModels[active.id] ?? appState.config['model_' + active.id] ?? '').trim();
    const matched = models.find(m => m.id === chosenId);
    const shortModel = matched ? matched.label : (chosenId || (active.logged_in ? 'Conectado' : active.auth_label));
    document.getElementById('activeProviderDot').className = 'dot ' + (active.logged_in ? 'ok' : (active.installed ? 'warn' : 'err'));
    document.getElementById('activeProviderText').textContent = `${active.label} · ${shortModel}`;
  }

  function renderProviderGrids() {
    const provs = appState.providers || [];
    const sel = appState.selectedProvider;
    const html = provs.map(p => {
      const dotCls = p.logged_in ? 'ok' : (p.installed ? 'warn' : 'err');
      const activeCls = p.id === sel ? 'selected' : '';
      const mark = ICONS[p.id] || ICONS.local;
      return `<div class="prov-card ${activeCls}" onclick="selectProvider('${esc(p.id)}')">
        <div class="prov-top">
          <span class="prov-name">${mark}<span>${esc(p.label)}</span></span>
          <span class="dot ${dotCls}"></span>
        </div>
        <div class="prov-sub">${esc(p.account_hint && p.logged_in ? p.account_hint : p.auth_label)}</div>
      </div>`;
    }).join('');
    document.getElementById('onbProviderGrid').innerHTML = html;
    document.getElementById('settingsProviderGrid').innerHTML = html;

    const cur = provs.find(p => p.id === sel);
    if (!cur) return;

    document.getElementById('onbVoiceNote').textContent = cur.voice_note || '';
    const authDiv = document.getElementById('onbAuthControls');
    if (cur.id === 'local') {
      authDiv.innerHTML = cur.logged_in
        ? `<span class="tag" style="color:var(--green);border-color:rgba(52,211,153,0.35);">${esc(cur.auth_label)}</span>`
        : (cur.installed
            ? `<button class="sm-btn accent" onclick="loginSelectedProvider()">Iniciar Ollama</button><span class="note">${esc(cur.account_hint)}</span>`
            : `<span class="note">${esc(cur.install_hint)}</span>`);
    } else {
      if (!cur.installed) {
        authDiv.innerHTML = `<span class="note mono">${esc(cur.install_hint)}</span>
          <button class="sm-btn" onclick="copyText(${esc(JSON.stringify(cur.install_hint))})">${ICONS.copy} Copiar</button>`;
      } else if (cur.logged_in) {
        authDiv.innerHTML = `<span class="tag" style="color:var(--green);border-color:rgba(52,211,153,0.35);">Conectado · ${esc(cur.account_hint || cur.label)}</span>`;
      } else {
        authDiv.innerHTML = `<button class="sm-btn accent" onclick="loginSelectedProvider()">Iniciar sesión con ${esc(cur.label)}</button>`;
      }
    }

    document.getElementById('onbModelRow').style.display = (cur.logged_in || cur.id === 'local' || (cur.models && cur.models.length)) ? 'flex' : 'none';

    document.getElementById('settingsAuthSummary').textContent = `${cur.label} · ${cur.account_hint || cur.auth_label}`;
    document.getElementById('settingsVoiceNote').textContent = cur.voice_note || '';
    const loginBtn = document.getElementById('btnSettingsLogin');
    const logoutBtn = document.getElementById('btnSettingsLogout');
    loginBtn.style.display = (!cur.logged_in && cur.installed) ? 'inline-flex' : 'none';
    loginBtn.textContent = cur.id === 'local' ? 'Iniciar Ollama' : 'Iniciar sesión';
    logoutBtn.style.display = (cur.logged_in && cur.id !== 'local') ? 'inline-flex' : 'none';

    const extraVoice = document.getElementById('settingsExtraVoice');
    if (cur.native_voice_available && cur.native_voice_label) {
      extraVoice.style.display = 'flex';
      document.getElementById('btnNativeVoice').textContent = cur.native_voice_label;
    } else {
      extraVoice.style.display = 'none';
    }

    // Mostrar configuración de Whisper local SOLO cuando el usuario elige Modelo Local
    document.getElementById('whisperSection').style.display = cur.id === 'local' ? 'flex' : 'none';

    renderModelDropdowns();
    renderActiveHeaderPill();
  }

  function renderQuickChips() {
    const acts = (appState.env && appState.env.quick_actions) || [];
    document.getElementById('quickChips').innerHTML = acts.map(a => {
      const ico = ICONS[a.icon] || ICONS.terminal;
      return `<button class="chip" onclick="sendAction('quick_cmd', {label:${esc(JSON.stringify(a.title))}, cmd:${esc(JSON.stringify(a.cmd))}})">${ico}<span>${esc(a.label)}</span></button>`;
    }).join('');
  }

  function renderActivity() {
    const list = appState.activity || [];
    const el = document.getElementById('activityContainer');
    if (!list.length) {
      el.innerHTML = `<div class="empty">Sin interacciones registradas.<br/>Pide algo por voz o texto para inspeccionar cada paso.</div>`;
      return;
    }
    el.innerHTML = list.map((e, idx) => {
      const dotCls = e.status === 'success' ? 'ok' : (e.status === 'cancelled' || e.status === 'needs_confirm' ? 'warn' : 'err');
      const u = e.usage || {};
      const tokStr = u.total_tokens ? `${u.total_tokens >= 1000 ? (u.total_tokens/1000).toFixed(1)+'k' : u.total_tokens} tok` : '';
      const costStr = (typeof u.cost_usd === 'number' && u.cost_usd > 0) ? `$${u.cost_usd.toFixed(4)}` : '';
      const stepsHtml = (e.steps || []).map(st => {
        const sc = st.status === 'ok' ? 'ok' : (st.status === 'err' ? 'err' : 'warn');
        return `<div class="step-item"><span class="dot ${sc}" style="margin-top:4px;"></span><div><b>${esc(st.name)}</b>${st.duration_ms ? ` <span class="mono" style="color:var(--text-3);">${esc(st.duration_ms)}ms</span>` : ''} — ${esc(st.detail)}</div></div>`;
      }).join('');
      const outBlock = (e.stdout_preview || e.stderr_preview)
        ? `<pre class="trace-pre mono">${esc([e.stdout_preview, e.stderr_preview].filter(Boolean).join('\n'))}</pre>`
        : '';
      return `<div class="act-card ${idx === 0 ? 'open' : ''}" onclick="this.classList.toggle('open')">
        <div class="act-top">
          <div class="act-title"><span class="dot ${dotCls}"></span><span class="txt">${esc(e.user_text)}</span></div>
          <span class="mono" style="font-size:10px;color:var(--text-3);flex-shrink:0;">${esc(e.time_str)}</span>
        </div>
        <div class="act-meta mono">
          <span>${esc(e.provider_label)}${e.model ? ' · ' + esc(e.model) : ''}</span>
          ${e.duration_ms ? `<span>${esc(e.duration_ms)}ms</span>` : ''}
          ${tokStr ? `<span>${esc(tokStr)}</span>` : ''}
          ${costStr ? `<span>${esc(costStr)}</span>` : ''}
        </div>
        ${e.command ? `<div class="act-cmd mono">${esc(e.command)}</div>` : ''}
        <div class="act-detail">
          ${stepsHtml}
          ${outBlock}
          ${e.error ? `<div class="note" style="color:#fda4af;">${esc(e.error)}</div>` : ''}
          ${e.command && e.command !== 'CANCELADO' ? `<div class="btn-row" onclick="event.stopPropagation()">
            <button class="sm-btn" onclick="copyText(${esc(JSON.stringify(e.command))})">${ICONS.copy} Copiar</button>
            <button class="sm-btn" onclick="sendAction('quick_cmd', {label:${esc(JSON.stringify(e.user_text))}, cmd:${esc(JSON.stringify(e.command))}})">${ICONS.play} Re-ejecutar</button>
          </div>` : ''}
        </div>
      </div>`;
    }).join('');
  }

  function renderUsage() {
    const s = appState.summary || { today: {}, week: {}, total: {}, by_provider: {} };
    const fmtTok = (b) => b.has_token_data ? (b.total_tokens >= 1000 ? (b.total_tokens/1000).toFixed(1)+'k tok' : b.total_tokens+' tok') : 'Sin tokens';
    const fmtCost = (b) => (b.has_cost_data && b.cost_usd > 0) ? ` · $${b.cost_usd.toFixed(4)}` : '';
    document.getElementById('usageMetricsGrid').innerHTML = [
      ['Hoy', s.today || {}], ['7 días', s.week || {}], ['Total', s.total || {}]
    ].map(([lbl, b]) => `<div class="metric">
      <div class="metric-k">${lbl}</div>
      <div class="metric-v mono">${esc(b.requests || 0)}</div>
      <div class="metric-s mono">${esc(fmtTok(b))}${esc(fmtCost(b))}</div>
    </div>`).join('');

    const byProv = Object.entries(s.by_provider || {});
    document.getElementById('usageByProvider').innerHTML = byProv.length
      ? byProv.map(([pid, b]) => `<div class="act-card" style="cursor:default;">
          <div class="act-top">
            <span style="font-size:12px;font-weight:600;">${esc(b.label || pid)}</span>
            <span class="note mono">${esc(b.requests)} · ${esc(fmtTok(b))}${esc(fmtCost(b))}</span>
          </div>
          <div class="act-meta mono"><span>Media ${esc(b.avg_ms || 0)}ms</span><span>Éxito ${esc(b.success || 0)}/${esc(b.requests || 0)}</span></div>
        </div>`).join('')
      : `<div class="note">Todavía no hay consultas registradas.</div>`;

    const q = appState.quota;
    if (q) {
      document.getElementById('quotaProvTitle').textContent = `Cuota · ${q.label}`;
      document.getElementById('quotaStatusText').textContent = q.status_text || '';
      const items = q.items || [];
      document.getElementById('quotaItemsContainer').innerHTML = items.map(it => {
        const rem = typeof it.remaining_pct === 'number' ? Math.min(100, Math.max(0, it.remaining_pct))
                  : (typeof it.used_pct === 'number' ? Math.min(100, Math.max(0, 100 - it.used_pct)) : null);
        const cls = rem !== null ? (rem <= 20 ? 'low' : (rem <= 50 ? 'mid' : '')) : '';
        return `<div>
          <div style="display:flex;justify-content:space-between;font-size:11px;">
            <span style="color:var(--text-1);">${esc(it.label)}</span>
            <span class="mono" style="color:var(--text-2);">${esc(it.detail || '')}</span>
          </div>
          ${rem !== null ? `<div class="q-track"><div class="q-fill ${cls}" style="width:${rem}%"></div></div>` : ''}
          ${it.reset ? `<div class="note mono" style="font-size:9.5px;color:var(--text-3);margin-top:2px;">Reinicio: ${esc(it.reset)}</div>` : ''}
        </div>`;
      }).join('');
      const pre = document.getElementById('quotaRawPre');
      if (q.raw_text && !items.length) { pre.style.display = 'block'; pre.textContent = q.raw_text; }
      else { pre.style.display = 'none'; }
    }
  }

  function saveSettingsUI() {
    const pid = appState.selectedProvider;
    const chosenModel = (appState.selectedModels[pid] ?? appState.config['model_' + pid] ?? '').trim();
    const cfg = {
      provider: pid,
      ['model_' + pid]: chosenModel,
      whisper_model: appState.whisperModel,
      whisper_language: appState.whisperLang,
      silent_record_mode: document.getElementById('cfgSilentRec').checked,
      enable_tray_icon: document.getElementById('cfgTray').checked,
      enable_live_notifications: document.getElementById('cfgLiveNotif').checked,
      enable_notifications: document.getElementById('cfgNotif').checked,
      enable_tts: document.getElementById('cfgTts').checked,
      custom_shortcut: document.getElementById('cfgShortcut').value.trim() || '<Super>v',
      ollama_url: document.getElementById('cfgUrl').value.trim() || 'http://localhost:11434/api/generate',
      lmstudio_url: document.getElementById('cfgLmUrl').value.trim() || 'http://localhost:1234/v1/chat/completions',
    };
    if (pid === 'local' && cfg.model_local) cfg.ollama_model = cfg.model_local;
    sendAction('save_settings', { config: cfg });
    switchTab('main');
  }

  window.uiBootstrap = function(payload) {
    appState.config = payload.config || {};
    appState.selectedProvider = appState.config.provider || 'antigravity';
    appState.selectedModels = {
      antigravity: appState.config.model_antigravity || '',
      claude: appState.config.model_claude || '',
      codex: appState.config.model_codex || '',
      local: appState.config.model_local || appState.config.ollama_model || '',
    };
    appState.whisperModel = appState.config.whisper_model || 'base';
    appState.whisperLang = appState.config.whisper_language || 'es';
    appState.env = payload.env || {};
    appState.gnomeExt = payload.gnome_ext || {};
    appState.providers = payload.providers || [];
    appState.activity = payload.activity || [];
    appState.summary = payload.summary || null;
    appState.quota = payload.quota || null;

    document.getElementById('headerStatus').textContent = (appState.env.summary_badge || 'Linux') + ' · En línea';
    document.getElementById('onbEnvHint').textContent = `${appState.env.distro_name || 'Linux'} · ${appState.env.desktop_label || 'Desktop'} · Audio ${appState.env.audio_backend || ''}`;
    document.getElementById('cfgSilentRec').checked = appState.config.silent_record_mode !== false;
    document.getElementById('cfgTray').checked = appState.config.enable_tray_icon !== false;
    document.getElementById('cfgLiveNotif').checked = appState.config.enable_live_notifications !== false;
    document.getElementById('cfgNotif').checked = appState.config.enable_notifications !== false;
    document.getElementById('cfgTts').checked = !!appState.config.enable_tts;
    document.getElementById('cfgShortcut').value = appState.config.custom_shortcut || '<Super>v';
    document.getElementById('cfgUrl').value = appState.config.ollama_url || 'http://localhost:11434/api/generate';
    document.getElementById('cfgLmUrl').value = appState.config.lmstudio_url || 'http://localhost:1234/v1/chat/completions';
    document.getElementById('shortcutHint').textContent = payload.shortcut_hint || '';
    if (payload.quota_label) document.getElementById('activeQuotaText').textContent = payload.quota_label;

    if (appState.env.desktop === 'gnome' && appState.gnomeExt.source_available) {
      document.getElementById('gnomeExtRow').style.display = 'flex';
      const st = appState.gnomeExt;
      document.getElementById('gnomeExtStatus').textContent = st.enabled ? 'Activa junto al reloj' : (st.installed ? 'Instalada · cierra sesión y vuelve a entrar para activarla' : 'Muestra Grabando / Pensando junto al reloj');
      document.getElementById('btnInstallGnomeExt').textContent = st.enabled ? 'Reinstalar' : 'Instalar';
    }

    syncSegControls();
    renderQuickChips();
    renderProviderGrids();
    renderActivity();
    renderUsage();

    if (!appState.config.onboarding_done) {
      document.getElementById('onboardingOverlay').classList.add('show');
    }
  };

  window.uiUpdateProviders = function(providers, config) {
    if (config) appState.config = config;
    appState.providers = providers || [];
    document.getElementById('onbToast').textContent = '';
    document.getElementById('settingsToast').textContent = '';
    renderProviderGrids();
  };

  window.uiToast = function(msg) {
    document.getElementById('onbToast').textContent = msg;
    document.getElementById('settingsToast').textContent = msg;
  };

  window.uiSetAudioLevel = function(lvl) {
    const v = Math.max(0.05, Math.min(1.0, Number(lvl) || 0.05));
    const weights = [0.45, 0.78, 0.68, 1.0, 0.72, 0.85, 0.48];
    document.querySelectorAll('.eq').forEach(eq => {
      const bars = eq.querySelectorAll('span');
      bars.forEach((bar, i) => {
        const w = weights[i % weights.length];
        const jitter = 0.82 + 0.36 * Math.abs(Math.sin(performance.now() * 0.015 + i * 1.3));
        const px = Math.round(4 + Math.min(1, v * w * jitter) * 16);
        bar.style.animation = 'none';
        bar.style.height = px + 'px';
        bar.style.opacity = (0.55 + v * 0.45).toFixed(2);
      });
    });
  };

  window.uiSetState = function(state, title, subtitle) {
    document.body.setAttribute('data-state', state);
    document.getElementById('stageTitle').textContent = title;
    document.getElementById('stageSubtitle').textContent = subtitle;
    document.getElementById('compactTitle').textContent = title;
    document.getElementById('compactSub').textContent = subtitle;
    const isRec = state === 'recording';
    document.getElementById('mainMicBtn').innerHTML = (isRec ? ICONS.stop : ICONS.mic) + '<span>' + (isRec ? 'Detener' : 'Hablar') + '</span>';
    document.getElementById('compactMicBtn').innerHTML = isRec ? ICONS.stop : ICONS.mic;
  };

  window.uiSetPipeline = function(stepsMap) {
    ['record', 'transcribe', 'llm', 'safety', 'exec'].forEach(k => {
      document.getElementById('pipe-' + k).className = 'rail-node' + (stepsMap[k] ? ' ' + stepsMap[k] : '');
    });
  };

  window.uiUpdateInteraction = function(userText, command, statusText) {
    document.getElementById('spokenQuote').textContent = '«' + userText + '»';
    document.getElementById('cmdCode').textContent = command;
    document.getElementById('resultBadge').textContent = statusText;
    document.getElementById('compactSub').textContent = command !== '—' ? command : statusText;
  };

  window.uiShowConfirm = function(show, reason) {
    const bar = document.getElementById('confirmBar');
    bar.classList.toggle('show', !!show);
    if (reason) document.getElementById('confirmText').textContent = `${reason}. ¿Ejecutar?`;
  };

  window.uiUpdateActivityAndUsage = function(activity, summary, quotaLabel) {
    appState.activity = activity || [];
    appState.summary = summary || appState.summary;
    if (quotaLabel) document.getElementById('activeQuotaText').textContent = quotaLabel;
    renderActivity();
    renderUsage();
  };

  window.uiUpdateQuota = function(quota, quotaLabel) {
    appState.quota = quota;
    if (quotaLabel) document.getElementById('activeQuotaText').textContent = quotaLabel;
    renderUsage();
  };

  window.uiUpdateGnomeExt = function(st, msg) {
    appState.gnomeExt = st || {};
    document.getElementById('gnomeExtStatus').textContent = msg || (st.enabled ? 'Activa junto al reloj' : 'Instalada');
    document.getElementById('btnInstallGnomeExt').textContent = st.enabled ? 'Reinstalar' : 'Instalar';
  };
</script>
</body>
</html>
""".replace("__EAGLE_SVG__", EAGLE_SVG_TEMPLATE)


class AssistantWindow(Gtk.ApplicationWindow):
    EXPANDED_WIDTH = 456
    EXPANDED_HEIGHT = 556
    COMPACT_WIDTH = 368
    COMPACT_HEIGHT = 68

    def __init__(self, app, engine: AssistantEngine, tray: TrayController | None = None):
        super().__init__(application=app)
        self.engine = engine
        self.tray = tray
        self.last_command = ""
        self.last_user_text = ""
        self._is_compact = False
        self._pending_confirm: dict[str, Any] | None = None
        self._rec_timer_id = 0
        self._idle_reset_id = 0
        self._login_poll_id = 0
        self._login_poll_target = ""
        self._login_poll_left = 0

        self.set_title("No Hands PC")
        self.set_icon_name("nohandspc")
        self.set_decorated(False)
        self.set_resizable(False)
        self.set_default_size(self.EXPANDED_WIDTH, self.EXPANDED_HEIGHT)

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
            Gtk.STYLE_PROVIDER_PRIORITY_APPLICATION,
        )

        self.overlay = Gtk.Overlay()
        self.overlay.set_size_request(self.EXPANDED_WIDTH, self.EXPANDED_HEIGHT)
        self.set_child(self.overlay)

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

        self.drag_handle = Gtk.WindowHandle()
        drag_box = Gtk.Box()
        drag_box.set_size_request(150, 42)
        self.drag_handle.set_child(drag_box)
        self.drag_handle.set_halign(Gtk.Align.START)
        self.drag_handle.set_valign(Gtk.Align.START)
        self.drag_handle.set_margin_start(60)
        self.drag_handle.set_margin_top(12)
        self.overlay.add_overlay(self.drag_handle)

        self.capturing_key = False
        key_ctrl = Gtk.EventControllerKey()
        key_ctrl.set_propagation_phase(Gtk.PropagationPhase.CAPTURE)
        key_ctrl.connect("key-pressed", self._on_gdk_key_pressed)
        self.add_controller(key_ctrl)

        self._sync_tray("ready", "Listo", f"Esperando orden ({self.engine.active_provider_label()})", notify_live=False)

    def _quota_label(self) -> str:
        return self.engine.usage_store.compact_label(self.engine.active_provider_id())

    def _sync_tray(self, state: str, title: str, detail: str = "", short_label: str | None = None, notify_live: bool = True):
        if self.tray:
            self.tray.update_state(
                state=state,
                title=title,
                detail=detail,
                provider=self.engine.active_provider_label(),
                quota=self._quota_label(),
                short_label=short_label,
                notify_live=notify_live,
            )

    def _schedule_idle_reset(self, delay_ms: int = 3400):
        self._cancel_idle_reset()
        self._idle_reset_id = GLib.timeout_add(delay_ms, self._reset_to_idle_cb)

    def _cancel_idle_reset(self):
        if self._idle_reset_id:
            GLib.source_remove(self._idle_reset_id)
            self._idle_reset_id = 0

    def _reset_to_idle_cb(self) -> bool:
        self._idle_reset_id = 0
        if not self.engine.is_recording:
            self.set_status("ready", "Listo para escucharte", "Pulsa Hablar, Espacio o la tecla Record", notify_live=False)
        return False

    def set_compact_mode(self, compact: bool):
        self._is_compact = bool(compact)
        self._set_compact_size(self._is_compact)
        self._eval_js(f"if(window.uiSetCompact) window.uiSetCompact({json.dumps(self._is_compact)});")

    def _on_gdk_key_pressed(self, _controller, keyval, _keycode, state):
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

    def _on_load_changed(self, _webview, load_event):
        if load_event == WebKit.LoadEvent.FINISHED:
            if self._is_compact:
                self._eval_js("if(window.uiSetCompact) window.uiSetCompact(true);")
            threading.Thread(target=self._bootstrap_async, daemon=True).start()

    def _bootstrap_async(self):
        providers = self.engine.check_providers()
        shortcut_info = register_desktop_shortcuts(self.engine.config.get("custom_shortcut", "<Super>v"))
        payload = {
            "config": self.engine.config,
            "env": self.engine.env,
            "gnome_ext": get_gnome_extension_status(),
            "providers": providers,
            "activity": self.engine.usage_store.list_recent(40),
            "summary": self.engine.usage_store.summarize(),
            "quota": self.engine.get_quota(),
            "quota_label": self._quota_label(),
            "shortcut_hint": shortcut_info.get("message", ""),
        }
        self._eval_js(f"if(window.uiBootstrap) window.uiBootstrap({json.dumps(payload, ensure_ascii=False)});")
        self._sync_tray("ready", "Listo", f"Esperando orden ({self.engine.active_provider_label()})", notify_live=False)

    def _eval_js(self, script: str):
        GLib.idle_add(
            lambda: self.webview.evaluate_javascript(script, -1, None, None, None, None, None) or False
        )

    def open_tab(self, tab: str):
        if tab in ("main", "activity", "usage", "settings"):
            self.set_compact_mode(False)
            self._eval_js(f"if(window.uiSwitchTab) window.uiSwitchTab({json.dumps(tab)});")

    def _on_js_message(self, _ucm, js_result):
        try:
            data = json.loads(js_result.to_string())
        except Exception as e:
            print(f"Error leyendo mensaje JS: {e}")
            return

        action = data.get("action")
        if action == "toggle_mic":
            self.on_mic_toggle()
        elif action == "manual_text":
            text = (data.get("text") or "").strip()
            if text:
                threading.Thread(target=self._process_command_pipeline, args=(text, "text", []), daemon=True).start()
        elif action == "quick_cmd":
            label = data.get("label", "Acción rápida")
            cmd = (data.get("cmd") or "").strip()
            if cmd and cmd != "CANCELADO":
                threading.Thread(target=self._execute_direct_command, args=(label, cmd), daemon=True).start()
        elif action == "confirm_pending":
            pending = self._pending_confirm
            self._pending_confirm = None
            self._eval_js("if(window.uiShowConfirm) window.uiShowConfirm(false);")
            if pending:
                threading.Thread(target=self._execute_confirmed, args=(pending,), daemon=True).start()
        elif action == "cancel_pending":
            pending = self._pending_confirm
            self._pending_confirm = None
            self._eval_js("if(window.uiShowConfirm) window.uiShowConfirm(false);")
            if pending:
                pending["steps"].append({"name": "Seguridad", "status": "err", "detail": "Cancelado por el usuario", "duration_ms": 0})
                self._record_and_push({**pending, "status": "cancelled", "safety_status": "cancelled"})
                self.set_status("cancelled", "Cancelado", "Comando no ejecutado")
                self._update_interaction_view(pending["user_text"], pending["command"], "Cancelado")
                self._schedule_idle_reset()
        elif action == "copy_cmd":
            if self.last_command and self.last_command != "—":
                self.get_display().get_clipboard().set(self.last_command)
                self.engine.send_notification("Portapapeles", "Comando copiado")
        elif action == "copy_text":
            txt = data.get("text", "")
            if txt:
                self.get_display().get_clipboard().set(txt)
                self._toast("Copiado al portapapeles")
        elif action == "rerun_cmd":
            if self.last_command and self.last_command not in ("—", "CANCELADO"):
                threading.Thread(
                    target=self._execute_direct_command,
                    args=(self.last_user_text or "Re-ejecución", self.last_command),
                    daemon=True,
                ).start()
        elif action == "refresh_providers":
            force = bool(data.get("force", False))
            threading.Thread(target=self._refresh_providers_async, args=(force,), daemon=True).start()
        elif action == "select_provider":
            pid = data.get("provider", "antigravity")
            if pid in PROVIDER_META:
                self.engine.config["provider"] = pid
                save_config(self.engine.config)
                threading.Thread(target=self._refresh_providers_async, args=(False,), daemon=True).start()
        elif action == "select_model":
            pid = data.get("provider", self.engine.active_provider_id())
            model_id = (data.get("model") or "").strip()
            if pid in PROVIDER_META:
                self.engine.config[f"model_{pid}"] = model_id
                if pid == "local" and model_id:
                    self.engine.config["ollama_model"] = model_id
                save_config(self.engine.config)
                self._toast(f"Modelo guardado: {model_id or 'Por defecto'}")
        elif action == "login_provider":
            pid = data.get("provider", self.engine.active_provider_id())
            ok, msg = self.engine.login_provider(pid)
            self._toast(msg)
            if ok:
                self._start_login_polling(pid)
        elif action == "logout_provider":
            pid = data.get("provider", self.engine.active_provider_id())
            _ok, msg = self.engine.logout_provider(pid)
            self._toast(msg)
            threading.Thread(target=self._refresh_providers_async, args=(True,), daemon=True).start()
        elif action == "finish_onboarding":
            pid = data.get("provider", "antigravity")
            chosen_model = (data.get("model") or data.get("local_model") or "").strip()
            self.engine.config["provider"] = pid
            self.engine.config["onboarding_done"] = True
            if chosen_model:
                self.engine.config[f"model_{pid}"] = chosen_model
                if pid == "local":
                    self.engine.config["ollama_model"] = chosen_model
            save_config(self.engine.config)
            threading.Thread(target=self._refresh_providers_async, args=(False,), daemon=True).start()
            threading.Thread(target=self._refresh_quota_async, daemon=True).start()
            self.set_status("success", "Todo listo", f"Conectado con {self.engine.active_provider_label()}")
            self._schedule_idle_reset(2500)
        elif action == "open_native_voice":
            _ok, msg = self.engine.open_native_voice()
            self._toast(msg)
        elif action == "refresh_quota":
            threading.Thread(target=self._refresh_quota_async, daemon=True).start()
        elif action == "clear_activity":
            self.engine.usage_store.clear()
            self._push_activity_and_usage()
        elif action == "install_gnome_ext":
            _ok, msg = install_gnome_extension()
            st = get_gnome_extension_status()
            self._eval_js(f"if(window.uiUpdateGnomeExt) window.uiUpdateGnomeExt({json.dumps(st)}, {json.dumps(msg)});")
            self._toast(msg)
        elif action == "start_key_capture":
            self.capturing_key = True
        elif action == "set_compact":
            self._is_compact = bool(data.get("compact", False))
            self._set_compact_size(self._is_compact)
        elif action == "save_settings":
            new_cfg = data.get("config", {})
            self.engine.config.update(new_cfg)
            save_config(self.engine.config)
            if self.tray:
                self.tray.set_preferences(
                    enable_tray=bool(self.engine.config.get("enable_tray_icon", True)),
                    enable_live_notifications=bool(self.engine.config.get("enable_live_notifications", True)),
                )
            info = register_desktop_shortcuts(self.engine.config.get("custom_shortcut", "<Super>v"))
            self._toast(info.get("message", "Cambios guardados"))
            self.set_status("success", "Ajustes guardados", f"Proveedor: {self.engine.active_provider_label()}")
            self._schedule_idle_reset(2500)
            threading.Thread(target=self._refresh_providers_async, daemon=True).start()
        elif action == "close_app":
            self.set_visible(False)
        elif action == "quit_app":
            app = self.get_application()
            if app:
                app.quit()

    def _toast(self, msg: str):
        self._eval_js(f"if(window.uiToast) window.uiToast({json.dumps(msg)});")

    def _refresh_providers_async(self, force_refresh: bool = False):
        providers = self.engine.check_providers(force_refresh=force_refresh)
        self._eval_js(
            f"if(window.uiUpdateProviders) window.uiUpdateProviders({json.dumps(providers, ensure_ascii=False)}, {json.dumps(self.engine.config, ensure_ascii=False)});"
        )
        self._sync_tray("ready", "Listo", f"Esperando orden ({self.engine.active_provider_label()})", notify_live=False)

    def _refresh_quota_async(self):
        quota = self.engine.get_quota()
        self._eval_js(
            f"if(window.uiUpdateQuota) window.uiUpdateQuota({json.dumps(quota, ensure_ascii=False)}, {json.dumps(self._quota_label())});"
        )

    def _start_login_polling(self, provider_id: str):
        if self._login_poll_id:
            GLib.source_remove(self._login_poll_id)
        self._login_poll_target = provider_id
        self._login_poll_left = 60
        self._login_poll_id = GLib.timeout_add(2000, self._poll_login_tick)

    def _poll_login_tick(self) -> bool:
        self._login_poll_left -= 1
        if self._login_poll_left <= 0:
            self._login_poll_id = 0
            return False
        target = self._login_poll_target

        def _check():
            st = self.engine.check_provider(target)
            if st.get("logged_in"):
                GLib.idle_add(self._stop_login_poll_success, st)

        threading.Thread(target=_check, daemon=True).start()
        return True

    def _stop_login_poll_success(self, st: dict[str, Any]) -> bool:
        if self._login_poll_id:
            GLib.source_remove(self._login_poll_id)
            self._login_poll_id = 0
        self._toast(f"Conectado con {st['label']}")
        threading.Thread(target=self._refresh_providers_async, daemon=True).start()
        threading.Thread(target=self._refresh_quota_async, daemon=True).start()
        return False

    def _set_compact_size(self, compact: bool):
        if compact:
            self.overlay.set_size_request(self.COMPACT_WIDTH, self.COMPACT_HEIGHT)
            self.set_default_size(self.COMPACT_WIDTH, self.COMPACT_HEIGHT)
        else:
            self.overlay.set_size_request(self.EXPANDED_WIDTH, self.EXPANDED_HEIGHT)
            self.set_default_size(self.EXPANDED_WIDTH, self.EXPANDED_HEIGHT)

    def set_status(self, state: str, title: str, subtitle: str = "", notify_live: bool = False):
        self._eval_js(
            f"if(window.uiSetState) window.uiSetState({json.dumps(state)}, {json.dumps(title)}, {json.dumps(subtitle)});"
        )
        self._sync_tray(state, title, subtitle, notify_live=notify_live)

    def _set_pipeline(self, mapping: dict[str, str]):
        self._eval_js(f"if(window.uiSetPipeline) window.uiSetPipeline({json.dumps(mapping)});")

    def _on_audio_level(self, level: float):
        if self.tray:
            self.tray.emit_audio_level(level)
        if self.get_visible():
            self._eval_js(f"if(window.uiSetAudioLevel) window.uiSetAudioLevel({level:.3f});")

    def on_mic_toggle(self):
        self._cancel_idle_reset()
        voice_mode = self.engine.active_voice_mode()
        prov_label = self.engine.active_provider_label()

        # Claude Code usa su modo interactivo nativo `/voice` (nunca Whisper local)
        if not self.engine.is_recording and voice_mode == "harness_interactive":
            ok, msg = self.engine.open_native_voice()
            self.set_status("success" if ok else "error", f"Voz nativa · {prov_label}", msg, notify_live=True)
            self._schedule_idle_reset(3500)
            return

        if not self.engine.is_recording:
            self._eval_js("if(window.uiShowConfirm) window.uiShowConfirm(false);")
            ok = self.engine.start_recording(on_level=self._on_audio_level)
            if ok:
                self._set_pipeline({"record": "active"})
                hint = (
                    f"Voz directa a {prov_label} · pulsa al terminar"
                    if voice_mode == "harness_audio"
                    else "Voz local (Whisper) · pulsa al terminar"
                )
                self.set_status("recording", "Grabando · 0:00", hint, notify_live=True)
                self._sync_tray("recording", "Grabando voz (0:00)", hint, short_label="0:00", notify_live=False)
                self._start_rec_timer()
            else:
                self._set_pipeline({"record": "err"})
                self.set_status("error", "Error de micrófono", "No se encontró pw-record ni arecord", notify_live=True)
                self._schedule_idle_reset()
        else:
            self._stop_rec_timer()
            if self.tray:
                self.tray.emit_audio_level(0.0)
            if voice_mode == "harness_audio":
                # Sin Whisper local: el audio va directo al harness
                self._set_pipeline({"record": "done", "transcribe": "done", "llm": "active"})
                self.set_status("thinking", f"Escuchando · {prov_label}", "Procesando tu voz directamente en el harness", notify_live=True)
            else:
                self._set_pipeline({"record": "done", "transcribe": "active"})
                self.set_status("transcribing", "Transcribiendo…", f"Whisper local ({self.engine.config.get('whisper_model', 'base')})", notify_live=True)
            threading.Thread(target=self._process_recorded_audio, daemon=True).start()

    def _start_rec_timer(self):
        self._stop_rec_timer()
        self._rec_timer_id = GLib.timeout_add(1000, self._rec_timer_tick)

    def _stop_rec_timer(self):
        if self._rec_timer_id:
            GLib.source_remove(self._rec_timer_id)
            self._rec_timer_id = 0

    def _rec_timer_tick(self) -> bool:
        if not self.engine.is_recording:
            self._rec_timer_id = 0
            return False
        sec = self.engine.recording_elapsed_seconds()
        lbl = f"{sec // 60}:{sec % 60:02d}"
        self._eval_js(
            f"if(window.uiSetState) window.uiSetState('recording', {json.dumps('Grabando · ' + lbl)}, 'Habla ahora y vuelve a pulsar para enviar');"
        )
        self._sync_tray("recording", f"Grabando voz ({lbl})", "Pulsa Record o Espacio al terminar", short_label=lbl, notify_live=False)
        return True

    def _process_recorded_audio(self):
        rec_start = time.monotonic()
        wav_path = self.engine.stop_recording()
        if not wav_path:
            self._set_pipeline({"record": "err"})
            self.set_status("cancelled", "Audio muy corto", "Habla un segundo más", notify_live=True)
            self._schedule_idle_reset()
            return

        voice_mode = self.engine.active_voice_mode()
        if voice_mode == "harness_audio":
            self._process_harness_audio_pipeline(wav_path)
            return

        # Solo Modelo Local usa Faster-Whisper
        user_text, stt_ms = self.engine.transcribe_audio(wav_path)
        if not user_text:
            self._set_pipeline({"record": "done", "transcribe": "err"})
            self.set_status("cancelled", "Sin voz detectada", "Intenta hablar más cerca del micrófono", notify_live=True)
            self._schedule_idle_reset()
            return

        steps = [
            {"name": "Captura", "status": "ok", "detail": f"Audio ({self.engine.env.get('recorder')})", "duration_ms": max(0, int((time.monotonic() - rec_start) * 1000) - stt_ms)},
            {"name": "Transcripción", "status": "ok", "detail": f"Whisper local ({self.engine.config.get('whisper_model', 'base')}) → «{user_text}»", "duration_ms": stt_ms},
        ]
        self._process_command_pipeline(user_text, source="voice", initial_steps=steps)

    def _process_harness_audio_pipeline(self, wav_path: str):
        """Envía el audio grabado directo al harness (Antigravity / Codex) sin usar Whisper local."""
        t_start = time.monotonic()
        prov_label = self.engine.active_provider_label()
        steps = [
            {"name": "Captura", "status": "ok", "detail": f"Audio directo ({self.engine.env.get('recorder')}) → {prov_label}", "duration_ms": 0},
        ]
        self._update_interaction_view("Audio de voz…", f"Escuchando en {prov_label}…", "Pensando")
        llm_res = self.engine.ask_llm_from_audio(wav_path)

        transcript = (llm_res.get("transcript") or "").strip() or "Orden por voz"
        self.last_user_text = transcript
        base_entry: dict[str, Any] = {
            "source": "voice",
            "user_text": transcript,
            "provider": llm_res["provider"],
            "provider_label": llm_res["provider_label"],
            "model": llm_res["model"],
            "voice_engine": f"{llm_res['provider']}-native-audio",
            "usage": llm_res.get("usage") or {},
            "steps": steps,
        }

        if not llm_res.get("ok"):
            steps.append({"name": f"Voz + IA ({prov_label})", "status": "err", "detail": llm_res.get("error", "Error"), "duration_ms": llm_res.get("duration_ms", 0)})
            self._set_pipeline({"record": "done", "transcribe": "done", "llm": "err"})
            self.set_status("error", f"Error en {prov_label}", llm_res.get("error", "No se pudo procesar el audio"), notify_live=True)
            self._update_interaction_view(transcript, "—", llm_res.get("error_kind", "Error"))
            self._record_and_push({**base_entry, "status": "error", "error": llm_res.get("error", ""), "duration_ms": int((time.monotonic() - t_start) * 1000)})
            self._schedule_idle_reset(4500)
            return

        command = (llm_res.get("text") or "").strip()
        steps.append({"name": f"Voz + IA ({prov_label})", "status": "ok", "detail": f"«{transcript}» · {llm_res['model']} → {command}", "duration_ms": llm_res.get("duration_ms", 0)})
        self._finalize_llm_command(transcript, command, base_entry, steps, t_start)

    def _execute_direct_command(self, label: str, command: str):
        self._cancel_idle_reset()
        self.last_user_text = label
        self.last_command = command
        self._set_pipeline({"exec": "active"})
        self.set_status("executing", "Ejecutando…", command, notify_live=True)
        self._update_interaction_view(label, command, "Ejecutando")
        res = self.engine.execute_command(command)
        steps = [{"name": "Acción rápida", "status": "ok" if res["ok"] else "err", "detail": command, "duration_ms": res["duration_ms"]}]
        if res["ok"]:
            self._set_pipeline({"exec": "done"})
            self.set_status("success", "Listo", label, notify_live=True)
            self._update_interaction_view(label, command, "Completado")
            self.engine.send_notification("No Hands PC", f"{label}\n→ {command}")
            self.engine.speak_feedback("Listo")
        else:
            self._set_pipeline({"exec": "err"})
            self.set_status("error", "Error", res["message"], notify_live=True)
            self._update_interaction_view(label, command, "Error")
        self._record_and_push({
            "source": "quick",
            "user_text": label,
            "provider": "system",
            "provider_label": "Acción rápida",
            "model": "",
            "command": command,
            "safety_status": "safe",
            "status": "success" if res["ok"] else "error",
            "exit_code": res["exit_code"],
            "stdout_preview": res["stdout"],
            "stderr_preview": res["stderr"],
            "duration_ms": res["duration_ms"],
            "steps": steps,
        })
        self._schedule_idle_reset()

    def _process_command_pipeline(self, user_text: str, source: str = "text", initial_steps: list[dict[str, Any]] | None = None):
        self._cancel_idle_reset()
        steps = list(initial_steps or [])
        t_start = time.monotonic()
        prov_label = self.engine.active_provider_label()
        self.last_user_text = user_text

        self._set_pipeline({
            "record": "done" if source == "voice" else "",
            "transcribe": "done" if source == "voice" else "",
            "llm": "active",
        })
        self._update_interaction_view(user_text, f"Consultando {prov_label}…", "Pensando")
        self.set_status("thinking", f"Pensando · {prov_label}", f"«{user_text}»", notify_live=True)

        llm_res = self.engine.ask_llm_structured(user_text)
        base_entry: dict[str, Any] = {
            "source": source,
            "user_text": user_text,
            "provider": llm_res["provider"],
            "provider_label": llm_res["provider_label"],
            "model": llm_res["model"],
            "voice_engine": f"whisper-{self.engine.config.get('whisper_model', 'base')}" if source == "voice" else "",
            "usage": llm_res.get("usage") or {},
            "steps": steps,
        }

        if not llm_res.get("ok"):
            steps.append({"name": f"IA ({prov_label})", "status": "err", "detail": llm_res.get("error", "Error"), "duration_ms": llm_res.get("duration_ms", 0)})
            self._set_pipeline({"record": "done" if source == "voice" else "", "transcribe": "done" if source == "voice" else "", "llm": "err"})
            self.set_status("error", f"Error en {prov_label}", llm_res.get("error", "Sin respuesta"), notify_live=True)
            self._update_interaction_view(user_text, "—", llm_res.get("error_kind", "Error"))
            self._record_and_push({**base_entry, "status": "error", "error": llm_res.get("error", ""), "duration_ms": int((time.monotonic() - t_start) * 1000)})
            self._schedule_idle_reset(4500)
            return

        command = (llm_res.get("text") or "").strip()
        steps.append({"name": f"IA ({prov_label})", "status": "ok", "detail": f"{llm_res['model']} → {command}", "duration_ms": llm_res.get("duration_ms", 0)})
        self._finalize_llm_command(user_text, command, base_entry, steps, t_start)

    def _finalize_llm_command(self, user_text: str, command: str, base_entry: dict[str, Any], steps: list[dict[str, Any]], t_start: float):
        if command == "CANCELAR":
            self._set_pipeline({"llm": "done", "safety": "err"})
            self.set_status("cancelled", "Orden descartada", "No corresponde a una acción segura", notify_live=True)
            self._update_interaction_view(user_text, "CANCELADO", "Descartado")
            steps.append({"name": "Seguridad", "status": "ok", "detail": "Sin acción ejecutable", "duration_ms": 0})
            self._record_and_push({**base_entry, "command": "CANCELADO", "status": "cancelled", "duration_ms": int((time.monotonic() - t_start) * 1000)})
            self._schedule_idle_reset()
            return

        self.last_command = command
        safety_status, safety_reason = self.engine.validate_command(command)
        if safety_status == "blocked":
            self._set_pipeline({"llm": "done", "safety": "err"})
            self.set_status("error", "Bloqueado", safety_reason, notify_live=True)
            self._update_interaction_view(user_text, command, "Bloqueado")
            steps.append({"name": "Seguridad", "status": "err", "detail": safety_reason, "duration_ms": 0})
            self._record_and_push({**base_entry, "command": command, "safety_status": "blocked", "safety_reason": safety_reason, "status": "blocked", "duration_ms": int((time.monotonic() - t_start) * 1000)})
            self._schedule_idle_reset(4500)
            return

        if safety_status == "needs_confirm":
            self._set_pipeline({"llm": "done", "safety": "active"})
            self.set_status("thinking", "Confirmar acción", safety_reason, notify_live=True)
            self._update_interaction_view(user_text, command, "Confirmar")
            self._pending_confirm = {**base_entry, "command": command, "safety_status": "needs_confirm", "safety_reason": safety_reason}
            if self._is_compact or not self.get_visible():
                self.set_compact_mode(False)
                self.set_visible(True)
                self.present()
            self._eval_js(f"if(window.uiShowConfirm) window.uiShowConfirm(true, {json.dumps(safety_reason)});")
            return

        steps.append({"name": "Seguridad", "status": "ok", "detail": safety_reason, "duration_ms": 0})
        self._execute_confirmed({**base_entry, "command": command, "safety_status": "safe", "safety_reason": safety_reason, "_t_start": t_start})

    def _execute_confirmed(self, entry: dict[str, Any]):
        command = entry["command"]
        user_text = entry["user_text"]
        t_start = entry.pop("_t_start", time.monotonic())
        self._set_pipeline({"record": "done" if entry.get("source") == "voice" else "", "transcribe": "done" if entry.get("source") == "voice" else "", "llm": "done", "safety": "done", "exec": "active"})
        self.set_status("executing", "Ejecutando…", command, notify_live=True)
        self._update_interaction_view(user_text, command, "Ejecutando")

        res = self.engine.execute_command(command)
        entry["steps"].append({
            "name": "Ejecución Bash",
            "status": "ok" if res["ok"] else "err",
            "detail": f"exit={res['exit_code']}" if res["exit_code"] is not None else "Iniciado en segundo plano",
            "duration_ms": res["duration_ms"],
        })

        if res["ok"]:
            self._set_pipeline({"record": "done" if entry.get("source") == "voice" else "", "transcribe": "done" if entry.get("source") == "voice" else "", "llm": "done", "safety": "done", "exec": "done"})
            echo = user_text.strip()[:18] + ("…" if len(user_text.strip()) > 18 else "")
            self.set_status("success", "Listo", command, notify_live=True)
            self._sync_tray("success", "Listo", command, short_label=echo or "Listo", notify_live=False)
            self._update_interaction_view(user_text, command, "Completado")
            self.engine.send_notification("Comando ejecutado", f"{user_text}\n→ {command}")
            self.engine.speak_feedback("Listo")
        else:
            self._set_pipeline({"llm": "done", "safety": "done", "exec": "err"})
            self.set_status("error", "Error de ejecución", res["message"], notify_live=True)
            self._update_interaction_view(user_text, command, "Error")

        entry.update({
            "status": "success" if res["ok"] else "error",
            "exit_code": res["exit_code"],
            "stdout_preview": res["stdout"],
            "stderr_preview": res["stderr"],
            "duration_ms": int((time.monotonic() - t_start) * 1000) if res["duration_ms"] == 0 else int(sum(s.get("duration_ms", 0) for s in entry["steps"])),
        })
        self._record_and_push(entry)
        self._schedule_idle_reset()
        if entry.get("provider") == "antigravity":
            threading.Thread(target=self._refresh_quota_async, daemon=True).start()

    def _record_and_push(self, entry: dict[str, Any]):
        self.engine.usage_store.record(entry)
        self._push_activity_and_usage()

    def _push_activity_and_usage(self):
        act = self.engine.usage_store.list_recent(40)
        summ = self.engine.usage_store.summarize()
        q_lbl = self._quota_label()
        self._eval_js(
            f"if(window.uiUpdateActivityAndUsage) window.uiUpdateActivityAndUsage({json.dumps(act, ensure_ascii=False)}, {json.dumps(summ, ensure_ascii=False)}, {json.dumps(q_lbl)});"
        )

    def _update_interaction_view(self, user_text: str, command: str, status_text: str):
        self._eval_js(
            f"if(window.uiUpdateInteraction) window.uiUpdateInteraction({json.dumps(user_text)}, {json.dumps(command)}, {json.dumps(status_text)});"
        )
