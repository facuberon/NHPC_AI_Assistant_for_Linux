"""Almacén local liviano de actividad e indicadores de consumo (sin guardar audio)."""

from __future__ import annotations

import json
import os
import threading
import time
import uuid
from datetime import datetime, timedelta
from pathlib import Path
from typing import Any

ACTIVITY_DIR = Path.home() / ".local" / "share" / "nohandspc"
ACTIVITY_PATH = ACTIVITY_DIR / "activity.json"
MAX_ENTRIES = 120


class UsageStore:
    def __init__(self, path: Path = ACTIVITY_PATH):
        self.path = path
        self._lock = threading.Lock()
        self._entries: list[dict[str, Any]] = []
        self._load()

    def _load(self) -> None:
        if not self.path.exists():
            return
        try:
            data = json.loads(self.path.read_text(encoding="utf-8"))
            if isinstance(data, list):
                self._entries = data[-MAX_ENTRIES:]
        except Exception:
            self._entries = []

    def _save_unlocked(self) -> None:
        try:
            self.path.parent.mkdir(parents=True, exist_ok=True)
            tmp = self.path.with_suffix(".tmp")
            tmp.write_text(
                json.dumps(self._entries[-MAX_ENTRIES:], ensure_ascii=False, indent=2),
                encoding="utf-8",
            )
            os.chmod(tmp, 0o600)
            os.replace(tmp, self.path)
        except Exception as e:
            print(f"Aviso guardando actividad en {self.path}: {e}")

    def record(self, entry: dict[str, Any]) -> dict[str, Any]:
        now = datetime.now()
        clean = {
            "id": entry.get("id") or uuid.uuid4().hex[:10],
            "timestamp": entry.get("timestamp") or now.isoformat(timespec="seconds"),
            "epoch": entry.get("epoch") or time.time(),
            "time_str": now.strftime("%H:%M:%S"),
            "source": entry.get("source", "text"),
            "user_text": entry.get("user_text", ""),
            "provider": entry.get("provider", "local"),
            "provider_label": entry.get("provider_label", "Local"),
            "model": entry.get("model", ""),
            "voice_engine": entry.get("voice_engine", ""),
            "command": entry.get("command", ""),
            "safety_status": entry.get("safety_status", ""),
            "safety_reason": entry.get("safety_reason", ""),
            "status": entry.get("status", "success"),
            "exit_code": entry.get("exit_code"),
            "stdout_preview": (entry.get("stdout_preview") or "")[:400],
            "stderr_preview": (entry.get("stderr_preview") or "")[:400],
            "duration_ms": int(entry.get("duration_ms") or 0),
            "usage": entry.get("usage") or {},
            "steps": entry.get("steps") or [],
            "error": entry.get("error", ""),
        }
        with self._lock:
            self._entries.append(clean)
            if len(self._entries) > MAX_ENTRIES:
                self._entries = self._entries[-MAX_ENTRIES:]
            self._save_unlocked()
        return clean

    def list_recent(self, limit: int = 40) -> list[dict[str, Any]]:
        with self._lock:
            return list(reversed(self._entries[-limit:]))

    def clear(self) -> None:
        with self._lock:
            self._entries = []
            self._save_unlocked()

    def summarize(self) -> dict[str, Any]:
        with self._lock:
            entries = list(self._entries)

        now = datetime.now()
        today_start = now.replace(hour=0, minute=0, second=0, microsecond=0).timestamp()
        week_start = (now - timedelta(days=7)).timestamp()
        month_start = (now - timedelta(days=30)).timestamp()

        def _bucket() -> dict[str, Any]:
            return {
                "requests": 0,
                "success": 0,
                "input_tokens": 0,
                "output_tokens": 0,
                "total_tokens": 0,
                "cost_usd": 0.0,
                "has_token_data": False,
                "has_cost_data": False,
                "avg_ms": 0,
                "_ms_sum": 0,
            }

        def _add(bucket: dict[str, Any], e: dict[str, Any]) -> None:
            bucket["requests"] += 1
            if e.get("status") == "success":
                bucket["success"] += 1
            dur = int(e.get("duration_ms") or 0)
            if dur > 0:
                bucket["_ms_sum"] += dur
            usage = e.get("usage") or {}
            inp = usage.get("input_tokens")
            out = usage.get("output_tokens")
            tot = usage.get("total_tokens")
            cost = usage.get("cost_usd")
            if isinstance(inp, (int, float)):
                bucket["input_tokens"] += int(inp)
                bucket["has_token_data"] = True
            if isinstance(out, (int, float)):
                bucket["output_tokens"] += int(out)
                bucket["has_token_data"] = True
            if isinstance(tot, (int, float)):
                bucket["total_tokens"] += int(tot)
                bucket["has_token_data"] = True
            elif isinstance(inp, (int, float)) or isinstance(out, (int, float)):
                bucket["total_tokens"] += int(inp or 0) + int(out or 0)
            if isinstance(cost, (int, float)) and cost >= 0:
                bucket["cost_usd"] += float(cost)
                bucket["has_cost_data"] = True

        today = _bucket()
        week = _bucket()
        month = _bucket()
        total = _bucket()
        by_provider: dict[str, dict[str, Any]] = {}

        for e in entries:
            ts = float(e.get("epoch") or 0)
            if e.get("source") == "quick":
                # Las acciones rápidas no consumen tokens/cuota del LLM
                continue
            _add(total, e)
            if ts >= month_start:
                _add(month, e)
            if ts >= week_start:
                _add(week, e)
            if ts >= today_start:
                _add(today, e)

            prov = e.get("provider", "local")
            if prov not in by_provider:
                by_provider[prov] = _bucket()
                by_provider[prov]["label"] = e.get("provider_label", prov)
            _add(by_provider[prov], e)

        for b in [today, week, month, total, *by_provider.values()]:
            b["avg_ms"] = round(b["_ms_sum"] / b["requests"]) if b["requests"] else 0
            b["cost_usd"] = round(b["cost_usd"], 6)
            b.pop("_ms_sum", None)

        return {
            "today": today,
            "week": week,
            "month": month,
            "total": total,
            "by_provider": by_provider,
            "recent_count": len(entries),
        }

    def compact_label(self, active_provider: str | None = None) -> str:
        s = self.summarize()
        today = s["today"]
        reqs = today["requests"]
        if reqs == 0:
            return "Hoy: sin consultas"
        if active_provider == "local":
            return f"Hoy: {reqs} {'orden' if reqs == 1 else 'órdenes'} · Local ($0)"
        if today["has_token_data"]:
            tok = today["total_tokens"]
            tok_s = f"{tok / 1000:.1f}k" if tok >= 1000 else str(tok)
            if today["has_cost_data"] and today["cost_usd"] > 0:
                return f"Hoy: {reqs} · {tok_s} tok · ${today['cost_usd']:.4f}"
            return f"Hoy: {reqs} · {tok_s} tok"
        return f"Hoy: {reqs} {'orden' if reqs == 1 else 'órdenes'}"
