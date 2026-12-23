"""v3 · escribe out/reel-v2/src/timeline.json (fuente única de verdad para Remotion y preparar_v2.py).

Tiempos de salida en segundos. obs = grabación Playwright nativa 1080x1920 (tiempos de public/obs_eventos.json);
pdf = OBS horizontal viejo (solo scroll del catálogo y pág. 47). cam = [t, cx, cy, w] en píxeles de la fuente.
Tiempos de palabras de referencia (palabras_estimadas_v2.json): "precio" 16.50, "stock," 18.28,
"comprobarlo." 19.83, "DeWalt," 23.59, "dice." 24.80, "escribinos" 33.78.
"""
import json, os

OUT = os.path.dirname(os.path.abspath(__file__))
DST = os.path.join(OUT, "reel-v2", "src", "timeline.json")
tl = json.load(open(DST, encoding="utf-8"))

tl["_doc"] = "v3 generado por out/timeline_v3.py: editá ese script y volvé a correrlo en vez de tocar este JSON."
tl["out_name"] = "video_prueba_v3.mp4"
tl["total"] = 39.6
tl["media"] = {"v01": "v01.mp4", "v03": "v03.mp4", "obs": "obs.mp4", "pdf": "obs_pdf_horizontal.mp4",
               "logo": "gepi-horizontal-white.svg", "isotipo": "gepi-simbolo-white.svg"}
tl["sizes"] = {"obs": [1080, 1920], "pdf": [1440, 900]}
tl["rects"] = {"obs": {"x": 0, "y": 0, "w": 1080, "h": 1920},
               "pdf": {"x": 0, "y": 42, "w": 1440, "h": 858, "_doc": "visor PDF sin su barra"}}
for k in ("obs_size", "viewport", "pdf_rect"):
    tl.pop(k, None)

# pantalla dividida invertida: cara arriba (sube face_lift px), PDF abajo, línea ámbar en line_y
tl["split"] = {"from": 3.05, "to": 6.55, "in_dur": 0.5, "out_dur": 0.45, "obs_in": 0.8, "obs_out": 10.1,
               "line_y": 1000, "line_h": 3, "panel_h": 644, "face_lift": 60, "caption_top": 1030}

tl["demo"] = {"from": 12.70, "to": 26.55, "label_prototipo": [12.85, 26.40], "isotipo_px": 48, "isotipo_op": 0.6}

APP = 1080  # alto de tarjeta app
DW = {"card_h": 440, "cam": [540, 1214, 1080]}  # filas 944-1484: pregunta + respuesta DeWalt, sin LATENCIA/FUENTES
b = lambda id, f, t, i, o, cam, **kw: dict(id=id, src=kw.pop("src", "obs"), **{"from": f, "to": t}, obs_in=i, obs_out=o, cam=cam, **kw)
tl["beats"] = [
    b("idle_mk", 12.70, 13.80, 0.70, 1.80, [[12.70, 540, 892, 1080]]),
    b("pegado_mk", 13.80, 14.60, 2.00, 2.80, [[13.80, 540, 892, 1080]]),
    b("consulta_mk", 14.60, 15.10, 2.80, 4.90, [[14.60, 540, 892, 1080]], espera=[14.60, 16.00]),
    b("resp_mk", 15.10, 15.90, 5.03, 5.83, [[15.10, 540, 892, 1080]]),
    b("scroll_ps", 15.90, 16.60, 9.02, 10.12, [[15.90, 540, 892, 1080], [15.95, 540, 700, 1080]]),
    b("quieto_ps", 16.60, 18.85, 10.12, 12.37, [[16.60, 540, 700, 1080], [16.65, 540, 640, 1000]],
      hl=[dict(**{"from": 16.65, "to": 17.95}, x=72, y=713, w=936, h=197, _doc="PRECIO FINAL"),
          dict(**{"from": 18.10, "to": 18.85}, x=598, y=280, w=410, h=80, _doc="EN STOCK")]),
    b("scroll_cita", 18.85, 19.40, 13.62, 14.72, [[18.85, 540, 640, 1000], [18.90, 540, 860, 1000]]),
    b("quieto_cita", 19.40, 20.00, 14.72, 15.32, [[19.40, 540, 860, 1000]],
      hl=[dict(**{"from": 19.42, "to": 20.00}, x=812, y=912, w=196, h=80, _doc="PÁG. 47")]),
    b("pdf_p47", 20.00, 21.00, 66.8, 67.8, [[20.00, 714, 453, 956], [21.00, 714, 453, 820]], src="pdf", card_h=760,
      hl=[dict(**{"from": 20.25, "to": 21.00}, x=704, y=293, w=112, h=33, _doc="título 9557HPG en el PDF")]),
    b("pegado_dw", 21.00, 22.70, 19.12, 19.90, [[21.00, *DW["cam"]]], card_h=DW["card_h"]),
    b("consulta_dw", 22.70, 23.90, 19.92, 21.10, [[22.70, *DW["cam"]]], card_h=DW["card_h"]),
    b("resp_dw", 23.90, 26.55, 21.11, 23.76, [[23.90, *DW["cam"]]], card_h=DW["card_h"]),
]
for x in tl["beats"]:
    assert x["to"] > x["from"] and x["obs_out"] > x["obs_in"], x["id"]
    assert all(x["from"] <= k[0] <= x["to"] for k in x["cam"]), x["id"]
tl["rechazo"] = {"at": 24.75, "badge": "Sin respaldo · No inventa"}

tl["face03"] = {"from": 26.40, "to": 37.05, "src_in": 0.30, "in_dur": 0.5, "out_from": 36.55, "out_scale": 0.96}
tl["cta"] = {"from": 33.70, "to": 36.50, "y": 1180, "text": "Escribinos por privado"}
tl["plate"] = {"from": 36.55, "to": 39.6, "logo_w": 600, "logo_in": 37.10}

tl["sfx"] = [{"t": t, "kind": k} for t, k in [
    (3.00, "whoosh"), (6.08, "whoosh"), (12.62, "whoosh"),
    (14.55, "click"), (16.65, "pop"), (18.10, "pop"), (19.42, "pop"),
    (19.92, "whoosh"), (20.95, "whoosh"), (22.65, "click"), (24.75, "rechazo"),
    (26.32, "whoosh"), (33.72, "chime"), (37.20, "pop")]]

json.dump(tl, open(DST, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
print("timeline v3 ->", DST, f"({len(tl['beats'])} tramos, {tl['total']} s)")
