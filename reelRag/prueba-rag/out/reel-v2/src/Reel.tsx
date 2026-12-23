import React from "react";
import {
  AbsoluteFill, Easing, OffthreadVideo, Sequence, continueRender, delayRender,
  interpolate, staticFile, useCurrentFrame,
} from "remotion";
import tl from "./timeline.json";
import captions from "./captions.json";

// ---------- tokens redes-gepi (DESIGN.md) ----------
const C = { tinta: "#141413", papel: "#f4f4f1", tablero: "#161615", senal: "#f5c84b" };
const BORDE = "1px solid rgb(244 244 241 / .25)"; // .retrato
const EASE = Easing.bezier(0.16, 1, 0.3, 1); // --ease-salida
const SANS = '"Schibsted Grotesk", sans-serif';
const MONO = '"Martian Mono", monospace';
const FPS = tl.fps;
const F = (s: number) => Math.round(s * FPS);

// ---------- fuentes locales (copiadas de redes-gepi/assets/fonts) ----------
const fontHandle = delayRender("fuentes GEPI");
Promise.all(
  [["Schibsted Grotesk", "schibsted-grotesk-latin"], ["Schibsted Grotesk", "schibsted-grotesk-latin-ext"],
   ["Martian Mono", "martian-mono-latin"], ["Martian Mono", "martian-mono-latin-ext"]].map(([fam, file]) => {
    const f = new FontFace(fam, `url(${staticFile(`fonts/${file}.woff2`)}) format("woff2")`, { weight: "100 900" });
    return f.load().then((l) => document.fonts.add(l));
  }),
).then(() => continueRender(fontHandle));

// progreso 0→1 con la curva de marca
const ease = (t: number, t0: number, dur: number) =>
  interpolate(t, [t0, t0 + dur], [0, 1], { easing: EASE, extrapolateLeft: "clamp", extrapolateRight: "clamp" });
const lerp = (a: number, b: number, p: number) => a + (b - a) * p;

const Tablero: React.FC = () => (
  <AbsoluteFill style={{
    backgroundColor: C.tablero,
    backgroundImage: "radial-gradient(rgb(255 255 255 / .075) 1px, transparent 1.2px)", backgroundSize: "18px 18px",
  }} />
);

// Video recortado: muestra el rect fuente (x0,y0,w) escalado al ancho del contenedor
type Fuente = keyof typeof tl.sizes;
const Recorte: React.FC<{ src: Fuente; startFrom: number; rate: number; x0: number; y0: number; s: number }> =
  ({ src, startFrom, rate, x0, y0, s }) => (
    <OffthreadVideo src={staticFile(tl.media[src])} trimBefore={startFrom} playbackRate={rate} muted
      style={{ position: "absolute", left: -x0 * s, top: -y0 * s, width: tl.sizes[src][0] * s, height: tl.sizes[src][1] * s, maxWidth: "none" }} />
  );

// ---------- 01: cara + pantalla dividida + zoom 112% ----------
const Face01: React.FC = () => {
  const t = useCurrentFrame() / FPS;
  const sp = tl.split;
  const p = Math.min(ease(t, sp.from, sp.in_dur), 1 - ease(t, sp.to - sp.out_dur, sp.out_dur));
  const z = 1 + (tl.face01.zoom - 1) * ease(t, sp.to - sp.out_dur, sp.out_dur);
  const lineY = sp.line_y;
  const out = 1 - ease(t, tl.face01.cut_at - 0.25, 0.25);
  return (
    <AbsoluteFill style={{ opacity: out }}>
      <AbsoluteFill style={{ clipPath: `inset(0 0 ${p * (1920 - lineY)}px 0)` }}>
        <OffthreadVideo src={staticFile(tl.media.v01)} trimBefore={F(tl.face01.src_in)} muted
          style={{ width: 1080, height: 1920, objectFit: "cover", transformOrigin: "50% 40%",
                   transform: `translateY(${-p * sp.face_lift}px) scale(${z})` }} />
      </AbsoluteFill>
      {t >= sp.from && t < sp.to && (
        <>
          <div style={{ position: "absolute", left: 0, top: lineY + sp.line_h, width: 1080, height: sp.panel_h, overflow: "hidden",
                        opacity: p, transform: `translateY(${(1 - p) * 90}px)`, borderBottom: BORDE }}>
            <Sequence from={F(sp.from)} layout="none">
              <Recorte src="pdf" startFrom={F(sp.obs_in)} rate={(sp.obs_out - sp.obs_in) / (sp.to - sp.from)}
                x0={tl.rects.pdf.x} y0={tl.rects.pdf.y} s={1080 / tl.rects.pdf.w} />
            </Sequence>
          </div>
          <div style={{ position: "absolute", left: 0, top: lineY, width: 1080, height: sp.line_h, background: C.senal,
                        transform: `scaleX(${p})` }} />
        </>
      )}
    </AbsoluteFill>
  );
};

// ---------- demo: tarjeta con cámara virtual sobre el OBS ----------
type Beat = (typeof tl.beats)[number];
const CAM_DUR = 0.55;

const camAt = (b: Beat, t: number) => {
  let [, cx, cy, w] = b.cam[0];
  for (const k of b.cam.slice(1)) {
    const p = ease(t, k[0], CAM_DUR);
    cx = lerp(cx, k[1], p); cy = lerp(cy, k[2], p); w = lerp(w, k[3], p);
  }
  return { cx, cy, w };
};

const BeatView: React.FC<{ b: Beat; cardH: number; first: boolean }> = ({ b, cardH, first }) => {
  const t = b.from + useCurrentFrame() / FPS;
  const src = b.src as Fuente;
  const isPdf = src === "pdf";
  const rect = tl.rects[src];
  const offX = 0, offY = 0;
  const { cx, cy, w } = camAt(b, t);
  const s = tl.card.w / w;
  const rows = cardH / s;
  const ax = Math.min(Math.max(offX + cx - w / 2, rect.x), rect.x + rect.w - w);
  const ay = Math.min(Math.max(offY + cy - rows / 2, rect.y), rect.y + rect.h - rows);
  const fade = first ? 1 : ease(t, b.from, 0.18);
  return (
    <AbsoluteFill style={{ opacity: fade, background: isPdf ? "#3b3b3b" : C.tinta }}>
      <Recorte src={src} startFrom={F(b.obs_in)} rate={(b.obs_out - b.obs_in) / (b.to - b.from)} x0={ax} y0={ay} s={s} />
      {(b.hl ?? []).map((h, i) => {
        const pin = ease(t, h.from, 0.35), pout = 1 - ease(t, h.to - 0.2, 0.2);
        const op = Math.min(pin, pout);
        if (op <= 0) return null;
        const pad = 6;
        return (
          <div key={i} style={{
            position: "absolute", left: (offX + h.x - ax) * s - pad, top: (offY + h.y - ay) * s - pad,
            width: h.w * s + 2 * pad, height: h.h * s + 2 * pad, border: `3px solid ${C.senal}`,
            opacity: op, transform: `scale(${lerp(1.08, 1, pin)})`,
          }} />
        );
      })}
    </AbsoluteFill>
  );
};

const Demo: React.FC = () => {
  const t = tl.demo.from + useCurrentFrame() / FPS;
  const d = tl.demo;
  const pin = ease(t, d.from, 0.45), pout = 1 - ease(t, d.to - 0.3, 0.3);
  // altura de tarjeta animada entre beats (app 1080, pdf 760)
  let h = tl.card.h;
  for (const b of tl.beats) h = lerp(h, b.card_h ?? tl.card.h, ease(t, b.from - 0.1, 0.45));
  const top = tl.card.y + (tl.card.h - h) / 2;
  const r = tl.rechazo.at, dr = t - r;
  const shake = dr >= 0 && dr < 0.45 ? 3 * Math.sin(2 * Math.PI * 11 * dr) * Math.exp(-dr / 0.14) : 0; // 2-3 px, se apaga solo
  const pb = Math.min(ease(t, r + 0.05, 0.45), pout);
  return (
    <AbsoluteFill>
      <div style={{ position: "absolute", left: tl.card.x, top, width: tl.card.w, height: h, overflow: "hidden",
                    border: BORDE, background: C.tinta, opacity: Math.min(pin, pout),
                    transform: `translateX(${shake}px) scale(${lerp(0.94, 1, pin) * lerp(1.03, 1, pout)})` }}>
        {tl.beats.map((b, i) => (
          <Sequence key={b.id} from={F(b.from - d.from)} durationInFrames={F(b.to - b.from) + 6} layout="none">
            <BeatView b={b} cardH={h} first={i === 0} />
          </Sequence>
        ))}
      </div>
      {pb > 0 && (
        <div style={{ position: "absolute", left: tl.card.x, top: top + h + 24, fontFamily: MONO, fontSize: 24,
                      letterSpacing: ".08em", textTransform: "uppercase", color: C.senal, border: `1px solid ${C.senal}`,
                      background: "rgb(20 20 19 / .9)", padding: "10px 16px", opacity: pb,
                      transform: `translateY(${(1 - pb) * 14}px)` }}>{tl.rechazo.badge}</div>
      )}
    </AbsoluteFill>
  );
};

// ---------- rótulos (Martian Mono, zona segura) ----------
const Rotulos: React.FC = () => {
  const t = useCurrentFrame() / FPS;
  const [a, b] = tl.demo.label_prototipo;
  const op = Math.min(ease(t, a, 0.4), 1 - ease(t, b - 0.3, 0.3));
  const espera = tl.beats.filter((x) => x.espera).map((x) => x.espera as number[]);
  const opE = Math.max(0, ...espera.map(([e0, e1]) => Math.min(ease(t, e0, 0.25), 1 - ease(t, e1 - 0.25, 0.25))));
  const base: React.CSSProperties = { position: "absolute", top: tl.safe.top + 8, fontFamily: MONO, fontSize: 24,
    letterSpacing: ".08em", textTransform: "uppercase" };
  return (
    <AbsoluteFill>
      <img src={staticFile(tl.media.isotipo)} style={{ position: "absolute", left: tl.card.x, top: tl.safe.top + 4,
                width: tl.demo.isotipo_px, height: tl.demo.isotipo_px, opacity: op * tl.demo.isotipo_op }} />
      <div style={{ ...base, top: tl.safe.top + 4 + tl.demo.isotipo_px / 2 - 15, left: tl.card.x + tl.demo.isotipo_px + 18,
                    color: "rgb(244 244 241 / .8)", opacity: op }}>Prototipo · precios de demostración</div>
      {/* etiqueta dentro de la esquina superior derecha de la tarjeta: tapa solo el encabezado de la app */}
      <div style={{ position: "absolute", top: tl.card.y + 18, right: 1080 - (tl.card.x + tl.card.w) + 18, fontFamily: MONO,
                    fontSize: 22, letterSpacing: ".08em", textTransform: "uppercase", color: C.senal, opacity: opE,
                    background: "rgb(20 20 19 / .9)", border: `1px solid ${C.senal}`, padding: "8px 14px" }}>Espera editada</div>
    </AbsoluteFill>
  );
};

// ---------- subtítulos (Schibsted Grotesk, caja de tinta, sin sombras) ----------
const Subtitulos: React.FC = () => {
  const t = useCurrentFrame() / FPS;
  const c = captions.find((x) => t >= x.t0 && t < x.t1);
  if (!c) return null;
  const p = ease(t, c.t0, 0.22);
  const sp = tl.split;
  const ps = Math.min(ease(t, sp.from, sp.in_dur), 1 - ease(t, sp.to - sp.out_dur, sp.out_dur));
  const H = 84; // alto de una línea de subtítulo
  return (
    <div style={{ position: "absolute", left: tl.card.x, right: tl.safe.right, bottom: lerp(tl.safe.bottom, 1920 - sp.caption_top - H, ps),
                  display: "flex", justifyContent: "center" }}>
      <div style={{ fontFamily: SANS, fontWeight: 600, fontSize: 52, lineHeight: 1.15, letterSpacing: "-0.02em",
                    color: C.papel, background: "rgb(20 20 19 / .78)", padding: "12px 24px", maxWidth: 820,
                    textAlign: "center", opacity: p, transform: `translateY(${(1 - p) * 10}px)` }}>
        {c.text}
      </div>
    </div>
  );
};

// ---------- 03 + transición a placa ----------
const Face03: React.FC = () => {
  const t = tl.face03.from + useCurrentFrame() / FPS;
  const f = tl.face03;
  const pin = ease(t, f.from, f.in_dur);
  const pout = ease(t, f.out_from, f.to - f.out_from);
  return (
    <AbsoluteFill style={{ opacity: Math.min(pin, 1 - pout),
                           transform: `scale(${lerp(1.06, 1, pin) * lerp(1, f.out_scale, pout)})` }}>
      <OffthreadVideo src={staticFile(tl.media.v03)} trimBefore={F(f.src_in)} muted
        style={{ width: 1080, height: 1920, objectFit: "cover" }} />
    </AbsoluteFill>
  );
};

// ---------- CTA del cierre: pastilla plana estilo consola, sobre el pecho ----------
// conector horizontal punteado (2 px, centrado en y = h/2) con un punto ámbar que viaja de izquierda a derecha
const Conector: React.FC<{ w: number; p: number; t: number }> = ({ w, p, t }) => {
  const h = 14, r = 5;
  const x = r + (w - 2 * r) * ((t % 1.4) / 1.4);
  return (
    <svg width={w} height={h} viewBox={`0 0 ${w} ${h}`} style={{ display: "block" }}>
      <line x1={0} y1={h / 2} x2={w * p} y2={h / 2} stroke="rgb(244 244 241 / .5)" strokeWidth={2} strokeDasharray="5 5" />
      <circle cx={x} cy={h / 2} r={r} fill={C.senal} opacity={p >= 1 ? 1 : 0} />
    </svg>
  );
};

const Sobre: React.FC = () => (
  <svg width="30" height="22" viewBox="0 0 30 22" style={{ display: "block" }}>
    <rect x="1" y="1" width="28" height="20" fill="none" stroke={C.papel} strokeWidth="1.75" />
    <path d="M1 1 L15 12 L29 1" fill="none" stroke={C.papel} strokeWidth="1.75" />
  </svg>
);

const Cta: React.FC = () => {
  const t = tl.cta.from + useCurrentFrame() / FPS;
  const p = Math.min(ease(t, tl.cta.from, 0.5), 1 - ease(t, tl.cta.to - 0.25, 0.25));
  const borde = 0.55 + 0.45 * (0.5 + 0.5 * Math.cos((2 * Math.PI * (t - tl.cta.from)) / 1.6)); // pulso de opacidad del borde
  return (
    <div style={{ position: "absolute", left: tl.safe.right, right: tl.safe.right, top: tl.cta.y, display: "flex",
                  justifyContent: "center", opacity: p, transform: `translateY(${(1 - p) * 20}px)` }}>
      <div style={{ display: "flex", alignItems: "center", gap: 20, background: C.tinta, border: `1px solid rgb(245 200 75 / ${borde})`,
                    padding: "18px 26px", fontFamily: MONO, fontSize: 30, letterSpacing: ".08em",
                    textTransform: "uppercase", color: C.papel }}>
        <Sobre />
        {tl.cta.text}
      </div>
    </div>
  );
};

// ---------- diagrama MOTOR RAG -> WHATSAPP (03, franja del pecho) ----------
const Whatsapp: React.FC = () => {
  const w = tl.whatsapp;
  const t = w.from + useCurrentFrame() / FPS;
  const p = Math.min(ease(t, w.from, 0.5), 1 - ease(t, w.to - 0.35, 0.35));
  const linea = ease(t, w.from + 0.25, 0.6);
  const pb = ease(t, w.b_at, 0.45);
  const pl = ease(t, w.b_at + 0.25, 0.45);
  const caja: React.CSSProperties = { border: BORDE, padding: "16px 22px", fontFamily: MONO, fontSize: 28,
    letterSpacing: ".08em", textTransform: "uppercase", color: C.papel, background: C.tablero, whiteSpace: "nowrap" };
  return (
    <div style={{ position: "absolute", left: tl.safe.right, right: tl.safe.right, top: w.y, display: "flex",
                  justifyContent: "center", opacity: p, transform: `translateY(${(1 - p) * 24}px)` }}>
      <div style={{ background: "rgb(20 20 19 / .9)", border: BORDE, padding: "26px 30px 22px",
                    display: "flex", flexDirection: "column", alignItems: "center", gap: 18 }}>
        <div style={{ display: "flex", alignItems: "center", gap: 14 }}>
          <div style={caja}>{w.a}</div>
          <Conector w={110} p={linea} t={t - w.from} />
          <div style={{ ...caja, opacity: pb, transform: `translateX(${(1 - pb) * -16}px)` }}>{w.b}</div>
        </div>
        <div style={{ fontFamily: MONO, fontSize: 22, letterSpacing: ".1em", textTransform: "uppercase",
                      color: "rgb(244 244 241 / .7)", opacity: pl }}>{w.label}</div>
      </div>
    </div>
  );
};

const Placa: React.FC = () => {
  const t = tl.plate.from + useCurrentFrame() / FPS;
  const p = ease(t, tl.plate.logo_in, 0.7);
  const r = ease(t, tl.plate.logo_in + 0.15, 0.5);
  const w = tl.plate.logo_w, h = (w * 256) / 570; // viewBox del SVG
  const top = 960 - h / 2;
  return (
    <AbsoluteFill>
      <div style={{ position: "absolute", left: 540 - 48, top: top - 56, width: 96, height: 8, background: C.senal,
                    transform: `scaleX(${r})`, transformOrigin: "left" }} />
      <img src={staticFile(tl.media.logo)} style={{ position: "absolute", left: 540 - w / 2, top, width: w, height: h,
                                                    opacity: p, transform: `translateY(${(1 - p) * 28}px)` }} />
    </AbsoluteFill>
  );
};

export const Reel: React.FC = () => (
  <AbsoluteFill style={{ background: C.tablero }}>
    <Tablero />
    <Sequence from={0} durationInFrames={F(tl.face01.cut_at)}><Face01 /></Sequence>
    <Sequence from={F(tl.demo.from)} durationInFrames={F(tl.demo.to - tl.demo.from)}><Demo /></Sequence>
    <Sequence from={F(tl.plate.from)}><Placa /></Sequence>
    <Sequence from={F(tl.face03.from)} durationInFrames={F(tl.face03.to - tl.face03.from)}><Face03 /></Sequence>
    <Sequence from={F(tl.cta.from)} durationInFrames={F(tl.cta.to - tl.cta.from)}><Cta /></Sequence>
    <Sequence from={F(tl.whatsapp.from)} durationInFrames={F(tl.whatsapp.to - tl.whatsapp.from)}><Whatsapp /></Sequence>
    <Rotulos />
    <Subtitulos />
  </AbsoluteFill>
);
