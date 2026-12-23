"""Transcribe 01/02/03 con timestamps por palabra -> out/transcripcion.json + resumen en consola."""
import json, os, sys
from faster_whisper import WhisperModel

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CLIPS = ["01_inicio_b1_b2.mp4.mp4", "02_voz_en_off.mp4.mp4", "03_cierre.mp4.mp4"]
model = WhisperModel(sys.argv[1] if len(sys.argv) > 1 else "medium", device="cpu", compute_type="int8")
out = {}
for c in CLIPS:
    segs, _ = model.transcribe(os.path.join(ROOT, c), language="es", word_timestamps=True,
                               vad_filter=False, beam_size=5)
    words = [dict(w=w.word.strip(), s=round(w.start, 2), e=round(w.end, 2), p=round(w.probability, 2))
             for s in segs for w in s.words]
    out[c] = words
    print(f"\n== {c}")
    print(" ".join(f"[{w['s']:.2f}]{w['w']}" for w in words))
with open(os.path.join(ROOT, "out", "transcripcion.json"), "w", encoding="utf-8") as f:
    json.dump(out, f, ensure_ascii=False, indent=1)
