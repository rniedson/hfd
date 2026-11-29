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
//   --mode MODE      NEUTRAL, IDENTITY, ANATOMY or HYBRID (default: the shot's "view", else NEUTRAL)
//   --markers        show the pivot markers (in IDENTITY and HYBRID)
// The shot path is relative to blocking-studio/stage/. Three.js comes from the jsDelivr CDN, so the machine needs the
// network, as the viewer does. Out: frames/f_0000.png…, shot.mp4 (H.264, the shot's fps), legend.txt, report.json.
import { spawnSync } from 'node:child_process';
import { mkdirSync, readdirSync, readFileSync, writeFileSync, existsSync } from 'node:fs';
import { join, resolve, sep } from 'node:path';
import { fileURLToPath } from 'node:url';
import { frameTimes, validateShot } from './shot.js';
import { MODES } from './modes.js';
import { STAGE, REPO, findChrome, openStage } from './browser.mjs';

const die = (msg, code = 1) => { console.error(`render_shot: ${msg}`); process.exit(code); };

const args = process.argv.slice(2);
let shotPath = null, out = null, chrome = process.env.CHROME || null, swift = false, mode = null, markers = false;
const stills = [];
for (let i = 0; i < args.length; i++) {
  const a = args[i];
  if (a === '--out') out = args[++i];
  else if (a === '--still') stills.push(Number(args[++i]));
  else if (a === '--chrome') chrome = args[++i];
  else if (a === '--swiftshader') swift = true;
  else if (a === '--mode') mode = String(args[++i] || '').toUpperCase();
  else if (a === '--markers') markers = true;
  else if (a === '-h' || a === '--help') { console.log(readFileSync(fileURLToPath(import.meta.url), 'utf8').split('\n').slice(1, 19).map((l) => l.replace(/^\/\/ ?/, '')).join('\n')); process.exit(0); }
  else if (!shotPath && !a.startsWith('--')) shotPath = a;
  else die(`unknown option: ${a} (see --help)`);
}
if (!shotPath || !out) die('usage: render_shot.mjs SHOT.json --out DIR [--still T] (see --help)');
if (mode !== null && !MODES.includes(mode)) die(`--mode is one of ${MODES.join(', ')}`);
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

chrome = findChrome(chrome);
if (!chrome) die('no Chrome or Chromium found: pass --chrome PATH or set CHROME');

const rel = shotFile.slice(STAGE.length + 1).split(sep).join('/');
let page = null;
const finish = async (code) => { if (page) await page.close(); process.exit(code); };
const fail = (msg) => { console.error(`render_shot: ${msg}`); return finish(1); };

try {
  page = await openStage({ query: `render=1&shot=${encodeURIComponent(rel)}${mode ? `&mode=${mode}` : ''}${markers ? '&markers=1' : ''}`, chrome, swift, size: shot.size });
  const state = page.state, evaluate = page.evaluate;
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
    mode: await evaluate('window.stage.mode'), markers: await evaluate('window.stage.markers'), seconds: +((Date.now() - started) / 1000).toFixed(1), gpu: state.gpu, chrome, notes: [] };
  if (!Number.isInteger(shot.duration)) report.notes.push('the duration is not a whole number of seconds; video models take whole seconds, so the reference will not match the generation');
  if (!stills.length) {
    const mp4 = join(out, 'shot.mp4');
    const ff = spawnSync('ffmpeg', ['-v', 'error', '-y', '-framerate', String(shot.fps || 24), '-i', join(out, 'frames', 'f_%04d.png'),
      '-c:v', 'libx264', '-pix_fmt', 'yuv420p', '-crf', '18', '-movflags', '+faststart', mp4], { encoding: 'utf8' });
    if (ff.error || ff.status !== 0) report.notes.push(`no MP4: ffmpeg ${ff.error ? 'is not on the PATH' : 'failed: ' + ff.stderr.trim().slice(-300)}`);
    else report.mp4 = 'shot.mp4';
  } else report.stills = files;
  writeFileSync(join(out, 'report.json'), JSON.stringify(report, null, 2) + '\n');
  console.log(`rendered ${files.length} frame(s) of ${rel}, ${report.mode}, in ${report.seconds} s on ${state.gpu}`);
  console.log(`out: ${out}${report.mp4 ? ' (shot.mp4)' : ''}`);
  for (const n of report.notes) console.log(`note: ${n}`);
  await finish(0);
} catch (e) { await fail(e.message || String(e)); }
