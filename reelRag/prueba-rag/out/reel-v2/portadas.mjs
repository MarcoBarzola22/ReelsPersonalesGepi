// Portadas 1080×1920 del Reel #01. Uso: node portadas.mjs  (desde out/reel-v2)
// Insumos en ../portadas/ (recortes extraídos con ffmpeg de obs.mp4 y v01.mp4).
import { chromium } from "playwright-core";
import fs from "node:fs";
import path from "node:path";
import { pathToFileURL } from "node:url";

const shell = fs.readdirSync("node_modules/.remotion/chrome-headless-shell")[0];
const EXE = `node_modules/.remotion/chrome-headless-shell/${shell}/win64/chrome-headless-shell-win64/chrome-headless-shell.exe`;
const url = (p) => pathToFileURL(path.resolve(p)).href;
const OUT = "..";

// Cuadrado central visible en la grilla del perfil: y 420..1500.
const SQ_TOP = 420, SQ_BOT = 1500, X = 100, W = 880;

const base = (cuerpo) => `<!DOCTYPE html><html><head><meta charset="utf-8"><style>
@font-face{font-family:"Schibsted Grotesk";src:url(${url("public/fonts/schibsted-grotesk-latin.woff2")}) format("woff2");font-weight:100 900}
@font-face{font-family:"Martian Mono";src:url(${url("public/fonts/martian-mono-latin.woff2")}) format("woff2");font-weight:100 900}
*{margin:0;padding:0;box-sizing:border-box}
body{width:1080px;height:1920px;overflow:hidden;position:relative;background:#161615;
 background-image:radial-gradient(rgb(255 255 255 / .075) 1px,transparent 1.2px);background-size:18px 18px;color:#f4f4f1}
.rotulo{position:absolute;left:${X}px;top:${SQ_TOP + 34}px;font:400 23px/1 "Martian Mono";letter-spacing:.1em;opacity:.75}
h1{position:absolute;left:${X}px;top:${SQ_TOP + 80}px;width:${W}px;font:700 84px/1.04 "Schibsted Grotesk";letter-spacing:-.03em}
h1 em{font-style:normal;color:#f5c84b}
.tarjeta,.retrato{position:absolute;left:${X}px;width:${W}px;border:1px solid rgb(244 244 241 / .25);overflow:hidden;background:#141413}
.tarjeta img{display:block;width:100%}
.tarjeta img+img{border-top:1px solid rgb(244 244 241 / .25)}
.iso{position:absolute;right:${1080 - X - W}px;top:${SQ_BOT - 44 - 22}px;height:44px}
</style></head><body>
<div class="rotulo">PROTOTIPO · CATÁLOGOS Y PRECIOS</div>
<h1>Precio y stock<br><em>sin abrir el PDF.</em></h1>
${cuerpo}
<img class="iso" src="${url("public/gepi-simbolo-white.svg")}">
</body></html>`;

const TOP_CUERPO = SQ_TOP + 284; // debajo del título (2 líneas)
const portadas = {
  "portada_a_producto.png": base(`<div class="tarjeta" style="top:${TOP_CUERPO}px">
    <img src="${url("../portadas/makita_cotizacion.png")}"><img src="${url("../portadas/makita_pagina.png")}"></div>`),
  // Persona a pantalla completa: frameportada.mp4 a 3.6 s (mirada a cámara, boca cerrada), ×1.5 = 1080 de ancho,
  // bajada 380 px para que la cabeza quede en el cuadrado central y el título entre en el negro de arriba.
  "portada_b_persona.png": base(`<img class="foto" src="${url("../portadas/retrato_frameportada_3.6s.png")}">`)
    .replace("</style>", `
body{background:#060606;background-image:none}
.foto{position:absolute;z-index:0;left:0;top:380px;width:1080px;-webkit-mask-image:linear-gradient(transparent,#000 160px)}
h1,.rotulo,.iso{z-index:1}
h1{font-size:80px;line-height:1.28;left:0;width:1080px;text-align:center;top:${SQ_TOP + 50}px}
.rotulo{top:${SQ_TOP + 4}px;left:0;width:1080px;display:flex;justify-content:center;align-items:center;gap:14px}
.rotulo img{height:30px}
h1 span{background:#f4f4f1;color:#141413;padding:2px 16px;-webkit-box-decoration-break:clone;box-decoration-break:clone}
h1 em{background:#f5c84b;color:#141413;padding:2px 16px}</style>`)
    .replace(/<h1>.*<\/h1>/, `<h1><span>¿Seguís buscando</span><br><span>precios&nbsp;</span><em>en el PDF?</em></h1>`)
    // El isotipo pasa de la esquina inferior a la izquierda del rótulo.
    .replace(/<img class="iso"[^>]*>/, "")
    .replace('<div class="rotulo">', `<div class="rotulo"><img src="${url("public/gepi-simbolo-white.svg")}">`),
};

const browser = await chromium.launch({ executablePath: EXE, headless: true });
const page = await browser.newPage({ viewport: { width: 1080, height: 1920 }, deviceScaleFactor: 1 });
for (const [nombre, html] of Object.entries(portadas)) {
  const f = path.resolve(OUT, "portadas", nombre.replace(".png", ".html"));
  fs.writeFileSync(f, html);
  await page.goto(url(f));
  await page.evaluate(() => document.fonts.ready);
  // Todo lo visible debe caer dentro del cuadrado central.
  const fuera = await page.evaluate(([a, b]) => [...document.body.querySelectorAll(".rotulo,h1,.tarjeta,.retrato,.iso")]
    .map((e) => [e.className || e.tagName, e.getBoundingClientRect()]).filter(([, r]) => r.top < a || r.bottom > b)
    .map(([n, r]) => `${n} ${Math.round(r.top)}..${Math.round(r.bottom)}`), [SQ_TOP, SQ_BOT]);
  if (fuera.length) throw new Error(`${nombre}: fuera del cuadrado central: ${fuera.join(", ")}`);
  await page.screenshot({ path: path.resolve(OUT, nombre) });
  console.log("ok", nombre);
}
await browser.close();
