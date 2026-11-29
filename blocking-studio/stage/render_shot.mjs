#!/usr/bin/env node
// Render a blocking shot to PNG frames and an MP4, headless: the "playblast" a video model takes as a reference.
// No dependency to install: Node 22 or newer (its built-in WebSocket), Google Chrome or Chromium, and ffmpeg for the MP4.
//
//   node blocking-studio/stage/render_shot.mjs shots/window-point.json --out /tmp/window-point
//   node blocking-studio/stage/render_shot.mjs shots/window-point.json --out /tmp/w --still 0 --still 3.8
//
// Options:
//   --out DIR        where the frames, the MP4 and the report go (created; must be empty or new)
//   --still T        render only the frame at T seconds, as still_<T>.png (repeat for several); no MP4
//   --chrome PATH    the browser (default: $CHROME, then Google Chrome's usual place, then chromium on the PATH)
//   --swiftshader    draw on the CPU (slower, the same pixels on any machine)
// The shot path is relative to blocking-studio/stage/. Three.js comes from the jsDelivr CDN, so the machine needs the
// network, as the viewer does. Out: frames/f_0000.png…, shot.mp4 (H.264, the shot's fps), legend.txt, report.json.
import http from 'node:http';
import { spawn, spawnSync } from 'node:child_process';
import { mkdirSync, mkdtempSync, readdirSync, readFileSync, rmSync, writeFileSync, existsSync, createReadStream, statSync } from 'node:fs';
import { tmpdir } from 'node:os';
import { dirname, extname, join, resolve, sep } from 'node:path';
import { fileURLToPath } from 'node:url';
import { frameTimes, validateShot } from './shot.js';

const STAGE = dirname(fileURLToPath(import.meta.url));
const REPO = resolve(STAGE, '..', '..');
const die = (msg, code = 1) => { console.error(`render_shot: ${msg}`); process.exit(code); };

const args = process.argv.slice(2);
let shotPath = null, out = null, chrome = process.env.CHROME || null, swift = false;
const stills = [];
for (let i = 0; i < args.length; i++) {
  const a = args[i];
  if (a === '--out') out = args[++i];
  else if (a === '--still') stills.push(Number(args[++i]));
  else if (a === '--chrome') chrome = args[++i];
  else if (a === '--swiftshader') swift = true;
  else if (a === '-h' || a === '--help') { console.log(readFileSync(fileURLToPath(import.meta.url), 'utf8').split('\n').slice(1, 17).map((l) => l.replace(/^\/\/ ?/, '')).join('\n')); process.exit(0); }
  else if (!shotPath && !a.startsWith('--')) shotPath = a;
  else die(`unknown option: ${a} (see --help)`);
}
if (!shotPath || !out) die('usage: render_shot.mjs SHOT.json --out DIR [--still T] (see --help)');
if (typeof WebSocket !== 'function') die(`Node ${process.versions.node} has no built-in WebSocket: use Node 22 or newer`);

const shotFile = resolve(STAGE, shotPath);
if (!shotFile.startsWith(REPO + sep) || !existsSync(shotFile)) die(`no shot file at ${shotFile} (inside this repository)`);
const shot = JSON.parse(readFileSync(shotFile, 'utf8'));
const problems = validateShot(shot);
if (problems.length) die(`the shot has ${problems.length} problem(s):\n  ${problems.join('\n  ')}`);
if (stills.some((t) => !Number.isFinite(t) || t < 0 || t > shot.duration)) die(`--still takes a time from 0 to ${shot.duration}`);
out = resolve(out);
if (existsSync(out) && readdirSync(out).length) die(`${out} is not empty: choose a new folder`);
mkdirSync(join(out, 'frames'), { recursive: true });

if (!chrome) {
  const mac = '/Applications/Google Chrome.app/Contents/MacOS/Google Chrome';
  if (existsSync(mac)) chrome = mac;
  else for (const n of ['google-chrome', 'chromium', 'chromium-browser']) if (spawnSync('which', [n]).status === 0) { chrome = n; break; }
}
if (!chrome) die('no Chrome or Chromium found: pass --chrome PATH or set CHROME');

// A static server for the repository, on this machine only: the page loads the shot and the GLB files over HTTP.
const TYPES = { '.html': 'text/html', '.js': 'text/javascript', '.mjs': 'text/javascript', '.json': 'application/json', '.glb': 'model/gltf-binary', '.png': 'image/png' };
const server = http.createServer((req, res) => {
  const path = resolve(REPO, '.' + decodeURIComponent(new URL(req.url, 'http://x').pathname));
  if (!path.startsWith(REPO + sep) || !existsSync(path) || !statSync(path).isFile()) { res.writeHead(404); return res.end(); }
  res.writeHead(200, { 'content-type': TYPES[extname(path)] || 'application/octet-stream', 'cache-control': 'no-store' });
  createReadStream(path).pipe(res);
});
await new Promise((ok) => server.listen(0, '127.0.0.1', ok));
const port = server.address().port;

const profile = mkdtempSync(join(tmpdir(), 'blocking-render-'));
const [W, H] = shot.size;
const flags = ['--headless=new', '--remote-debugging-port=0', `--user-data-dir=${profile}`, '--no-first-run',
  '--no-default-browser-check', '--hide-scrollbars', '--mute-audio', `--window-size=${W},${H}`, 'about:blank'];
if (swift) flags.unshift('--use-angle=swiftshader', '--enable-unsafe-swiftshader');
const browser = spawn(chrome, flags, { stdio: 'ignore' });
let ws = null;
const finish = (code) => {
  try { ws && ws.close(); } catch {}
  try { browser.kill(); } catch {}
  server.close();
  setTimeout(() => { try { rmSync(profile, { recursive: true, force: true }); } catch {} process.exit(code); }, 300);
};
const fail = (msg) => { console.error(`render_shot: ${msg}`); finish(1); };
const sleep = (ms) => new Promise((ok) => setTimeout(ok, ms));

try {
  let devPort = null;
  for (let i = 0; i < 100 && !devPort; i++) {
    await sleep(100);
    const f = join(profile, 'DevToolsActivePort');
    if (existsSync(f)) devPort = readFileSync(f, 'utf8').split('\n')[0].trim() || null;
  }
  if (!devPort) throw new Error(`${chrome} did not open its debugging port in 10 s`);
  const pages = await (await fetch(`http://127.0.0.1:${devPort}/json/list`)).json();
  const page = pages.find((p) => p.type === 'page');
  if (!page) throw new Error('the browser has no page');
  ws = new WebSocket(page.webSocketDebuggerUrl);
  await new Promise((ok, bad) => { ws.onopen = ok; ws.onerror = () => bad(new Error('could not connect to the browser')); });
  let nextId = 0; const waiting = new Map();
  ws.onmessage = (m) => { const d = JSON.parse(m.data); if (d.id && waiting.has(d.id)) { waiting.get(d.id)(d); waiting.delete(d.id); } };
  const send = (method, params = {}) => new Promise((ok) => { const id = ++nextId; waiting.set(id, ok); ws.send(JSON.stringify({ id, method, params })); });
  const evaluate = async (expression) => {
    const r = await send('Runtime.evaluate', { expression, returnByValue: true, awaitPromise: true });
    if (r.error || r.result.exceptionDetails) throw new Error(`page error: ${JSON.stringify(r.error || r.result.exceptionDetails.exception?.description || r.result.exceptionDetails)}`);
    return r.result.result.value;
  };
  const rel = shotFile.slice(STAGE.length + 1).split(sep).join('/');
  await send('Page.navigate', { url: `http://127.0.0.1:${port}/blocking-studio/stage/index.html?render=1&shot=${encodeURIComponent(rel)}` });
  let state = null;
  for (let i = 0; i < 600; i++) {
    await sleep(100);
    try { state = await evaluate('window.stage && { ready: window.stage.ready, error: window.stage.error, gpu: window.stage.gpu }'); } catch { state = null; }
    if (state && state.ready) break;
  }
  if (!state || !state.ready) throw new Error('the stage did not load in 60 s (is the network up? Three.js comes from a CDN)');
  if (state.error) throw new Error(`the stage could not load the shot: ${state.error}`);

  const times = stills.length ? stills : frameTimes(shot);
  const started = Date.now();
  const files = [];
  for (const [i, t] of times.entries()) {
    const url = await evaluate(`window.stage.frame(${t})`);
    const name = stills.length ? `still_${String(t).replace('.', '_')}s.png` : `frames/f_${String(i).padStart(4, '0')}.png`;
    writeFileSync(join(out, name), Buffer.from(url.slice(url.indexOf(',') + 1), 'base64'));
    files.push(name);
  }
  const legend = await evaluate('window.stage.legend');
  writeFileSync(join(out, 'legend.txt'), legend.join('\n') + '\n');
  const report = { shot: rel, name: shot.name, fps: shot.fps || 24, duration: shot.duration, size: shot.size, frames: files.length,
    seconds: +((Date.now() - started) / 1000).toFixed(1), gpu: state.gpu, chrome, notes: [] };
  if (!Number.isInteger(shot.duration)) report.notes.push('the duration is not a whole number of seconds; video models take whole seconds, so the reference will not match the generation');
  if (!stills.length) {
    const mp4 = join(out, 'shot.mp4');
    const ff = spawnSync('ffmpeg', ['-v', 'error', '-y', '-framerate', String(shot.fps || 24), '-i', join(out, 'frames', 'f_%04d.png'),
      '-c:v', 'libx264', '-pix_fmt', 'yuv420p', '-crf', '18', '-movflags', '+faststart', mp4], { encoding: 'utf8' });
    if (ff.error || ff.status !== 0) report.notes.push(`no MP4: ffmpeg ${ff.error ? 'is not on the PATH' : 'failed: ' + ff.stderr.trim().slice(-300)}`);
    else report.mp4 = 'shot.mp4';
  } else report.stills = files;
  writeFileSync(join(out, 'report.json'), JSON.stringify(report, null, 2) + '\n');
  console.log(`rendered ${files.length} frame(s) of ${rel} in ${report.seconds} s on ${state.gpu}`);
  console.log(`out: ${out}${report.mp4 ? ' (shot.mp4)' : ''}`);
  for (const n of report.notes) console.log(`note: ${n}`);
  finish(0);
} catch (e) { fail(e.message || String(e)); }
