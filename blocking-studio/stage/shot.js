// The shot file: what a blocking shot holds, how its keys are read at a time t, and the legend of its colours.
// Pure functions, no Three.js: the stage page draws with them and the tests run them under Node.
//
// A shot is a JSON object (see shots/window-point.json):
//   format    "blocking-shot/1"
//   fps       frames per second of the render (24 by default)
//   duration  seconds
//   size      [width, height] of the render, in pixels
//   set       objects of the scene: { name, shape, size, at, rot, color, means, keys }
//   actors    mannequins: { name, glb, color, means, keys, props, and their identity: id, group, identity, anatomy
//             (actors.js) }
//   camera    keys: { t, at, look, lens, ease, cut }
//   view      the view mode it renders in by default: NEUTRAL, IDENTITY, ANATOMY or HYBRID (modes.js)
//   markers   true to show the pivot markers (cues.js) in IDENTITY and HYBRID
// A key holds a time t and any of the channels it changes: at [x, y, z], rot [x, y, z] in degrees, yaw in degrees,
// pose { bone: [x, y, z] degrees }, look, lens (mm). A channel a key leaves out keeps its course from the keys around.
// Units are metres; y is up; a mannequin faces +z at yaw 0, and +x is its left.

import { validateIdentities } from './actors.js';
import { MODES } from './modes.js';

export const FORMAT = 'blocking-shot/1';
export const SHAPES = ['box', 'cylinder', 'sphere'];
export const EASES = ['inout', 'linear', 'in', 'out'];

const isNum = (x) => typeof x === 'number' && Number.isFinite(x);
const isVec = (x, n = 3) => Array.isArray(x) && x.length === n && x.every(isNum);

// Every problem in the shot, as "where: what". An empty list means the stage can play it.
export function validateShot(shot) {
  const errors = [];
  const err = (where, what) => errors.push(`${where}: ${what}`);
  if (!shot || typeof shot !== 'object') return ['shot: not an object'];
  if (shot.format !== FORMAT) err('format', `expected "${FORMAT}", got ${JSON.stringify(shot.format)}`);
  if (!isNum(shot.duration) || shot.duration <= 0) err('duration', 'a number of seconds above 0');
  if (shot.fps !== undefined && (!Number.isInteger(shot.fps) || shot.fps < 1 || shot.fps > 120)) err('fps', 'a whole number from 1 to 120');
  if (!isVec(shot.size, 2) || !shot.size.every((v) => Number.isInteger(v) && v >= 16 && v <= 4096)) err('size', '[width, height], whole pixels from 16 to 4096');
  const names = new Set();
  const named = (where, o) => {
    if (typeof o.name !== 'string' || !o.name) return err(where, 'a name');
    if (names.has(o.name)) err(where, `the name "${o.name}" is used twice`);
    names.add(o.name);
  };
  const keys = (where, list, channels) => {
    if (list === undefined) return;
    if (!Array.isArray(list)) return err(where, 'keys must be a list');
    let last = -Infinity;
    list.forEach((k, i) => {
      const w = `${where}.keys[${i}]`;
      if (!isNum(k.t)) return err(w, 'a time t');
      if (k.t < 0 || (isNum(shot.duration) && k.t > shot.duration)) err(w, `t=${k.t} is outside 0..${shot.duration}`);
      if (k.t < last) err(w, 'keys must be in time order');
      last = k.t;
      if (k.ease !== undefined && !EASES.includes(k.ease)) err(w, `ease is one of ${EASES.join(', ')}`);
      for (const c of Object.keys(k)) {
        if (['t', 'ease', 'cut'].includes(c)) continue;
        if (!channels.includes(c)) { err(w, `unknown channel "${c}" (here: ${channels.join(', ')})`); continue; }
        if (['at', 'rot', 'look'].includes(c) && !isVec(k[c])) err(w, `${c} is [x, y, z]`);
        if (['yaw', 'lens'].includes(c) && !isNum(k[c])) err(w, `${c} is a number`);
        if (c === 'lens' && isNum(k.lens) && (k.lens < 4 || k.lens > 600)) err(w, 'lens is in mm, from 4 to 600');
        if (c === 'pose') {
          if (!k.pose || typeof k.pose !== 'object') err(w, 'pose is { bone: [x, y, z] }');
          else for (const [b, v] of Object.entries(k.pose)) if (!isVec(v)) err(w, `pose.${b} is [x, y, z] in degrees`);
        }
      }
    });
  };
  const thing = (where, o) => {
    if (!SHAPES.includes(o.shape)) err(where, `shape is one of ${SHAPES.join(', ')}`);
    if (!isVec(o.size) || !o.size.every((v) => v > 0)) err(where, 'size is [x, y, z] in metres, above 0');
    if (o.at !== undefined && !isVec(o.at)) err(where, 'at is [x, y, z]');
    if (o.rot !== undefined && !isVec(o.rot)) err(where, 'rot is [x, y, z] in degrees');
    if (o.color !== undefined && !/^#[0-9a-f]{6}$/i.test(o.color)) err(where, 'color is #rrggbb');
  };
  (shot.set || []).forEach((o, i) => {
    const w = `set[${i}]${o && o.name ? ` (${o.name})` : ''}`;
    named(w, o); thing(w, o); keys(w, o.keys, ['at', 'rot']);
  });
  (shot.actors || []).forEach((a, i) => {
    const w = `actors[${i}]${a && a.name ? ` (${a.name})` : ''}`;
    named(w, a);
    if (typeof a.glb !== 'string' || !a.glb.endsWith('.glb')) err(w, 'glb is the path of a .glb file, relative to the stage page');
    if (a.color !== undefined && !/^#[0-9a-f]{6}$/i.test(a.color)) err(w, 'color is #rrggbb');
    if (!Array.isArray(a.keys) || !a.keys.length) err(w, 'at least one key, with where the actor stands');
    keys(w, a.keys, ['at', 'yaw', 'pose']);
    (a.props || []).forEach((p, j) => {
      const wp = `${w}.props[${j}]${p && p.name ? ` (${p.name})` : ''}`;
      named(wp, p); thing(wp, { ...p, at: p.offset });
      if (typeof p.bone !== 'string' || !p.bone) err(wp, 'bone is the name of the bone it follows');
    });
  });
  errors.push(...validateIdentities(shot));
  if (shot.view !== undefined && !MODES.includes(shot.view)) err('view', `one of ${MODES.join(', ')}`);
  if (shot.markers !== undefined && typeof shot.markers !== 'boolean') err('markers', 'true or false');
  if (!Array.isArray(shot.camera) || !shot.camera.length) err('camera', 'at least one key');
  else {
    keys('camera', shot.camera, ['at', 'look', 'lens']);
    for (const c of ['at', 'look']) if (!shot.camera.some((k) => k[c])) err('camera', `no key gives "${c}"`);
  }
  return errors;
}

export function ease(name, u) {
  u = Math.min(1, Math.max(0, u));
  switch (name) {
    case 'linear': return u;
    case 'in': return u * u;
    case 'out': return 1 - (1 - u) * (1 - u);
    default: return u * u * (3 - 2 * u);   // inout
  }
}

// Where a channel is at time t: the value of the key before (a), of the key after (b), and how far from a to b (u, eased).
// Before the first key that gives the channel, and after the last, it holds. A key with cut: true is a cut: the value
// before it holds until its time, then jumps. Returns null when no key gives the channel.
export function channelAt(keys, channel, t) {
  const ks = (keys || []).filter((k) => k[channel] !== undefined);
  if (!ks.length) return null;
  if (t <= ks[0].t) return { a: ks[0][channel], b: ks[0][channel], u: 0 };
  for (let i = 0; i < ks.length - 1; i++) {
    const A = ks[i], B = ks[i + 1];
    if (t < B.t) {
      if (B.cut || B.t === A.t) return { a: A[channel], b: A[channel], u: 0 };
      return { a: A[channel], b: B[channel], u: ease(A.ease, (t - A.t) / (B.t - A.t)) };
    }
  }
  const last = ks[ks.length - 1][channel];
  return { a: last, b: last, u: 0 };
}

export const lerp = (a, b, u) => a + (b - a) * u;
export const lerpVec = (a, b, u) => a.map((x, i) => lerp(x, b[i], u));

// The bones a shot poses at some key, so the stage can rest every other bone.
export function posedBones(keys) {
  const s = new Set();
  for (const k of keys || []) for (const b of Object.keys(k.pose || {})) s.add(b);
  return [...s];
}

// The times of the frames: frame i is at i / fps, up to the end of the shot.
export function frameTimes(shot) {
  const fps = shot.fps || 24, n = Math.round(shot.duration * fps);
  return Array.from({ length: n }, (_, i) => +(i / fps).toFixed(6));
}

// A plain colour name, for the legend a prompt quotes ("red mannequin = the woman").
export function colorName(hex) {
  const n = parseInt(hex.slice(1), 16), r = (n >> 16) / 255, g = ((n >> 8) & 255) / 255, b = (n & 255) / 255;
  const max = Math.max(r, g, b), min = Math.min(r, g, b), l = (max + min) / 2, d = max - min;
  const s = d === 0 ? 0 : d / (1 - Math.abs(2 * l - 1));
  if (s < 0.18 || d < 0.08) return l < 0.15 ? 'black' : l > 0.85 ? 'white' : l < 0.4 ? 'dark grey' : l > 0.65 ? 'light grey' : 'grey';
  let h = max === r ? ((g - b) / d) % 6 : max === g ? (b - r) / d + 2 : (r - g) / d + 4;
  h = (h * 60 + 360) % 360;
  if (l < 0.12) return 'black';
  if ((h < 15 || h >= 345)) return l > 0.7 ? 'pink' : 'red';
  if (h < 40) return l < 0.35 ? 'brown' : 'orange';
  if (h < 70) return l < 0.3 ? 'olive' : 'yellow';
  if (h < 160) return 'green';
  if (h < 200) return 'cyan';
  if (h < 255) return 'blue';
  if (h < 290) return 'purple';
  return l > 0.7 ? 'pink' : 'magenta';
}

const SHAPE_WORD = { box: 'box', cylinder: 'cylinder', sphere: 'ball' };

// The legend of the shot: one line per object that says what it stands for. A prompt quotes it, so the model reads
// each coloured block as the real thing and never copies the block.
// In a view mode other than NEUTRAL the actors' lines say the colours that mode paints. names (actors.js paletteNames):
// the palette's own name for an identity colour, which tells twelve colours apart where a hue family cannot.
export function legend(shot, mode = 'NEUTRAL', names = null) {
  const lines = [];
  const actorWords = (a) => {
    const own = a.identity ? (names && names.get(a.identity.color.toUpperCase())) || colorName(a.identity.color) : null;
    // in IDENTITY and HYBRID the body carries its plates (the number) and its bands: the legend names them
    const tag = a.identity ? ` (${a.id || 'no id'}: number ${a.identity.number} on chest and back, ${own} bands)` : a.id ? ` (${a.id})` : '';
    if (mode === 'IDENTITY' && own) return `${own} mannequin "${a.name}"${tag}`;
    if (mode === 'ANATOMY') return `mannequin "${a.name}"${a.id ? ` (${a.id})` : ''} coloured by body segment, warm on its right, cool on its left`;
    if (mode === 'HYBRID') return `mannequin "${a.name}"${tag} coloured by body segment${own ? `, with ${own} joints` : ''}`;
    return `${a.color ? colorName(a.color) + ' ' : ''}mannequin "${a.name}"`;
  };
  for (const a of shot.actors || []) {
    if (a.means) lines.push(`${actorWords(a)} = ${a.means}`);
    for (const p of a.props || []) if (p.means) lines.push(`${p.color ? colorName(p.color) + ' ' : ''}${SHAPE_WORD[p.shape]} on ${a.name}'s ${p.bone} = ${p.means}`);
  }
  for (const o of shot.set || []) if (o.means) lines.push(`${o.color ? colorName(o.color) + ' ' : ''}${SHAPE_WORD[o.shape]} "${o.name}" = ${o.means}`);
  return lines;
}
