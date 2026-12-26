#!/usr/bin/env python3
"""Worker persistente de Faster-Whisper para entornos donde el Python del sistema es más nuevo que los wheels (ej. Python 3.15)."""

from __future__ import annotations

import json
import os
import sys
import time
import wave

import numpy as np
from faster_whisper import WhisperModel


def main() -> int:
    model = None
    loaded_name = ""

    # Aviso de arranque listo
    sys.stdout.write(json.dumps({"ready": True}) + "\n")
    sys.stdout.flush()

    for line in sys.stdin:
        line = line.strip()
        if not line:
            continue
        t0 = time.monotonic()
        try:
            req = json.loads(line)
            if req.get("cmd") == "quit":
                return 0
            wav_path = req.get("wav", "")
            model_name = req.get("model", "base") or "base"
            lang = req.get("language", "es")
            if not wav_path or not os.path.exists(wav_path):
                resp = {"ok": False, "text": "", "error": "WAV no encontrado", "ms": 0}
            else:
                if model is None or loaded_name != model_name:
                    model = WhisperModel(model_name, device="cpu", compute_type="int8")
                    loaded_name = model_name
                with wave.open(wav_path, "rb") as wf:
                    frames = wf.readframes(wf.getnframes())
                    audio_np = np.frombuffer(frames, dtype=np.int16).astype(np.float32) / 32768.0
                if len(audio_np) == 0:
                    resp = {"ok": True, "text": "", "ms": int((time.monotonic() - t0) * 1000)}
                else:
                    segments, _info = model.transcribe(
                        audio_np,
                        language=lang if lang and lang != "auto" else None,
                        beam_size=1,
                    )
                    text = " ".join(s.text for s in segments).strip()
                    resp = {"ok": True, "text": text, "ms": int((time.monotonic() - t0) * 1000)}
        except Exception as e:
            resp = {"ok": False, "text": "", "error": str(e)[:200], "ms": int((time.monotonic() - t0) * 1000)}
        sys.stdout.write(json.dumps(resp, ensure_ascii=False) + "\n")
        sys.stdout.flush()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
