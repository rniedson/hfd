// Checks the actor palette (#199): the smallest CIEDE2000 difference between two palette colours, with normal vision
// and with each simulated colour-vision deficiency, and between a palette colour and an SMRS segment colour (HYBRID
// paints both). Fails under the palette's own "check" thresholds.
//
//   node blocking-studio/config/sais/palette_check.mjs [palette.json] [--sheet out.html]
//
// --sheet writes a page with the swatches as each vision sees them, for a person to look at. No dependency.
import { readFileSync, writeFileSync } from 'node:fs';
import { dirname, join, resolve } from 'node:path';
import { fileURLToPath } from 'node:url';
import { VISIONS, closestPair, deltaE, hexAs } from './color.js';

const HERE = dirname(fileURLToPath(import.meta.url));
export const DEFICIENCIES = VISIONS.filter((v) => v !== 'normal');

// { visions: { normal: { min, a, b }, protanopia: …, … }, smrs: { min, color, segment }, failures: [text] }
export function checkPalette(palette, smrsMap) {
  const colors = palette.palette.map((e) => e.color), name = (c) => palette.palette.find((e) => e.color === c)?.name ?? c;
  const visions = Object.fromEntries(VISIONS.map((v) => [v, closestPair(colors, v)]));
  let smrs = { min: Infinity, color: null, segment: null };
  for (const c of colors) for (const s of smrsMap.segments) {
    const d = deltaE(c, s.color);
    if (d < smrs.min) smrs = { min: d, color: c, segment: s.id };
  }
  const t = palette.check || {}, failures = [];
  const under = (what, got, need, detail) => { if (typeof need === 'number' && got < need) failures.push(`${what}: ${got.toFixed(1)} < ${need} (${detail})`); };
  under('normal vision', visions.normal.min, t.normal, `${name(visions.normal.a)} and ${name(visions.normal.b)}`);
  for (const v of DEFICIENCIES) under(v, visions[v].min, t.deficiency, `${name(visions[v].a)} and ${name(visions[v].b)}`);
  under('against SMRS', smrs.min, t.smrs, `${name(smrs.color)} and segment ${smrs.segment}`);
  if (!palette.check) failures.push('the palette has no "check" thresholds');
  return { visions, smrs, failures };
}

export function sheet(palette, result) {
  const rows = VISIONS.map((v) => `<tr><th>${v}<br><small>closest pair ${result.visions[v].min.toFixed(1)}</small></th>${palette.palette.map((e) =>
    `<td><div class="sw" style="background:${hexAs(e.color, v)}"></div>${v === 'normal' ? `${e.name}<br><code>${e.color}</code>` : ''}</td>`).join('')}</tr>`).join('\n');
  return `<!doctype html><meta charset="utf-8"><title>Actor palette check</title>
<style>body{font:14px system-ui,sans-serif;margin:24px;background:#DFE3E7;color:#1D2329}table{border-collapse:collapse}th{text-align:left;padding:8px 12px 8px 0;white-space:nowrap}
td{padding:6px;text-align:center;font-size:12px;vertical-align:top}.sw{width:64px;height:64px;border-radius:8px;margin:0 auto 4px}</style>
<h1>Actor palette: ${palette.palette.length} colours, CIEDE2000</h1>
<p>Each row is the palette as that vision sees it (Machado et al. 2009, severity 1). Thresholds: normal ${palette.check?.normal}, each deficiency ${palette.check?.deficiency}, against the HYBRID segments ${palette.check?.smrs} (closest: ${result.smrs.min.toFixed(1)}).</p>
<table>${rows}</table>`;
}

if (process.argv[1] && resolve(process.argv[1]) === fileURLToPath(import.meta.url)) {
  const args = process.argv.slice(2), at = args.indexOf('--sheet'), out = at >= 0 ? args.splice(at, 2)[1] : null;
  const file = args[0] || join(HERE, 'identity_v1.json');
  const palette = JSON.parse(readFileSync(file, 'utf8'));
  const smrsMap = JSON.parse(readFileSync(join(HERE, '..', 'smrs', 'humanoid_v1.json'), 'utf8'));
  const r = checkPalette(palette, smrsMap), name = (c) => palette.palette.find((e) => e.color === c)?.name ?? c;
  console.log(`${file}: ${palette.palette.length} colours, smallest CIEDE2000 difference`);
  for (const v of VISIONS) console.log(`  ${v.padEnd(13)} ${r.visions[v].min.toFixed(1).padStart(5)}  ${name(r.visions[v].a)} and ${name(r.visions[v].b)}`);
  console.log(`  ${'against SMRS'.padEnd(13)} ${r.smrs.min.toFixed(1).padStart(5)}  ${name(r.smrs.color)} and segment ${r.smrs.segment}`);
  if (out) { writeFileSync(out, sheet(palette, r)); console.log(`sheet: ${out}`); }
  if (r.failures.length) { for (const f of r.failures) console.error(`FAIL ${f}`); process.exit(1); }
  console.log('ok');
}
