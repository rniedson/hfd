// SAIS, the actors' identities in a shot file (#196): who each actor is, apart from where it stands or when it was
// loaded. Pure functions, no Three.js: the stage, identify.mjs and the tests use the same ones.
//
// An actor of a shot file may carry:
//   id        "ACTOR_01": its persistent ID. Written once, never changed or reused, never Three.js's Object3D.uuid.
//   group     "GROUP_A": its group, for crowds.
//   identity  { color, symbol, number }: its markings. The colour + symbol + number signature is unique in the shot.
//   anatomy   "HUMANOID_V1": the SMRS map its parts are named by.
// identify() fills what is missing and keeps what is there; the functions below never mutate the shot they get.

export const ANATOMY = 'HUMANOID_V1';
const HEX = /^#[0-9A-F]{6}$/;

// Every problem in an identity palette (config/sais/identity_v1.json), as "where: what".
export function validatePalette(p) {
  const errors = [], err = (w, what) => errors.push(`${w}: ${what}`);
  if (!p || typeof p !== 'object') return ['palette: not an object'];
  if (p.schema !== 'sais/1') err('schema', 'expected "sais/1"');
  if (typeof p.actor_id !== 'string' || !/^[A-Z][A-Z0-9]*_$/.test(p.actor_id)) err('actor_id', 'a prefix such as ACTOR_');
  if (!Number.isInteger(p.number_digits) || p.number_digits < 1) err('number_digits', 'a whole number from 1');
  if (typeof p.default_group !== 'string' || !p.default_group) err('default_group', 'a name such as GROUP_A');
  if (!Array.isArray(p.palette) || !p.palette.length) return [...errors, 'palette: a list of { color, name, symbol }'];
  const colors = new Set(), symbols = new Set(), names = new Set();
  p.palette.forEach((e, i) => {
    if (!HEX.test(e.color || '')) err(`palette[${i}]`, 'color is #RRGGBB, upper case');
    if (typeof e.symbol !== 'string' || !e.symbol) err(`palette[${i}]`, 'a symbol');
    if (typeof e.name !== 'string' || !/^[a-z][a-z ]*[a-z]$/.test(e.name)) err(`palette[${i}]`, 'name is the colour in plain lower-case words, as the legend says it');
    else if (names.has(e.name)) err(`palette[${i}]`, `name ${e.name} is used twice: the legend could not tell the two apart`);
    if (colors.has(e.color)) err(`palette[${i}]`, `color ${e.color} is used twice`);
    if (symbols.has(e.symbol)) err(`palette[${i}]`, `symbol ${e.symbol} is used twice`);
    colors.add(e.color); symbols.add(e.symbol); names.add(e.name);
  });
  return errors;
}

// The palette's colour names, for the legend: #RRGGBB → name.
export const paletteNames = (p) => new Map((p && p.palette || []).map((e) => [e.color.toUpperCase(), e.name]));

// The markings of actor number n (1, 2, …): colour and symbol walk the palette so that the first palette² actors
// differ in both together; the number tells all of them apart.
export function markingsFor(palette, n) {
  const k = palette.palette.length, i = n - 1;
  return { color: palette.palette[i % k].color, symbol: palette.palette[(i + Math.floor(i / k)) % k].symbol,
    number: String(n).padStart(palette.number_digits, '0') };
}

const numberOf = (a) => (a.identity && /^\d+$/.test(a.identity.number || '') ? +a.identity.number : 0);
const idNumber = (palette, id) => (typeof id === 'string' && id.startsWith(palette.actor_id) && /^\d+$/.test(id.slice(palette.actor_id.length)) ? +id.slice(palette.actor_id.length) : 0);
const highest = (shot, palette) => Math.max(0, ...(shot.actors || []).flatMap((a) => [numberOf(a), idNumber(palette, a.id)]));
const copy = (x) => JSON.parse(JSON.stringify(x));

// The shot with every actor identified: an actor that has an id, a group, markings or an anatomy keeps them; a
// missing one gets the next number above every number already in the file, so nobody is renumbered.
export function identify(shot, palette) {
  const out = copy(shot);
  let next = highest(out, palette);
  for (const a of out.actors || []) {
    const taken = numberOf(a) || idNumber(palette, a.id);
    const n = taken || ++next;
    if (!a.id) a.id = palette.actor_id + String(n).padStart(palette.number_digits, '0');
    if (!a.group) a.group = palette.default_group;
    if (!a.identity) a.identity = markingsFor(palette, n);
    if (!a.anatomy) a.anatomy = ANATOMY;
  }
  return out;
}

// Every identity problem in a shot, as "where: what": ids and numbers used twice, two actors with one signature,
// malformed fields. Actors without an identity are fine here (identify gives them one).
export function validateIdentities(shot) {
  const errors = [], err = (w, what) => errors.push(`${w}: ${what}`);
  const ids = new Map(), numbers = new Map(), signatures = new Map();
  (shot.actors || []).forEach((a, i) => {
    const w = `actors[${i}]${a && a.name ? ` (${a.name})` : ''}`;
    if (a.id !== undefined) {
      if (typeof a.id !== 'string' || !/^[A-Z][A-Z0-9_]*$/.test(a.id)) err(w, 'id is UPPER_CASE, such as ACTOR_01');
      else if (ids.has(a.id)) err(w, `id ${a.id} is also ${ids.get(a.id)}'s`);
      ids.set(a.id, a.name);
    }
    if (a.group !== undefined && (typeof a.group !== 'string' || !/^[A-Z][A-Z0-9_]*$/.test(a.group))) err(w, 'group is UPPER_CASE, such as GROUP_A');
    if (a.anatomy !== undefined && typeof a.anatomy !== 'string') err(w, 'anatomy is the name of an SMRS map, such as HUMANOID_V1');
    if (a.identity === undefined) return;
    const { color, symbol, number } = a.identity || {};
    if (!HEX.test(color || '')) err(w, 'identity.color is #RRGGBB, upper case');
    if (typeof symbol !== 'string' || !symbol) err(w, 'identity.symbol is a name, such as circle');
    if (typeof number !== 'string' || !/^\d+$/.test(number)) err(w, 'identity.number is digits, as a string ("01")');
    else if (numbers.has(+number)) err(w, `identity.number ${number} is also ${numbers.get(+number)}'s`);
    else numbers.set(+number, a.name);
    const sig = `${color} ${symbol} ${number}`;
    if (signatures.has(sig)) err(w, `the signature ${sig} is also ${signatures.get(sig)}'s`);
    signatures.set(sig, a.name);
  });
  return errors;
}

export function getActorRecord(shot, id) {
  return (shot.actors || []).find((a) => a.id === id) || null;
}

// The shot with a copy of actor id added after it: the same GLB, keys and props, a new name (its props' too, since
// names are unique in a shot), a new id and new markings.
export function duplicateActor(shot, id, palette, name) {
  const base = identify(shot, palette), src = getActorRecord(base, id);
  if (!src) throw new Error(`no actor with id ${id}`);
  const names = new Set([...(base.actors || []), ...(base.set || []), ...(base.actors || []).flatMap((a) => a.props || [])].map((o) => o.name));
  const fresh = (wanted, stem) => { let n = wanted, k = 2; while (!n || names.has(n)) n = `${stem} ${k++}`; names.add(n); return n; };
  const dup = copy(src);
  delete dup.id; delete dup.identity;
  dup.name = fresh(name, src.name);
  for (const p of dup.props || []) p.name = fresh(null, p.name);
  base.actors.splice(base.actors.indexOf(src) + 1, 0, dup);
  return identify(base, palette);
}

// The shot without actor id; every other actor keeps its id, number and markings.
export function removeActor(shot, id) {
  const out = copy(shot);
  const i = (out.actors || []).findIndex((a) => a.id === id);
  if (i < 0) throw new Error(`no actor with id ${id}`);
  out.actors.splice(i, 1);
  return out;
}

// What the stage made for each actor (materials, geometries), so removing an actor or reloading the shot disposes
// of it. Anything with a dispose() method can be held.
export class Resources {
  constructor() { this.byActor = new Map(); }
  hold(actorId, ...things) {
    if (!this.byActor.has(actorId)) this.byActor.set(actorId, new Set());
    for (const t of things) this.byActor.get(actorId).add(t);
    return things[0];
  }
  count(actorId) { return actorId === undefined ? [...this.byActor.values()].reduce((n, s) => n + s.size, 0) : (this.byActor.get(actorId)?.size || 0); }
  release(actorId) {
    const held = this.byActor.get(actorId);
    if (!held) return 0;
    for (const t of held) t.dispose();
    this.byActor.delete(actorId);
    return held.size;
  }
  releaseAll() { let n = 0; for (const id of [...this.byActor.keys()]) n += this.release(id); return n; }
}
