// Ensayo: modo Grabación + consulta Makita; mide latencia y mapea scroll/bloques clave.
import { chromium } from "playwright-core";
import fs from "node:fs";
const shell = fs.readdirSync("node_modules/.remotion/chrome-headless-shell")[0];
const exe = `node_modules/.remotion/chrome-headless-shell/${shell}/win64/chrome-headless-shell-win64/chrome-headless-shell.exe`;
const browser = await chromium.launch({ executablePath: exe, headless: true });
const page = await browser.newPage({ viewport: { width: 540, height: 960 }, deviceScaleFactor: 2 });
await page.goto("http://localhost:5173/", { waitUntil: "networkidle" });
await page.getByRole("button", { name: "Grabación" }).click();
await page.waitForTimeout(600);
await page.screenshot({ path: "../verify_playwright/ensayo_grabacion.png" });
await page.locator("textarea").fill("¿Tenés la amoladora Makita 9557HPG? ¿Cuánto sale con IVA y hay stock?");
const t0 = Date.now();
await page.getByRole("button", { name: "Consultar" }).click();
await page.getByText("143.627", { exact: false }).first().waitFor({ timeout: 90000 });
console.log("latencia makita ms", Date.now() - t0);
await page.waitForTimeout(800);
await page.screenshot({ path: "../verify_playwright/ensayo_makita.png" });
const info = await page.evaluate(() => {
  const scrollers = [...document.querySelectorAll("*")].filter((e) => {
    const s = getComputedStyle(e); return /(auto|scroll)/.test(s.overflowY) && e.scrollHeight > e.clientHeight + 2;
  }).map((e) => ({ tag: e.tagName, cls: e.className.toString().slice(0, 60), sh: e.scrollHeight, ch: e.clientHeight, st: e.scrollTop }));
  const pos = (re) => { const el = [...document.querySelectorAll("body *")].find((e) => e.children.length === 0 && re.test(e.textContent)); if (!el) return null; const r = el.getBoundingClientRect(); return { y: Math.round(r.top + scrollY), h: Math.round(r.height), txt: el.textContent.trim().slice(0, 40) }; };
  return { scrollers, docH: document.documentElement.scrollHeight, scrollY,
    precio: pos(/143\.627/), stock: pos(/EN STOCK/), pag: pos(/PÁG\.\s*47/), traz: pos(/TRAZABILIDAD DOCUMENTAL/i),
    respuesta: pos(/ASESOR T/i), umbral: pos(/umbral|distancia|guardrail/i) };
});
console.log(JSON.stringify(info, null, 1));
await page.screenshot({ path: "../verify_playwright/ensayo_fullpage.png", fullPage: true });
await browser.close();
