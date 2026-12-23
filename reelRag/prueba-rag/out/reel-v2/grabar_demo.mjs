// Graba la demo RAG en vertical nativo 1080x1920 (viewport 540x960 @2x).
// El screencast CDP entrega frames a tamaño CSS (540x960) aunque DPR=2, así que se captura con
// page.screenshot (sí respeta DPR) en una línea de tiempo sintética:
//   - scroll: paso a paso, 1 screenshot por cuadro a 30 fps (suavidad exacta)
//   - quieto: 1 screenshot sostenido N segundos
//   - esperas del RAG: screenshots seguidos con su duración real (se cortan en la edición)
// Salida: public/obs.mp4 (30 fps CFR, H.264 yuv420p, sin audio) + public/obs_eventos.json
// Uso: node grabar_demo.mjs   (requiere frontend :5173 y backend :8000)
import { chromium } from "playwright-core";
import { execFileSync } from "node:child_process";
import fs from "node:fs";
import path from "node:path";

// ---------- configuración ----------
const URL = "http://localhost:5173/";
const VIEW = { width: 540, height: 960 }, DPR = 2, FPS = 30;
const TEMA = "Oscuro";
const Q_MAKITA = "¿Tenés la amoladora Makita 9557HPG? ¿Cuánto sale con IVA y hay stock?";
const Q_DEWALT = "¿Tienen el taladro DeWalt DCD771 y a cuánto está?";
const HOLD = { inicio: 2.0, pegado: 0.8, respuesta: 4.0, bloque: 3.5, dewalt: 4.0, asentar: 0.6 };
const SCROLL_S = 1.1;
const TMP = path.resolve("../tmp_pw"), FRAMES = path.join(TMP, "frames");
const OUT = path.resolve("public/obs.mp4");
const WINGET = path.join(process.env.LOCALAPPDATA, "Microsoft/WinGet/Packages/Gyan.FFmpeg_Microsoft.Winget.Source_8wekyb3d8bbwe/ffmpeg-9.1-full_build/bin/ffmpeg.exe");
const FFMPEG = fs.existsSync(WINGET) ? WINGET : "ffmpeg";
const shell = fs.readdirSync("node_modules/.remotion/chrome-headless-shell")[0];
const EXE = `node_modules/.remotion/chrome-headless-shell/${shell}/win64/chrome-headless-shell-win64/chrome-headless-shell.exe`;

fs.rmSync(TMP, { recursive: true, force: true });
fs.mkdirSync(FRAMES, { recursive: true });

const browser = await chromium.launch({ executablePath: EXE, headless: true });
const page = await browser.newPage({ viewport: VIEW, deviceScaleFactor: DPR });
await page.goto(URL, { waitUntil: "networkidle" });
await page.getByRole("button", { name: TEMA }).click();
await page.getByRole("button", { name: "Grabación" }).click();
await page.waitForTimeout(800);

// ---------- línea de tiempo sintética ----------
const clips = []; // { f, dur }
let tVideo = 0;
const eventos = {};
const shot = async (dur) => {
  const f = path.join(FRAMES, `${String(clips.length).padStart(5, "0")}.png`);
  await page.screenshot({ path: f }); // caret oculto por defecto
  clips.push({ f, dur });
  tVideo += dur;
};
const tecnicos = () => page.evaluate(() => [...document.querySelectorAll("body *")]
  .filter((e) => e.children.length === 0 && /distancia|umbral|guardrail|coseno|LLM/i.test(e.textContent))
  .filter((e) => { const r = e.getBoundingClientRect(); return r.height > 0 && r.bottom > 0 && r.top < innerHeight; })
  .map((e) => e.textContent.trim().slice(0, 40)));
const marca = async (nombre) => {
  eventos[nombre] = +tVideo.toFixed(3);
  const tec = await tecnicos();
  if (tec.length) throw new Error(`términos internos visibles en "${nombre}": ${JSON.stringify(tec)}`);
  console.log(`· ${tVideo.toFixed(2).padStart(6)} s  ${nombre}`);
};
const quieto = (s) => shot(s);
const scrollA = async (y, s = SCROLL_S) => {
  const [y0, maxY] = await page.evaluate(() => [scrollY, document.documentElement.scrollHeight - innerHeight]);
  const y1 = Math.max(0, Math.min(y, maxY));
  const n = Math.round(s * FPS);
  const e = (p) => (p < 0.5 ? 4 * p * p * p : 1 - Math.pow(-2 * p + 2, 3) / 2);
  for (let i = 1; i <= n; i++) {
    await page.evaluate((y) => { scrollTo(0, y); return new Promise(requestAnimationFrame); }, y0 + (y1 - y0) * e(i / n));
    await shot(1 / FPS);
  }
  const tec = await tecnicos();
  if (tec.length) throw new Error(`términos internos visibles tras scroll a ${y1}: ${JSON.stringify(tec)}`);
};
// espera real (respuesta del RAG): captura continua con duración de reloj
const esperar = async (locator, timeout = 120000) => {
  const lim = Date.now() + timeout;
  let last = Date.now();
  while (!(await locator.isVisible().catch(() => false))) {
    if (Date.now() > lim) throw new Error("timeout esperando respuesta");
    await shot(0);
    const now = Date.now();
    clips.at(-1).dur = (now - last) / 1000; tVideo += clips.at(-1).dur; last = now;
  }
};
const topDe = (re) => page.evaluate((src) => {
  const rx = new RegExp(src);
  const el = [...document.querySelectorAll("body *")].find((e) => e.offsetHeight > 0 && rx.test(e.textContent) && ![...e.children].some((c) => rx.test(c.textContent)));
  return el ? Math.round(el.getBoundingClientRect().top + scrollY) : null;
}, re.source);

// ---------- guion de la demo ----------
await marca("inicio");
await quieto(HOLD.inicio);
await page.locator("textarea").fill(Q_MAKITA);
await marca("makita_pegado");
await quieto(HOLD.pegado);
await page.getByRole("button", { name: "Consultar" }).click();
await marca("makita_click");
await esperar(page.getByText("143.627", { exact: false }).first());
await page.waitForTimeout(HOLD.asentar * 1000); // dejar terminar transiciones de entrada
await marca("makita_respuesta");
await quieto(HOLD.respuesta);

const yStock = await topDe(/EN STOCK:/), yPag = await topDe(/PÁG\.\s*47/);
console.log({ yStock, yPag });
await marca("scroll_precio_stock");
await scrollA(yStock - 140);
await marca("quieto_precio_stock");
await quieto(HOLD.bloque);
await marca("scroll_cita");
await scrollA(yPag - 330);
await marca("quieto_cita");
await quieto(HOLD.bloque);

await marca("scroll_arriba");
await scrollA(0, 0.9);
await page.locator("textarea").fill(Q_DEWALT);
await marca("dewalt_pegado");
await quieto(HOLD.pegado);
await page.getByRole("button", { name: "Consultar" }).click();
await marca("dewalt_click");
await esperar(page.getByText(/No encontré especificaciones/).first());
await page.waitForTimeout(HOLD.asentar * 1000);
await marca("dewalt_respuesta");
// encuadre: respuesta DeWalt visible y el panel técnico por debajo del borde inferior
const yPanel = await topDe(/COTIZACIÓN Y TRAZABILIDAD/), yResp = await topDe(/No encontré especificaciones/);
await scrollA(Math.max(0, Math.min(yResp - 360, yPanel - VIEW.height - 4)), 0.7);
await marca("quieto_dewalt");
await quieto(HOLD.dewalt);
await marca("fin");
await browser.close();

// ---------- PNG + duraciones -> MP4 CFR ----------
const list = clips.map((c) => `file '${c.f.replace(/\\/g, "/")}'\nduration ${Math.max(c.dur, 1 / FPS).toFixed(4)}`).join("\n")
  + `\nfile '${clips.at(-1).f.replace(/\\/g, "/")}'\n`;
fs.writeFileSync(path.join(TMP, "lista.txt"), list);
execFileSync(FFMPEG, ["-hide_banner", "-v", "error", "-y", "-f", "concat", "-safe", "0", "-i", path.join(TMP, "lista.txt"),
  "-vf", `fps=${FPS},format=yuv420p`, "-color_range", "tv", "-t", tVideo.toFixed(3),
  "-c:v", "libx264", "-crf", "12", "-preset", "slow", "-tune", "stillimage", "-g", "15", "-an", OUT], { stdio: "inherit" });
fs.writeFileSync("public/obs_eventos.json", JSON.stringify({ eventos, capturas: clips.length, duracion: +tVideo.toFixed(2) }, null, 1));
console.log("capturas:", clips.length, "duración:", tVideo.toFixed(2), "s ->", OUT);
