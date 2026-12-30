// Opens the game in headless Chrome. Set CHROME to your Chrome or Chromium program.
import { chromium } from 'playwright-core'; import http from 'http'; import fs from 'fs'; import path from 'path'; import { fileURLToPath } from 'url';
const root = path.resolve(path.dirname(fileURLToPath(import.meta.url)), '..'), three = process.env.THREE_DIR || path.join(root, 'node_modules/three');
const type = { '.html': 'text/html', '.js': 'text/javascript', '.mjs': 'text/javascript', '.glb': 'model/gltf-binary', '.wasm': 'application/wasm' };
const srv = http.createServer((q, r) => { const f = path.join(root, decodeURIComponent(q.url.split('?')[0])); if (!f.startsWith(root) || !fs.existsSync(f) || fs.statSync(f).isDirectory()) { r.writeHead(404); r.end(); return; } r.writeHead(200, { 'content-type': type[path.extname(f)] || 'application/octet-stream' }); fs.createReadStream(f).pipe(r); });
await new Promise(r => srv.listen(0, r)); const base = `http://localhost:${srv.address().port}/`;
// Unless live is true, the tests run at noon in clear weather, so their results can be compared.
export async function open({ file = 'index.html', q = 'q=0', w = 1280, h = 720, block = [], before = null, live = !!process.env.LIVE } = {}) {
  const b = await chromium.launch({ executablePath: process.env.CHROME, args: ['--use-gl=angle', '--use-angle=swiftshader', '--enable-unsafe-swiftshader', '--ignore-gpu-blocklist'] }), p = await b.newPage({ viewport: { width: w, height: h } }); p.errors = [];
  p.on('pageerror', e => p.errors.push(e.message)); p.on('console', m => { if (m.type() === 'error' && !/GL Driver|Failed to load resource/.test(m.text())) p.errors.push(m.text()); });
  if (fs.existsSync(three)) await p.route(/cdn\.jsdelivr\.net/, r => r.fulfill({ path: path.join(three, new URL(r.request().url()).pathname.replace('/npm/three@0.180.0/', '')), headers: { 'access-control-allow-origin': '*' } }));
  await p.route(/fonts\.(googleapis|gstatic)/, r => r.abort()); for (const x of block) await p.route(x, r => r.abort()); if (before) await p.addInitScript(before);
  await p.goto(base + file + '?' + q); await p.waitForFunction('window.lastExit', null, { timeout: 120000 }); await p.evaluate(live => { const L = lastExit; L.game.manual = true; L.T = 0; if (!live) { L.day.mode = 1; L.weather.mode = 1; L.startDay(); L.weather.type = 'clear'; L.snapWeather(); } }, live); await p.evaluate(fs.readFileSync(path.join(root, 'tests/drivers.js'), 'utf8')); return { b, p };
}
