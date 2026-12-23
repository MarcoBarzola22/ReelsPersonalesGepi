"""Render v1 del reel RAG (9:16, sin subtitulos).

Uso:  py out/render_v1.py            -> render completo + verificacion
      py out/render_v1.py preview    -> solo vistas previas del Layout A v2
Ejecutar desde prueba-rag/. Nunca escribe fuera de out/.
"""
import json, os, re, shutil, subprocess, sys

# ---------- rutas ----------
HERE = os.path.dirname(os.path.abspath(__file__))           # .../prueba-rag/out
ROOT = os.path.dirname(HERE)                                  # .../prueba-rag
V01 = os.path.join(ROOT, "01_inicio_b1_b2.mp4.mp4")
V02 = os.path.join(ROOT, "02_voz_en_off.mp4.mp4")
V03 = os.path.join(ROOT, "03_cierre.mp4.mp4")
OBS = os.path.join(ROOT, "04_obs_crudo.mp4.mp4")
LOGO = os.path.join(ROOT, "..", "assets", "kit-logo", "kit-gepi6", "png", "gepi-horizontal-white-1200.png")
TMP, FRAMES, VERIFY = (os.path.join(HERE, d) for d in ("tmp", "frames", "verify"))
FINAL = os.path.join(HERE, "video_prueba_v1.mp4")
FONT = "C\\:/Windows/Fonts/segoeui.ttf"   # escapado para drawtext
_WINGET = os.path.expandvars(r"%LOCALAPPDATA%\Microsoft\WinGet\Packages\Gyan.FFmpeg_Microsoft.Winget.Source_8wekyb3d8bbwe\ffmpeg-9.1-full_build\bin")
FFMPEG = shutil.which("ffmpeg") or os.path.join(_WINGET, "ffmpeg.exe")
FFPROBE = shutil.which("ffprobe") or os.path.join(_WINGET, "ffprobe.exe")

# ---------- formato ----------
W, H, FPS = 1080, 1920, 30
BG = "0x141413"
ZOOM_B2 = 1.12
LUFS = -14

# ---------- audio: (archivo, in, duracion) en segundos de la fuente ----------
A01 = (V01, 0.55, 12.99)
A02 = (V02, 0.00, 13.55)
A03 = (V03, 0.30, 10.27)
PLACA = 2.0
FADE_IN_02 = 0.03

# ---------- crops OBS (fuente 1440x900): w, h, x, y ----------
PDF_FULL = (1440, 858, 0, 42)       # visor PDF sin su toolbar -> 1080x644
P47_FICHA = (956, 302, 236, 258)    # bloque 9557HPG completo (titulo, foto, specs) -> 1080x341
B_HEADER = (790, 66, 0, 0)
B_INPUT = (790, 300, 0, 600)        # evita tarjeta "Prueba Guardrail" (y<535)
C_CHAT = (790, 254, 0, 108)
C_PANEL = (648, 792, 792, 108)
D_CHAT = (790, 482, 0, 108)         # solo chat: sin panel tecnico ni input/barra
GAP = 30                            # espacio #141413 entre bloques apilados

# ---------- linea de tiempo ----------
# ("cara", clip_audio, zoom, dur) -> video sincronizado con el audio de ese clip
# ("obs", layout, src_in, src_out, dur) -> OBS reacomodado (velocidad = src/dur)
# ("placa", dur)
PIEZAS = [
    ("cara", A01, 1.0, 3.45),                     # 01 parte 1
    ("obs", "A_scroll", 3.0, 8.0, 3.10),          # "cientos de paginas" (01 orig ~4.0-7.1)
    ("cara", A01, ZOOM_B2, 6.44),                 # 01 parte 2 desde 7.10 orig, 112%
    ("obs", "B", 9.5, 23.4, 3.40),                # tipeo Makita
    ("obs", "C", 24.0, 24.5, 0.50),               # "Buscando..." (espera cortada)
    ("obs", "C", 36.9, 41.1, 4.20),               # respuesta Makita
    ("obs", "A_scroll", 50.3, 56.3, 0.40),        # busqueda en catalogo (transicion)
    ("obs", "A_p47", 56.9, 58.8, 1.90),           # pagina 47 encontrada
    ("obs", "D", 60.5, 68.6, 1.20),               # tipeo DeWalt
    ("obs", "D", 70.4, None, None),               # respuesta DeWalt: rellena hasta fin de 02
    ("cara", A03, 1.0, A03[2]),                   # cierre
    ("placa", PLACA),
]
OBS_MAX = 74.9   # desde 75.0 aparece la barra de Windows

ROTULO_OBS = "Prototipo · precios de demostración"
ROTULO_ESPERA = "espera editada"
ESPERA_DUR = 1.4


def run(args, lvl="error"):
    r = subprocess.run([FFMPEG, "-hide_banner", "-nostats", "-v", lvl, "-y", *args],
                       capture_output=True, text=True, encoding="utf-8", errors="replace")
    if r.returncode:
        sys.exit(f"ffmpeg fallo:\n{' '.join(args)}\n{r.stderr}")
    return r.stderr


def snap(t):
    return round(t * FPS)


def crop(c):
    return "crop={}:{}:{}:{}".format(*c)


def label(text, y, ranges):
    """drawtext chico y sobrio; ranges en tiempo local de la pieza."""
    if not ranges:
        return ""
    en = "+".join(f"between(t,{a:.3f},{b:.3f})" for a, b in ranges)
    return (f",drawtext=fontfile='{FONT}':text='{text}':fontsize=30:fontcolor=white@0.9"
            f":box=1:boxcolor={BG}@0.75:boxborderw=14:x=(w-tw)/2:y={y}:enable='{en}'")


def layout_graph(name):
    """Devuelve filtro de [v] (OBS ya re-temporizado) a [o] 1080x1920."""
    lz = "flags=lanczos"
    pad = f"pad={W}:{H}:(ow-iw)/2:(oh-ih)/2:color={BG}"
    if name == "A_scroll":
        return f"[v]{crop(PDF_FULL)},scale={W}:-2:{lz},{pad}[o]"
    if name == "A_p47":
        return (f"[v]split[a][b];[a]{crop(PDF_FULL)},scale={W}:-2:{lz},pad={W}:ih+{GAP}:0:0:color={BG}[t];"
                f"[b]{crop(P47_FICHA)},scale={W}:-2:{lz}[f];[t][f]vstack,{pad}[o]")
    if name == "B":
        return (f"[v]split[a][b];[a]{crop(B_HEADER)},scale={W}:-2:{lz}[h];"
                f"[b]{crop(B_INPUT)},scale={W}:-2:{lz}[i];[h][i]vstack,{pad}[o]")
    if name == "C":
        return (f"[v]split[a][b];[a]{crop(C_CHAT)},scale={W}:-2:{lz}[c];"
                f"[b]{crop(C_PANEL)},scale={W}:-2:{lz}[p];[c][p]vstack,{pad}[o]")
    if name == "D":
        return f"[v]{crop(D_CHAT)},scale={W}:-2:{lz},{pad}[o]"
    raise ValueError(name)


def plan():
    """Resuelve tiempos en frames exactos -> lista de dicts con out_start/frames."""
    out, f0 = [], 0
    clip_start = {}      # clip de audio -> frame de salida donde empieza
    t_audio = 0.0        # fin acumulado (s) de audio por clip
    for clip in (A01, A02, A03):
        clip_start[clip[0]] = snap(t_audio)
        t_audio += clip[2]
    fin_02 = snap(A01[2] + A02[2])
    for p in PIEZAS:
        if p[0] == "obs" and p[4] is None:          # rellenar hasta fin de 02
            n = fin_02 - f0
            p = ("obs", p[1], p[2], p[2] + n / FPS, n / FPS)
        dur = p[-1]
        n = snap(f0 / FPS + dur) - f0
        d = dict(kind=p[0], f0=f0, n=n)
        if p[0] == "cara":
            clip = p[1]
            d.update(src=clip[0], zoom=p[2],
                     src_in=clip[1] + (f0 - clip_start[clip[0]]) / FPS)
        elif p[0] == "obs":
            assert p[3] <= OBS_MAX, f"OBS {p[3]} pisa la barra de Windows"
            d.update(layout=p[1], src_in=p[2], src_out=p[3])
        out.append(d)
        f0 += n
    return out, f0


def render_pieza(i, d, rot_obs, rot_espera):
    dst = os.path.join(TMP, f"v{i:02d}.mp4")
    dur = d["n"] / FPS
    enc = ["-frames:v", str(d["n"]), "-an", "-c:v", "libx264", "-preset", "medium",
           "-crf", "16", "-pix_fmt", "yuv420p", "-r", str(FPS), dst]
    loc = lambda rngs: [(max(a - d["f0"] / FPS, 0), min(b - d["f0"] / FPS, dur))
                        for a, b in rngs if b > d["f0"] / FPS and a < d["f0"] / FPS + dur]
    if d["kind"] == "cara":
        z = d["zoom"]
        zw, zh = round(W * z / 2) * 2, round(H * z / 2) * 2
        vf = f"scale={zw}:{zh}:flags=lanczos,crop={W}:{H},fps={FPS},setsar=1"
        run(["-ss", f"{d['src_in']:.3f}", "-i", d["src"], "-vf", vf, *enc])
    elif d["kind"] == "obs":
        span = d["src_out"] - d["src_in"]
        speed = span / dur
        g = (f"[0:v]setpts=(PTS-STARTPTS)/{speed:.5f},fps={FPS}[v];" + layout_graph(d["layout"])
             .replace("[o]", "[l]") + f";[l]setsar=1"
             + label(ROTULO_OBS, 70, [(0, dur)])
             + label(ROTULO_ESPERA, 1810, loc(rot_espera)) + "[o]")
        run(["-ss", f"{d['src_in']:.3f}", "-t", f"{span + 0.5:.3f}", "-an", "-i", OBS,
             "-filter_complex", g, "-map", "[o]", *enc])
    else:  # placa
        g = (f"color=c={BG}:s={W}x{H}:r={FPS}:d={dur}[bg];"
             f"[0:v]scale=600:-2:flags=lanczos,format=rgba,fade=t=in:st=0:d=0.4:alpha=1[lg];"
             f"[bg][lg]overlay=(W-w)/2:(H-h)/2:format=auto,format=yuv420p[o]")
        run(["-loop", "1", "-t", f"{dur}", "-i", LOGO, "-filter_complex", g, "-map", "[o]", *enc])
    return dst


def loudnorm(clip, extra, dst):
    src, t_in, dur = clip
    base = f"atrim=0:{dur},asetpts=PTS-STARTPTS{extra}"
    meas = run(["-ss", f"{t_in}", "-i", src, "-vn", "-af",
                f"{base},loudnorm=I={LUFS}:TP=-1:LRA=11:print_format=json", "-f", "null", "-"], lvl="info")
    m = json.loads(re.search(r"\{[^{}]*\}", meas, re.S).group(0))
    run(["-ss", f"{t_in}", "-i", src, "-vn", "-af",
         f"{base},loudnorm=I={LUFS}:TP=-1:LRA=11:measured_I={m['input_i']}:measured_TP={m['input_tp']}"
         f":measured_LRA={m['input_lra']}:measured_thresh={m['input_thresh']}:offset={m['target_offset']}"
         f":linear=true,aresample=48000", "-ac", "2", "-c:a", "pcm_s16le", dst])
    return dst


def preview():
    os.makedirs(FRAMES, exist_ok=True)
    for name, t, fn in (("A_scroll", 5.0, "crop_A_scroll_v2.png"), ("A_p47", 58.0, "crop_A_p47_v2.png")):
        g = "[0:v]null[v];" + layout_graph(name)
        run(["-ss", str(t), "-i", OBS, "-filter_complex", g, "-map", "[o]", "-frames:v", "1",
             os.path.join(FRAMES, fn)])
        print("preview:", fn)


def main():
    preview()
    if sys.argv[1:] == ["preview"]:
        return
    os.makedirs(TMP, exist_ok=True)
    piezas, total_f = plan()
    # rotulo "espera editada": desde el corte de la espera, ESPERA_DUR segundos
    t_esp = next(d["f0"] for d in piezas if d.get("layout") == "C") / FPS
    rot_espera = [(t_esp, t_esp + ESPERA_DUR)]
    vids = []
    for i, d in enumerate(piezas):
        vids.append(render_pieza(i, d, None, rot_espera))
        print(f"pieza {i:02d} {d['kind']:5s} {d.get('layout', ''):8s} "
              f"out {d['f0'] / FPS:6.2f}-{(d['f0'] + d['n']) / FPS:6.2f}")
    lst = os.path.join(TMP, "lista.txt")
    with open(lst, "w", encoding="utf-8") as f:
        f.writelines(f"file '{v.replace(os.sep, '/')}'\n" for v in vids)
    run(["-f", "concat", "-safe", "0", "-i", lst, "-c", "copy", os.path.join(TMP, "video.mp4")])

    # audio: 01 + 02 (fade 30 ms) + 03 normalizados por separado + silencio de placa
    a = [loudnorm(A01, "", os.path.join(TMP, "a01.wav")),
         loudnorm(A02, f",afade=t=in:d={FADE_IN_02}", os.path.join(TMP, "a02.wav")),
         loudnorm(A03, "", os.path.join(TMP, "a03.wav"))]
    total = total_f / FPS
    run(["-i", a[0], "-i", a[1], "-i", a[2], "-filter_complex",
         f"[0][1][2]concat=n=3:v=0:a=1,apad=whole_dur={total}[a]", "-map", "[a]",
         "-c:a", "pcm_s16le", os.path.join(TMP, "audio.wav")])
    run(["-i", os.path.join(TMP, "video.mp4"), "-i", os.path.join(TMP, "audio.wav"),
         "-map", "0:v", "-map", "1:a", "-c:v", "copy", "-c:a", "aac", "-b:a", "192k",
         "-ar", "48000", "-ac", "2", "-t", f"{total}", "-movflags", "+faststart", FINAL])

    # verificacion: 6 capturas
    os.makedirs(VERIFY, exist_ok=True)
    def mid(pred):
        d = next(d for d in piezas if pred(d))
        return (d["f0"] + d["n"] * 0.6) / FPS
    caps = {"1_inicio": 1.0,
            "2_scroll_catalogo": mid(lambda d: d.get("layout") == "A_scroll"),
            "3_respuesta_makita": mid(lambda d: d.get("layout") == "C" and d["n"] > FPS),
            "4_pagina47": mid(lambda d: d.get("layout") == "A_p47"),
            "5_respuesta_dewalt": mid(lambda d: d.get("layout") == "D" and d["src_in"] >= 70),
            "6_placa_final": total - 0.4}
    for k, t in caps.items():
        run(["-ss", f"{t:.3f}", "-i", FINAL, "-frames:v", "1", os.path.join(VERIFY, f"{k}.png")])
        print(f"captura {k} @ {t:.2f}s")
    print(subprocess.run([FFPROBE, "-v", "error", "-show_entries",
                          "format=duration:stream=codec_name,width,height,r_frame_rate,avg_frame_rate,pix_fmt,sample_rate,channels,nb_frames",
                          "-of", "compact", FINAL], capture_output=True, text=True).stdout)


if __name__ == "__main__":
    main()
