// Colour science for the actor palette (#199), pure and without dependencies: sRGB to CIELAB (D65), the CIEDE2000
// difference, and colour-vision deficiency simulated with the matrices of Machado, Oliveira and Fernandes (2009),
// severity 1.0, applied in linear RGB.

export function hexToRgb(hex) {
  if (!/^#[0-9a-fA-F]{6}$/.test(hex)) throw new Error(`not a #RRGGBB colour: ${hex}`);
  const n = parseInt(hex.slice(1), 16);
  return [(n >> 16) / 255, ((n >> 8) & 255) / 255, (n & 255) / 255];
}
export const toLinear = (c) => (c <= 0.04045 ? c / 12.92 : ((c + 0.055) / 1.055) ** 2.4);
export const fromLinear = (c) => (c <= 0.0031308 ? 12.92 * c : 1.055 * c ** (1 / 2.4) - 0.055);
const clamp01 = (v) => Math.min(1, Math.max(0, v));

// linear RGB → CIELAB, D65 white
export function linearToLab([r, g, b]) {
  const x = (0.4124564 * r + 0.3575761 * g + 0.1804375 * b) / 0.95047;
  const y = 0.2126729 * r + 0.7151522 * g + 0.072175 * b;
  const z = (0.0193339 * r + 0.119192 * g + 0.9503041 * b) / 1.08883;
  const f = (t) => (t > 216 / 24389 ? Math.cbrt(t) : (24389 / 27 * t + 16) / 116);
  const fx = f(x), fy = f(y), fz = f(z);
  return [116 * fy - 16, 500 * (fx - fy), 200 * (fy - fz)];
}
export const hexToLab = (hex) => linearToLab(hexToRgb(hex).map(toLinear));

// Machado et al. (2009), severity 1.0, on linear RGB
export const CVD = {
  protanopia: [[0.152286, 1.052583, -0.204868], [0.114503, 0.786281, 0.099216], [-0.003882, -0.048116, 1.051998]],
  deuteranopia: [[0.367322, 0.860646, -0.227968], [0.280085, 0.672501, 0.047413], [-0.01182, 0.04294, 0.968881]],
  tritanopia: [[1.255528, -0.076749, -0.178779], [-0.078411, 0.930809, 0.147602], [0.004733, 0.691367, 0.3039]],
};
export const VISIONS = ['normal', ...Object.keys(CVD)];

// The colour as seen with a vision ('normal' or a key of CVD), in CIELAB
export function labAs(hex, vision = 'normal') {
  const lin = hexToRgb(hex).map(toLinear);
  if (vision === 'normal') return linearToLab(lin);
  const M = CVD[vision];
  if (!M) throw new Error(`unknown vision "${vision}": one of ${VISIONS.join(', ')}`);
  return linearToLab(M.map((row) => clamp01(row[0] * lin[0] + row[1] * lin[1] + row[2] * lin[2])));
}
// The colour as seen with a vision, as #RRGGBB (for a sheet a person looks at)
export function hexAs(hex, vision) {
  const lin = hexToRgb(hex).map(toLinear), M = CVD[vision];
  const out = vision === 'normal' ? lin : M.map((row) => clamp01(row[0] * lin[0] + row[1] * lin[1] + row[2] * lin[2]));
  return '#' + out.map((c) => Math.round(clamp01(fromLinear(c)) * 255).toString(16).padStart(2, '0')).join('').toUpperCase();
}

// CIEDE2000 (Sharma, Wu and Dalal 2005), kL = kC = kH = 1
export function deltaE2000([L1, a1, b1], [L2, a2, b2]) {
  const rad = Math.PI / 180, C1 = Math.hypot(a1, b1), C2 = Math.hypot(a2, b2), Cm = (C1 + C2) / 2;
  const G = 0.5 * (1 - Math.sqrt(Cm ** 7 / (Cm ** 7 + 25 ** 7)));
  const a1p = (1 + G) * a1, a2p = (1 + G) * a2, C1p = Math.hypot(a1p, b1), C2p = Math.hypot(a2p, b2);
  const hp = (a, b) => (a === 0 && b === 0 ? 0 : (Math.atan2(b, a) / rad + 360) % 360);
  const h1p = hp(a1p, b1), h2p = hp(a2p, b2);
  const dLp = L2 - L1, dCp = C2p - C1p;
  let dhp = 0;
  if (C1p * C2p !== 0) { dhp = h2p - h1p; if (dhp > 180) dhp -= 360; else if (dhp < -180) dhp += 360; }
  const dHp = 2 * Math.sqrt(C1p * C2p) * Math.sin((dhp / 2) * rad);
  const Lm = (L1 + L2) / 2, Cmp = (C1p + C2p) / 2;
  let hm = h1p + h2p;
  if (C1p * C2p !== 0) hm = Math.abs(h1p - h2p) <= 180 ? hm / 2 : (hm + 360) / 2 - (hm >= 360 ? 360 : 0);
  const T = 1 - 0.17 * Math.cos((hm - 30) * rad) + 0.24 * Math.cos(2 * hm * rad) + 0.32 * Math.cos((3 * hm + 6) * rad) - 0.2 * Math.cos((4 * hm - 63) * rad);
  const dTheta = 30 * Math.exp(-(((hm - 275) / 25) ** 2));
  const RC = 2 * Math.sqrt(Cmp ** 7 / (Cmp ** 7 + 25 ** 7));
  const SL = 1 + (0.015 * (Lm - 50) ** 2) / Math.sqrt(20 + (Lm - 50) ** 2), SC = 1 + 0.045 * Cmp, SH = 1 + 0.015 * Cmp * T;
  const RT = -Math.sin(2 * dTheta * rad) * RC;
  return Math.sqrt((dLp / SL) ** 2 + (dCp / SC) ** 2 + (dHp / SH) ** 2 + RT * (dCp / SC) * (dHp / SH));
}
export const deltaE = (hexA, hexB, vision = 'normal') => deltaE2000(labAs(hexA, vision), labAs(hexB, vision));

// The closest pair of a list of colours, with a vision: { min, a, b }
export function closestPair(colors, vision = 'normal') {
  const labs = colors.map((c) => labAs(c, vision));
  let best = { min: Infinity, a: null, b: null };
  for (let i = 0; i < labs.length; i++) for (let j = i + 1; j < labs.length; j++) {
    const d = deltaE2000(labs[i], labs[j]);
    if (d < best.min) best = { min: d, a: colors[i], b: colors[j] };
  }
  return best;
}
