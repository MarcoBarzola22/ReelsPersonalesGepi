// Exploración de la app a 540x960 @2x: botones, inputs y contenedores con scroll.
import { chromium } from "playwright-core";
import fs from "node:fs";
const shell = fs.readdirSync("node_modules/.remotion/chrome-headless-shell")[0];
const exe = `node_modules/.remotion/chrome-headless-shell/${shell}/win64/chrome-headless-shell-win64/chrome-headless-shell.exe`;
const browser = await chromium.launch({ executablePath: exe, headless: true });
const page = await browser.newPage({ viewport: { width: 540, height: 960 }, deviceScaleFactor: 2 });
await page.goto("http://localhost:5173/", { waitUntil: "networkidle" });
await page.waitForTimeout(800);
await page.screenshot({ path: "../verify_playwright/explorar_inicio.png" });
const info = await page.evaluate(() => {
  const vis = (e) => { const r = e.getBoundingClientRect(); return r.width > 0 && r.height > 0; };
  const btns = [...document.querySelectorAll("button, [role=button], a")].filter(vis)
    .map((b) => ({ t: b.innerText.trim().slice(0, 40), aria: b.getAttribute("aria-label"), pressed: b.getAttribute("aria-pressed") }));
  const inputs = [...document.querySelectorAll("input, textarea")].map((i) => ({ tag: i.tagName, ph: i.placeholder }));
  const scrollers = [...document.querySelectorAll("*")].filter((e) => {
    const s = getComputedStyle(e); return /(auto|scroll)/.test(s.overflowY) && e.scrollHeight > e.clientHeight;
  }).map((e) => ({ tag: e.tagName, cls: e.className.toString().slice(0, 80), sh: e.scrollHeight, ch: e.clientHeight }));
  return { btns, inputs, scrollers, docH: document.documentElement.scrollHeight, innerH: innerHeight };
});
console.log(JSON.stringify(info, null, 1));
await browser.close();
