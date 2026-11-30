// The stage page in a headless Chrome, driven over the DevTools protocol: what render_shot.mjs and the browser tests
// share. No dependency: Node 22 or newer (its built-in WebSocket) and Google Chrome or Chromium.
import http from 'node:http';
import { spawn, spawnSync } from 'node:child_process';
import { mkdtempSync, readFileSync, rmSync, existsSync, createReadStream, statSync } from 'node:fs';
import { tmpdir } from 'node:os';
import { dirname, extname, join, resolve, sep } from 'node:path';
import { fileURLToPath } from 'node:url';

export const STAGE = dirname(fileURLToPath(import.meta.url));
export const REPO = resolve(STAGE, '..', '..');

// $CHROME, then Google Chrome's usual place on a Mac, then chromium or google-chrome on the PATH; null when none.
export function findChrome(given = process.env.CHROME || null) {
  if (given) return given;
  const mac = '/Applications/Google Chrome.app/Contents/MacOS/Google Chrome';
  if (existsSync(mac)) return mac;
  for (const n of ['google-chrome', 'chromium', 'chromium-browser']) if (spawnSync('which', [n]).status === 0) return n;
  return null;
}

const TYPES = { '.html': 'text/html', '.js': 'text/javascript', '.mjs': 'text/javascript', '.json': 'application/json', '.glb': 'model/gltf-binary', '.png': 'image/png' };
const sleep = (ms) => new Promise((ok) => setTimeout(ok, ms));

// How long Chrome may take to open its debugging port (issue #223). It was 10 s, and a busy CI runner went past that
// now and then (four runs on 2026-11-29, each passed on the next run). A start slower than SLOW_START_MS is printed,
// so the margin is measured; a browser that exits before it opens the port fails at once, not after the wait.
export const CHROME_START_MS = 30000;
export const SLOW_START_MS = 2000;

// Waits for <profile>/DevToolsActivePort and returns { port, ms }. exited() says whether the browser has stopped
// (then it throws at once); name is the browser in the error.
export async function waitForDevToolsPort(profile, { name = 'the browser', limitMs = CHROME_START_MS, stepMs = 100, exited = () => false } = {}) {
  const f = join(profile, 'DevToolsActivePort'), t0 = Date.now();
  for (;;) {
    if (existsSync(f)) {
      const port = readFileSync(f, 'utf8').split('\n')[0].trim() || null;
      if (port) return { port, ms: Date.now() - t0 };
    }
    const why = exited();
    if (why) throw new Error(`${name} stopped before it opened its debugging port (${why})`);
    if (Date.now() - t0 >= limitMs) throw new Error(`${name} did not open its debugging port in ${limitMs / 1000} s`);
    await sleep(stepMs);
  }
}

// Opens blocking-studio/stage/index.html?<query> and waits for window.stage.ready. Returns { evaluate, state, close }:
// evaluate(expression) runs in the page and returns its value (promises awaited); close() ends the browser, the
// server and the temporary profile. A static server for the repository serves the page, on 127.0.0.1 only.
export async function openStage({ query, chrome, swift = false, size = [1280, 720], timeoutMs = 60000 }) {
  if (typeof WebSocket !== 'function') throw new Error(`Node ${process.versions.node} has no built-in WebSocket: use Node 22 or newer`);
  const server = http.createServer((req, res) => {
    const path = resolve(REPO, '.' + decodeURIComponent(new URL(req.url, 'http://x').pathname));
    if (!path.startsWith(REPO + sep) || !existsSync(path) || !statSync(path).isFile()) { res.writeHead(404); return res.end(); }
    res.writeHead(200, { 'content-type': TYPES[extname(path)] || 'application/octet-stream', 'cache-control': 'no-store' });
    createReadStream(path).pipe(res);
  });
  await new Promise((ok) => server.listen(0, '127.0.0.1', ok));
  const port = server.address().port;
  const profile = mkdtempSync(join(tmpdir(), 'blocking-render-'));
  const flags = ['--headless=new', '--remote-debugging-port=0', `--user-data-dir=${profile}`, '--no-first-run',
    '--no-default-browser-check', '--hide-scrollbars', '--mute-audio', `--window-size=${size[0]},${size[1]}`, 'about:blank'];
  if (swift) flags.unshift('--use-angle=swiftshader', '--enable-unsafe-swiftshader');
  const browser = spawn(chrome, flags, { stdio: 'ignore' });
  let ws = null, exited = null;
  browser.on('exit', (code, signal) => { exited = signal ? `signal ${signal}` : `exit code ${code}`; });
  browser.on('error', (e) => { exited = e.message; });
  const close = async () => {
    try { ws && ws.close(); } catch {}
    try { browser.kill(); } catch {}
    server.close();
    await sleep(300);
    try { rmSync(profile, { recursive: true, force: true }); } catch {}
  };
  try {
    const { port: devPort, ms } = await waitForDevToolsPort(profile, { name: chrome, exited: () => exited });
    if (ms > SLOW_START_MS) console.error(`${chrome} opened its debugging port in ${(ms / 1000).toFixed(1)} s (the limit is ${CHROME_START_MS / 1000} s)`);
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
    await send('Page.navigate', { url: `http://127.0.0.1:${port}/blocking-studio/stage/index.html?${query}` });
    let state = null;
    for (let i = 0; i < timeoutMs / 100; i++) {
      await sleep(100);
      try { state = await evaluate('window.stage && { ready: window.stage.ready, error: window.stage.error, gpu: window.stage.gpu }'); } catch { state = null; }
      if (state && state.ready) break;
    }
    if (!state || !state.ready) throw new Error(`the stage did not load in ${timeoutMs / 1000} s (is the network up? Three.js comes from a CDN)`);
    if (state.error) throw new Error(`the stage could not load the shot: ${state.error}`);
    return { evaluate, state, close };
  } catch (e) { await close(); throw e; }
}
