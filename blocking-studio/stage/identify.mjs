#!/usr/bin/env node
// The actors' identities in a shot file (SAIS, #196): prints each actor's id, group and markings, and with --write
// gives the ones that have none a persistent identity, in the file, without reformatting it.
//
//   node blocking-studio/stage/identify.mjs blocking-studio/stage/shots/window-point.json [--write]
//
// An identity given only in memory (the stage does that for a file without ids) lasts until the next load; written
// here, it stays. Ids already in the file are never changed. Node 18 or newer, no dependency.
import { readFileSync, writeFileSync } from 'node:fs';
import { fileURLToPath } from 'node:url';
import { dirname, join } from 'node:path';
import { identify, validatePalette, validateIdentities } from './actors.js';

const args = process.argv.slice(2), file = args.find((a) => !a.startsWith('--')), write = args.includes('--write');
if (!file) { console.error('usage: identify.mjs SHOT.json [--write]'); process.exit(1); }
const palette = JSON.parse(readFileSync(join(dirname(fileURLToPath(import.meta.url)), '..', 'config', 'sais', 'identity_v1.json'), 'utf8'));
const perr = validatePalette(palette);
if (perr.length) { console.error(`identity_v1.json: ${perr.join('; ')}`); process.exit(1); }

const text = readFileSync(file, 'utf8'), shot = JSON.parse(text);
const before = validateIdentities(shot);
if (before.length) { console.error(`${file}:\n  ${before.join('\n  ')}`); process.exit(1); }
const done = identify(shot, palette);
const missing = (shot.actors || []).map((a, i) => [a, done.actors[i]]).filter(([a, b]) => ['id', 'group', 'identity', 'anatomy'].some((k) => a[k] === undefined && b[k] !== undefined));

for (const a of done.actors || []) {
  const fresh = missing.some(([, b]) => b === a);
  console.log(`${a.id}  ${a.group}  ${a.identity.color} ${a.identity.symbol} ${a.identity.number}  "${a.name}"${fresh ? (write ? '  (written now)' : '  (not in the file: --write keeps it)') : ''}`);
}
if (!write || !missing.length) process.exit(0);

// insert the missing fields after each actor's "name" line, at its indent; names are unique in a valid shot
let out = text;
for (const [orig, full] of missing) {
  const re = new RegExp(`^([ \\t]*)("name"\\s*:\\s*${JSON.stringify(orig.name).replace(/[.*+?^${}()|[\]\\]/g, '\\$&')}\\s*,)[ \\t]*$`, 'm');
  const m = out.match(re);
  if (!m) { console.error(`${file}: could not find the line "name": "${orig.name}", alone on its line; add the identity by hand`); process.exit(1); }
  const ind = m[1], add = [];
  const top = ['id', 'group', 'anatomy'].filter((k) => orig[k] === undefined).map((k) => `${JSON.stringify(k)}: ${JSON.stringify(full[k])}`);
  if (top.length) add.push(ind + top.join(', ') + ',');
  if (orig.identity === undefined) {
    const { color, symbol, number } = full.identity;
    add.push(`${ind}"identity": { "color": ${JSON.stringify(color)}, "symbol": ${JSON.stringify(symbol)}, "number": ${JSON.stringify(number)} },`);
  }
  out = out.replace(re, `${m[0]}\n${add.join('\n')}`);
}
// the file must say exactly what identify() said, and nothing else may have moved
const canon = (x) => (Array.isArray(x) ? x.map(canon) : x && typeof x === 'object' ? Object.fromEntries(Object.keys(x).sort().map((k) => [k, canon(x[k])])) : x);
const reread = JSON.parse(out);
if (JSON.stringify(canon(reread)) !== JSON.stringify(canon(done))) { console.error(`${file}: the edited file would not match; nothing written`); process.exit(1); }
writeFileSync(file, out);
console.log(`${file}: ${missing.length} actor(s) identified`);
