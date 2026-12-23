// ¿Qué tamaño de frame da el screencast según el navegador? (DPR 2 esperado: 1080x1920)
import { chromium } from "playwright-core";
import fs from "node:fs";
const shell = fs.readdirSync("node_modules/.remotion/chrome-headless-shell")[0];
const exe = `node_modules/.remotion/chrome-headless-shell/${shell}/win64/chrome-headless-shell-win64/chrome-headless-shell.exe`;
for (const [nombre, opts] of [["msedge-headless", { channel: "msedge", headless: true }], ["headless-shell", { executablePath: exe, headless: true }]]) {
  try {
    const b = await chromium.launch(opts);
    const p = await b.newPage({ viewport: { width: 540, height: 960 }, deviceScaleFactor: 2 });
    await p.goto("http://localhost:5173/", { waitUntil: "networkidle" });
    const cdp = await p.context().newCDPSession(p);
    const dims = await new Promise(async (res) => {
      cdp.on("Page.screencastFrame", async ({ data, sessionId }) => {
        const buf = Buffer.from(data, "base64");
        // tamaño JPEG: buscar marcador SOF0/SOF2
        for (let i = 2; i < buf.length; i++) if (buf[i] === 0xff && (buf[i + 1] === 0xc0 || buf[i + 1] === 0xc2)) { res(`${buf.readUInt16BE(i + 7)}x${buf.readUInt16BE(i + 5)}`); break; }
        await cdp.send("Page.screencastFrameAck", { sessionId }).catch(() => {});
      });
      await cdp.send("Page.startScreencast", { format: "jpeg", quality: 90, maxWidth: 1080, maxHeight: 1920 });
      await p.mouse.wheel(0, 50);
    });
    const shot = await p.screenshot({ type: "jpeg" });
    console.log(nombre, "screencast:", dims, "| screenshot bytes:", shot.length);
    await b.close();
  } catch (e) { console.log(nombre, "ERROR", e.message.split("\n")[0]); }
}
