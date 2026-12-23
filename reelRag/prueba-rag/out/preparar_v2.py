"""v2 · audio y subtítulos (solo stdlib + ffmpeg). Lee out/reel-v2/src/timeline.json.

  py out/preparar_v2.py            -> captions.json + SFX + mezcla (out/tmp_v2/mezcla.wav)
  py out/preparar_v2.py mux        -> une out/tmp_v2/video_mudo.mp4 + mezcla -> out/video_prueba_v2.mp4

Subtítulos: sin whisper. Cada frase del guion se asigna a un tramo de habla (detectado con
silencedetect) y las palabras se reparten en proporción a su largo. shortcut: es una estimación,
pasar a timestamps de faster-whisper cuando la red permita instalarlo.
"""
import array, json, math, os, random, re, shutil, subprocess, sys, wave

OUT = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(OUT)
TL_PATH = os.path.join(OUT, "reel-v2", "src", "timeline.json")
TMP, SFX = os.path.join(OUT, "tmp_v2"), os.path.join(OUT, "sfx")
_WINGET = os.path.expandvars(r"%LOCALAPPDATA%\Microsoft\WinGet\Packages\Gyan.FFmpeg_Microsoft.Winget.Source_8wekyb3d8bbwe\ffmpeg-9.1-full_build\bin")
FFMPEG = shutil.which("ffmpeg") or os.path.join(_WINGET, "ffmpeg.exe")
SR = 48000
LUFS = -14

# ---------- guion -> tramos de habla (tiempos de la fuente; pausas medidas a -30 dB) ----------
GUION = {
    "v01": [((0.76, 2.26), "¿Tu cliente te pide precio por WhatsApp?"),
            ((2.76, 6.64), "Si tu vendedor busca | en un catálogo | de cientos de páginas, | esa venta se cae."),
            ((7.12, 10.36), "Cruzar catálogo, IVA y stock a mano lleva tiempo."),
            ((10.50, 13.33), "Y una inteligencia artificial que adivina precios no sirve.")],
    "v02": [((0.10, 4.87), "Mirá esta demo. Escribís lo que pide el cliente y aparece el precio con IVA,"),
            ((5.30, 7.52), "el stock, | y la página del catálogo | para comprobarlo."),
            ((8.12, 11.10), "Y si preguntás por algo que no está cargado, como este DeWalt,"),
            ((11.64, 12.25), "te lo dice."),
            ((12.44, 13.40), "No inventa un precio.")],
    "v03": [((0.52, 1.77), "Hoy lo ves desde mostrador,"),
            ((1.92, 3.69), "y podemos conectar este mismo motor a WhatsApp"),
            ((3.99, 5.73), "para que consultes desde tu celular."),
            ((6.30, 10.35), "Si manejás catálogos largos, escribinos al privado y lo vemos aplicado a tu negocio.")],
}
# pausas internas dentro de cada tramo (no se reparten palabras ahí)
PAUSAS = {"v01": [(7.52, 7.80), (8.27, 8.43)], "v02": [(4.15, 4.31), (4.55, 4.68), (8.95, 9.09)], "v03": []}


def ff(args, lvl="error"):
    r = subprocess.run([FFMPEG, "-hide_banner", "-nostats", "-v", lvl, "-y", *args],
                       capture_output=True, text=True, encoding="utf-8", errors="replace")
    if r.returncode:
        sys.exit(f"ffmpeg falló: {' '.join(args)}\n{r.stderr}")
    return r.stderr


# ---------- subtítulos ----------
def palabras_con_tiempo(clip, tl):
    a = tl["audio"][clip]
    out = []
    for (t0, t1), texto in GUION[clip]:
        habla = [(t0, t1)]
        for p0, p1 in PAUSAS[clip]:  # restar pausas internas
            habla = [seg for s, e in habla for seg in ((s, min(e, p0)), (max(s, p1), e)) if seg[1] - seg[0] > 0.01] \
                if any(s < p0 < e for s, e in habla) else habla
        total = sum(e - s for s, e in habla)
        ws = texto.split()
        marcas = {i - k for k, i in enumerate(j for j, w in enumerate(ws) if w == "|")}  # índice de la palabra que abre grupo
        ws = [w for w in ws if w != "|"]
        pesos = [len(w) + 1 for w in ws]
        acc, W = 0.0, sum(pesos)

        def mapear(f):  # fracción de habla -> tiempo de la fuente
            x = f * total
            for s, e in habla:
                if x <= e - s:
                    return s + x
                x -= e - s
            return habla[-1][1]
        for w, p in zip(ws, pesos):
            s, e = mapear(acc / W), mapear((acc + p - 1) / W)
            acc += p
            out.append(dict(w=w, s=round(a["at"] + s - a["src_in"], 3), e=round(a["at"] + e - a["src_in"], 3), src=round(s, 2)))
        for i in marcas:  # "|" del guion: corte manual de subtítulo antes de esa palabra
            out[len(out) - len(ws) + i - 1]["corte"] = True
        out[-1]["corte"] = True  # fin de tramo de habla: el subtítulo no lo cruza
    return out


DEBILES = {"de", "en", "un", "una", "el", "la", "y", "a", "que", "por", "con", "del", "lo", "tu", "te", "si", "para", "al", "este"}


def agrupar(ws):
    grupos, g = [], []
    for w in ws:
        g.append(w)
        fin = w["w"][-1] in ".?!" or w.get("corte")
        coma = w["w"][-1] in ","
        if fin or (coma and len(g) >= 3):
            grupos.append(g); g = []
        elif len(g) == 5:
            # no cerrar en palabra débil ("cientos de / páginas"): pasarla al grupo siguiente
            k = 5
            while k > 3 and g[k - 1]["w"].lower() in DEBILES:
                k -= 1
            grupos.append(g[:k]); g = g[k:]
    if g:
        grupos.append(g)
    # evitar grupos de 1-2 palabras sueltas: tomar del grupo anterior si no cruza fin de frase
    for i in range(1, len(grupos)):
        prev, cur = grupos[i - 1], grupos[i]
        while len(cur) < 3 and len(prev) > 3 and prev[-1]["w"][-1] not in ".?!,":
            cur.insert(0, prev.pop())
    return grupos


def subtitulos(tl):
    caps, palabras = [], {}
    for clip in ("v01", "v02", "v03"):
        ws = palabras_con_tiempo(clip, tl)
        palabras[clip] = ws
        for g in agrupar(ws):
            caps.append(dict(t0=g[0]["s"], t1=g[-1]["e"], text=" ".join(x["w"] for x in g)))
    for a, b in zip(caps, caps[1:]):  # sostener hasta el siguiente si el hueco es chico
        if b["t0"] - a["t1"] < 0.45:
            a["t1"] = round(b["t0"] - 0.03, 3)
    for c in caps:
        c["t1"] = round(max(c["t1"], c["t0"] + 0.6), 3)
    with open(os.path.join(OUT, "reel-v2", "src", "captions.json"), "w", encoding="utf-8") as f:
        json.dump(caps, f, ensure_ascii=False, indent=1)
    with open(os.path.join(OUT, "palabras_estimadas_v2.json"), "w", encoding="utf-8") as f:
        json.dump(palabras, f, ensure_ascii=False, indent=1)
    return caps, palabras


# ---------- SFX (síntesis, mono 48 kHz) ----------
def db(x):
    return 10 ** (x / 20)


def escribir(nombre, muestras, pico_db):
    m = max(1e-9, max(abs(s) for s in muestras))
    g = db(pico_db) / m
    data = array.array("h", (int(max(-1, min(1, s * g)) * 32767) for s in muestras))
    path = os.path.join(SFX, nombre)
    with wave.open(path, "wb") as w:
        w.setnchannels(1); w.setsampwidth(2); w.setframerate(SR); w.writeframes(data.tobytes())
    return path


def lowpass(x, fc_fn):
    y, prev = [], 0.0
    for i, s in enumerate(x):
        a = 1 - math.exp(-2 * math.pi * fc_fn(i) / SR)
        prev += a * (s - prev)
        y.append(prev)
    return y


def tick(rng, n=int(0.007 * SR)):
    noise = [rng.uniform(-1, 1) for _ in range(n)]
    hp = [noise[i] - noise[i - 1] if i else 0 for i in range(n)]  # brillo de tecla
    return [s * math.exp(-i / (0.0015 * SR)) for i, s in enumerate(hp)]


def sfx_typing(dur, seed):
    rng = random.Random(seed)
    buf = [0.0] * int((dur + 0.05) * SR)
    t = 0.02
    while t < dur:
        k = tick(rng)
        amp = rng.uniform(0.55, 1.0)
        i0 = int(t * SR)
        for j, s in enumerate(k):
            if i0 + j < len(buf):
                buf[i0 + j] += s * amp
        t += rng.uniform(0.045, 0.085)  # tecleo acelerado
    return buf


def sfx_click():
    rng = random.Random(7)
    n = int(0.03 * SR)
    return [(0.7 * math.sin(2 * math.pi * 1700 * i / SR) + 0.3 * rng.uniform(-1, 1)) * math.exp(-i / (0.004 * SR))
            for i in range(n)]


def sfx_whoosh(dur=0.42):
    rng = random.Random(3)
    n = int(dur * SR)
    noise = [rng.uniform(-1, 1) for _ in range(n)]
    sweep = lambda i: 350 + 2200 * math.sin(math.pi * i / n) ** 2
    y = lowpass(noise, sweep)
    return [s * math.sin(math.pi * min(1, i / (0.6 * n))) ** 2 * (1 if i < 0.6 * n else math.cos(0.5 * math.pi * (i - 0.6 * n) / (0.4 * n)) ** 2)
            for i, s in enumerate(y)]


def sfx_pop():
    n, ph, out = int(0.07 * SR), 0.0, []
    for i in range(n):
        f = 620 + 380 * math.exp(-i / (0.012 * SR))
        ph += 2 * math.pi * f / SR
        out.append(math.sin(ph) * min(1, i / (0.002 * SR)) * math.exp(-i / (0.018 * SR)))
    return out


def sfx_rechazo():
    # aviso grave y seco: dos golpes cortos descendentes (196 -> 147 Hz) con algo de 2º armónico
    out = []
    for f0, dur in ((196, 0.085), (147, 0.12)):
        n = int(dur * SR)
        out += [(math.sin(2 * math.pi * f0 * i / SR) + 0.35 * math.sin(4 * math.pi * f0 * i / SR))
                * min(1, i / (0.003 * SR)) * math.exp(-i / (0.035 * SR)) for i in range(n)]
        out += [0.0] * int(0.025 * SR)
    return out


def sfx_chime():
    n = int(0.6 * SR)
    return [(math.sin(2 * math.pi * 1046.5 * i / SR) + 0.45 * math.sin(2 * math.pi * 1568 * i / SR))
            * min(1, i / (0.004 * SR)) * math.exp(-i / (0.16 * SR)) for i in range(n)]


# niveles pico en dBFS: audibles en celular sin tapar la voz (-14 LUFS, picos ~-1 dBFS)
NIVEL = {"typing": -16.5, "click": -12.5, "whoosh": -14.5, "pop": -12, "rechazo": -12.5, "chime": -15}  # v4: +3.5 dB


def generar_sfx(tl):
    os.makedirs(SFX, exist_ok=True)
    base = {"click": escribir("click.wav", sfx_click(), NIVEL["click"]),
            "whoosh": escribir("whoosh.wav", sfx_whoosh(), NIVEL["whoosh"]),
            "pop": escribir("pop.wav", sfx_pop(), NIVEL["pop"]),
            "rechazo": escribir("rechazo.wav", sfx_rechazo(), NIVEL["rechazo"]),
            "chime": escribir("chime.wav", sfx_chime(), NIVEL["chime"])}
    eventos = []
    for i, ev in enumerate(tl["sfx"]):
        if ev["kind"] == "typing":
            p = escribir(f"typing_{i:02d}.wav", sfx_typing(ev["dur"], seed=i), NIVEL["typing"])
        else:
            p = base[ev["kind"]]
        eventos.append((ev["t"], p))
    return eventos


# ---------- cama musical (si no hay out/sfx/musica_fondo.mp3) ----------
def musica_sintetizada(dur, path):
    """Pulso electrónico minimalista con cuerpo en medios-bajos (audible en parlante de celular).
    Pad La menor add9 + pluck de acorde en corcheas a 100 bpm (filtrado) + bajo con armónicos. Sin melodía."""
    n = int(dur * SR)
    bpm = 100
    corchea = 60 / bpm / 2
    pad_notas = [(220.0, 0.5), (261.63, 0.35), (329.63, 0.35), (493.88, 0.15)]
    pluck_notas = [220.0, 329.63, 440.0]
    bajo_f = [110.0, 110.0, 87.31, 98.0]  # A A F G, un compás cada uno (cambio lento, no melodía)
    compas = 60 / bpm * 4
    L, R = array.array("f", bytes(4 * n)), array.array("f", bytes(4 * n))
    lp = 0.0
    for i in range(n):
        t = i / SR
        lfo = 0.8 + 0.2 * math.sin(2 * math.pi * t / 6.0)
        pad = sum(a * math.sin(2 * math.pi * f * t + 0.3 * math.sin(2 * math.pi * 0.2 * t)) for f, a in pad_notas)
        tc = t % corchea
        acento = 1.0 if int(t / corchea) % 2 == 0 else 0.6
        env = math.exp(-tc / 0.07) * min(1, tc / 0.003)
        pl = sum(math.sin(2 * math.pi * f * tc) + 0.4 * math.sin(4 * math.pi * f * tc) for f in pluck_notas) * env * acento
        lp += 0.18 * (pl - lp)  # filtro suave: pluck redondo, sin brillo
        fb = bajo_f[int(t / compas) % len(bajo_f)]
        tb = t % (60 / bpm)
        envb = math.exp(-tb / 0.25) * min(1, tb / 0.005)
        bajo = (math.sin(2 * math.pi * fb * tb) + 0.5 * math.sin(4 * math.pi * fb * tb) + 0.25 * math.sin(6 * math.pi * fb * tb)) * envb
        pan = 0.15 * math.sin(2 * math.pi * t / 9.0)
        base = 0.25 * pad * lfo + 0.55 * bajo
        L[i] = base + 0.9 * lp * (1 - pan)
        R[i] = base + 0.9 * lp * (1 + pan)
    m = max(max(map(abs, L)), max(map(abs, R)))
    data = array.array("h", (int(x / m * 32000) for pair in zip(L, R) for x in pair))
    with wave.open(path, "wb") as w:
        w.setnchannels(2); w.setsampwidth(2); w.setframerate(SR); w.writeframes(data.tobytes())
    return path


def musica(tl):
    mu = tl.get("musica")
    if not mu:
        return None
    src = os.path.join(OUT, mu["archivo"])
    if not os.path.exists(src):
        src = musica_sintetizada(tl["total"], os.path.join(SFX, "musica_sintetizada.wav"))
        print("música: sintetizada ->", src)
    else:
        print("música: usando", src)
    return src


# ---------- voz ----------
def voz(tl, clip):
    a = tl["audio"][clip]
    src = os.path.join(ROOT, a["file"])
    dur = a["src_out"] - a["src_in"]
    fades = f",afade=t=in:d={a['fade_in']}" if a["fade_in"] else ""
    fades += f",afade=t=out:st={dur - a['fade_out']:.3f}:d={a['fade_out']}" if a["fade_out"] else ""
    base = f"atrim=0:{dur:.3f},asetpts=PTS-STARTPTS{fades}"
    meas = ff(["-ss", str(a["src_in"]), "-i", src, "-vn", "-af",
               f"{base},loudnorm=I={LUFS}:TP=-1:LRA=11:print_format=json", "-f", "null", "-"], lvl="info")
    m = json.loads(re.search(r"\{[^{}]*\}", meas, re.S).group(0))
    dst = os.path.join(TMP, f"voz_{clip}.wav")
    ff(["-ss", str(a["src_in"]), "-i", src, "-vn", "-af",
        f"{base},loudnorm=I={LUFS}:TP=-1:LRA=11:measured_I={m['input_i']}:measured_TP={m['input_tp']}"
        f":measured_LRA={m['input_lra']}:measured_thresh={m['input_thresh']}:offset={m['target_offset']}"
        f":linear=true,aresample={SR}", "-ac", "2", "-c:a", "pcm_s16le", dst])
    return a["at"], dst


def mezclar(tl, eventos):
    voces = [voz(tl, c) for c in ("v01", "v02", "v03")]
    pistas = voces + eventos
    T = tl["total"]
    args, chains = [], []
    for i, (t, p) in enumerate(pistas):
        args += ["-i", p]
        ms = int(round(t * 1000))
        chains.append(f"[{i}:a]aformat=sample_rates={SR}:channel_layouts=stereo,adelay={ms}|{ms},apad=whole_dur={T}[a{i}]")
    nv = len(voces)
    # bus de voz (se usa también como sidechain del ducking)
    chains.append("".join(f"[a{i}]" for i in range(nv)) + f"amix=inputs={nv}:normalize=0:dropout_transition=0,asplit=2[voz][key]")
    resto = "".join(f"[a{i}]" for i in range(nv, len(pistas)))
    entradas, n_mix = "[voz]" + resto, 1 + len(pistas) - nv
    mu_src = musica(tl)
    if mu_src:
        mu = tl["musica"]
        k = len(pistas)
        args += ["-stream_loop", "-1", "-i", mu_src]
        chains.append(f"[{k}:a]aformat=sample_rates={SR}:channel_layouts=stereo,atrim=0:{T},asetpts=PTS-STARTPTS,"
                      # el pulso es muy transitorio (picos -18 pero media -37): comprimir y llevar a ~-27 LUFS con techo en pico_db
                      f"acompressor=threshold=0.08:ratio=4:attack=3:release=120:makeup=2,"
                      f"loudnorm=I=-18:TP=-9:LRA=5,aresample={SR},volume={mu['pico_db'] + 9}dB,"  # loudnorm no acepta TP<-9: -9 dB después
                      f"afade=t=in:d={mu['fade_in']},"
                      f"afade=t=out:st={mu['fade_out_from']}:d={T - mu['fade_out_from']:.2f}[mus0]")
        # ducking suave: ~-2/-3 dB bajo la voz
        chains.append("[mus0][key]sidechaincompress=threshold=0.05:ratio=1.3:attack=40:release=450:makeup=1[mus]")
        entradas += "[mus]"; n_mix += 1
    else:
        chains.append("[key]anullsink")
    g = ";".join(chains) + ";" + entradas + \
        f"amix=inputs={n_mix}:normalize=0:dropout_transition=0,alimiter=limit=0.89:level=false,apad=whole_dur={T},atrim=0:{T}[m]"
    dst = os.path.join(TMP, "mezcla.wav")
    ff([*args, "-filter_complex", g, "-map", "[m]", "-c:a", "pcm_s16le", dst])
    return dst


def mux(tl):
    final = os.path.join(OUT, tl.get("out_name", "video_prueba_v2.mp4"))
    ff(["-i", os.path.join(TMP, "video_mudo.mp4"), "-i", os.path.join(TMP, "mezcla.wav"),
        "-map", "0:v", "-map", "1:a",
        # Remotion entrega yuvj420p (rango completo): pasar a yuv420p rango TV, que es lo que esperan Reels/TikTok
        "-vf", "scale=in_range=full:out_range=tv,format=yuv420p", "-color_range", "tv",
        "-c:v", "libx264", "-crf", "16", "-preset", "medium", "-r", "30", "-c:a", "aac", "-b:a", "192k", "-ar", str(SR), "-ac", "2",
        "-t", str(tl["total"]), "-movflags", "+faststart", final])
    print("listo:", final)


def main():
    with open(TL_PATH, encoding="utf-8") as f:
        tl = json.load(f)
    os.makedirs(TMP, exist_ok=True)
    if sys.argv[1:] == ["mux"]:
        return mux(tl)
    caps, pal = subtitulos(tl)
    print(f"{len(caps)} subtítulos")
    for c in caps:
        print(f"  {c['t0']:6.2f}-{c['t1']:6.2f}  {c['text']}")
    for w in pal["v01"]:
        if w["w"].startswith(("cientos", "páginas", "sirve")):
            print(f"  [01 orig] '{w['w']}' ≈ {w['src']:.2f} s")
    ev = generar_sfx(tl)
    print("mezcla:", mezclar(tl, ev))


if __name__ == "__main__":
    main()
