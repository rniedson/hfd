// The editor page's hands (index.html): the block it starts from, and the completion of a block it is handed.
//
// The page's controls read every field of the block they keep: mode, level, mirror, and each side's pose and
// grip_radius_m. The Hand DNA lets a valid block leave them out (a mirror's copied side, a side with only a pose, no
// mode or level), so the page completes a block before it keeps it, with the fields of DEFAULT_HANDS. The completion
// builds the same hands (a copied side is replaced by the source side in any case); it repairs nothing: a block the
// validator refuses is kept as given, and the generator's errors say why.
import { validateHands } from './hands/index.js';

const clone = (o) => JSON.parse(JSON.stringify(o));

// the block the page starts from
export const DEFAULT_HANDS = Object.freeze({ mode: null, level: null, mirror: 'none',
  left: Object.freeze({ pose: 'HP01', grip_radius_m: null }), right: Object.freeze({ pose: 'HP01', grip_radius_m: null }) });

// A copy of a Hand DNA block with every field the page's controls read: mode, level and mirror as DEFAULT_HANDS has
// them when left out, grip_radius_m null on a side without one, and a mirror's copied side, when left out, a copy of
// the source side. A block validateHands refuses comes back as a plain copy, unchanged.
export function completeHands(spec) {
  const s = clone(spec);
  if (!validateHands(s).ok) return s;
  const out = { mode: DEFAULT_HANDS.mode, level: DEFAULT_HANDS.level, mirror: DEFAULT_HANDS.mirror, ...s };
  for (const side of ['left', 'right']) if (out[side] && !('grip_radius_m' in out[side])) out[side] = { ...out[side], grip_radius_m: null };
  const source = out.mirror === 'right_to_left' ? 'right' : out.mirror === 'left_to_right' ? 'left' : null;
  const target = source === 'right' ? 'left' : 'right';
  if (source && !out[target]) out[target] = clone(out[source]);
  return out;
}

// The hand level a block lands on at the page's level of detail (LOD 1), and the options every generate() of the page
// gets: the block, and the level 1 variant only where the hands are at level 1.
// where a mode lands at LOD 1 when the level is left null (generator.js)
const MODE_LEVEL = { articulated: 0, preset: 1, simplified: 2 };
export const handLevelOf = (hands) => hands.level ?? (hands.mode === null ? 1 : MODE_LEVEL[hands.mode]);
export const handOptionsOf = (hands, variant) => ({ hands: clone(hands), handVariant: handLevelOf(hands) === 1 ? variant : null });
