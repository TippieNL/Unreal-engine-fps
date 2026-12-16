// Renders every contact sheet in <Generated>/preview/sheets to PNGs with headless Chromium + three.js.
// Usage: node render.mjs [GeneratedDir] [OutDir]
import fs from 'node:fs';
import http from 'node:http';
import path from 'node:path';
import { fileURLToPath } from 'node:url';
import { createRequire } from 'node:module';

const require = createRequire(import.meta.url);
const { chromium } = require('playwright');
const repo = path.resolve(path.dirname(fileURLToPath(import.meta.url)), '../..');
const gen = path.resolve(process.argv[2] ?? path.join(repo, 'Generated'));
const outDir = path.resolve(process.argv[3] ?? path.join(gen, 'preview', 'renders'));
fs.mkdirSync(outDir, { recursive: true });

const MIME = { '.html': 'text/html', '.js': 'text/javascript', '.json': 'application/json',
  '.glb': 'model/gltf-binary' };
// Serve the repo at / and the Generated folder at /__gen__/ (it may live outside the repo).
const server = http.createServer((req, res) => {
  const url = decodeURIComponent(req.url.split('?')[0]);
  const file = url.startsWith('/__gen__/') ? path.join(gen, url.slice(9)) : path.join(repo, url);
  fs.readFile(file, (err, data) => {
    if (err) { res.writeHead(404); res.end(); return; }
    res.writeHead(200, { 'Content-Type': MIME[path.extname(file)] ?? 'application/octet-stream' });
    res.end(data);
  });
}).listen(0);
const port = server.address().port;

const browser = await chromium.launch({ args: ['--use-gl=angle', '--use-angle=swiftshader', '--enable-unsafe-swiftshader'] });
const sheets = fs.readdirSync(path.join(gen, 'preview', 'sheets')).filter((f) => f.endsWith('.json'));
for (const s of sheets) {
  const name = path.basename(s, '.json');
  const page = await browser.newPage({ viewport: { width: 1400, height: 900 } });
  page.on('pageerror', (e) => console.error(`[${name}] ${e.message}`));
  await page.goto(`http://localhost:${port}/Tools/Preview/viewer.html?base=/__gen__&sheet=${name}`);
  await page.waitForSelector('body[data-done="1"]', { timeout: 120000 });
  const size = await page.evaluate(() => [Number(document.body.dataset.w), Number(document.body.dataset.h)]);
  await page.setViewportSize({ width: size[0], height: size[1] });
  const out = path.join(outDir, `${name}.png`);
  await page.locator('body').screenshot({ path: out });
  console.log(`rendered ${out}`);
  await page.close();
}
await browser.close();
server.close();
