"""v4 (final) · parte del timeline v3 y suma: diagrama RAG -> WhatsApp, CTA en pastilla, SFX +3.5 dB y música.

  py out/timeline_v4.py   (corre timeline_v3.py y luego aplica estos cambios sobre timeline.json)
Palabras de referencia: "este motor" 28.84, "WhatsApp" 29.40, "escribinos" 33.78 (CTA entra 33.70).
"""
import json, os, runpy

OUT = os.path.dirname(os.path.abspath(__file__))
runpy.run_path(os.path.join(OUT, "timeline_v3.py"))
DST = os.path.join(OUT, "reel-v2", "src", "timeline.json")
tl = json.load(open(DST, encoding="utf-8"))

tl["_doc"] = "v4 final generado por out/timeline_v4.py (sobre timeline_v3.py): editá esos scripts, no este JSON."
tl["out_name"] = "video_final_gepi.mp4"
tl["card"]["x"] = (tl["width"] - tl["card"]["w"]) // 2  # demo centrada en el lienzo (100 px a cada lado)
# diagrama en la franja del pecho, por encima de los subtítulos (que terminan en y=1500)
tl["whatsapp"] = {"from": 28.75, "to": 33.20, "y": 1150, "b_at": 29.35,
                  "a": "Motor RAG", "b": "WhatsApp", "label": "Mismo motor · desde el celular"}
tl["cta"]["text"] = "Escribinos por privado"
assert tl["whatsapp"]["to"] < tl["cta"]["from"], "el diagrama debe salir antes del CTA"
tl["sfx"] += [{"t": 28.70, "kind": "whoosh"}, {"t": 29.35, "kind": "pop"}]
tl["sfx"].sort(key=lambda e: e["t"])
tl.pop("musica", None)  # sin música: solo voz + SFX

json.dump(tl, open(DST, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
print("timeline v4 ->", DST)
