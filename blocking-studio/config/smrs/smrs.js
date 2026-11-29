// The SMRS anatomy map, read from its versioned file (humanoid_v1.json): which segment a bone, a generated piece or a
// material stands for, and its colour. Pure functions, no Three.js: the stage and the tests use the same ones.
// A segment is never inferred from a colour or a display name; only from the bone (the rig is the contract).

export const SCHEMA = 'smrs/1';
export const JOINTS = 'JOINTS';
const HEX = /^#[0-9A-F]{6}$/;

// Every problem in a map, as "where: what". An empty list means the map can be used.
export function validateMap(map) {
  const errors = [];
  const err = (where, what) => errors.push(`${where}: ${what}`);
  if (!map || typeof map !== 'object') return ['map: not an object'];
  if (map.schema !== SCHEMA) err('schema', `expected "${SCHEMA}"`);
  if (typeof map.id !== 'string' || !map.id) err('id', 'a name such as HUMANOID_V1');
  if (!Number.isInteger(map.version) || map.version < 1) err('version', 'a whole number from 1');
  if (!['+X', '-X', '+Y', '-Y', '+Z', '-Z'].includes(map.front_axis)) err('front_axis', 'one of +X -X +Y -Y +Z -Z');
  const ids = new Set(), bones = new Map(), colors = new Map();
  const color = (where, c) => {
    if (typeof c !== 'string' || !HEX.test(c)) return err(where, 'color is #RRGGBB, upper case');
    if (colors.has(c)) err(where, `color ${c} is already ${colors.get(c)}'s`);
    colors.set(c, where);
  };
  if (!Array.isArray(map.segments) || !map.segments.length) err('segments', 'a list of segments');
  for (const [i, s] of (map.segments || []).entries()) {
    const w = `segments[${i}]${s && s.id ? ` (${s.id})` : ''}`;
    if (typeof s.id !== 'string' || !/^[A-Z][A-Z_]*$/.test(s.id)) err(w, 'id is UPPER_CASE');
    else if (ids.has(s.id) || s.id === JOINTS) err(w, `id ${s.id} is used twice`);
    ids.add(s.id);
    color(w, s.color);
    if (!Array.isArray(s.bones) || !s.bones.length) err(w, 'bones is a list of the bones that move it');
    for (const b of s.bones || []) {
      if (bones.has(b)) err(w, `bone ${b} is already in ${bones.get(b)}`);
      bones.set(b, s.id);
    }
    if (/_R$/.test(s.id || '') && !(map.segments || []).some((t) => t.id === s.id.replace(/_R$/, '_L'))) err(w, 'a right segment needs its left twin');
  }
  for (const [alias, target] of Object.entries(map.aliases || {})) {
    if (ids.has(alias)) err(`aliases.${alias}`, 'is also a segment');
    if (!ids.has(target)) err(`aliases.${alias}`, `points to ${target}, which is not a segment`);
  }
  if (!map.joints || typeof map.joints !== 'object') err('joints', 'the joints\' color, materials and pieces');
  else {
    color('joints', map.joints.color);
    if (!Array.isArray(map.joints.materials)) err('joints.materials', 'a list of material names');
    if (!Array.isArray(map.joints.pieces)) err('joints.pieces', 'a list of generated piece names');
  }
  for (const b of map.no_segment || []) if (bones.has(b)) err('no_segment', `${b} is also in ${bones.get(b)}`);
  return errors;
}

// A map ready to answer: throws with every problem when the file is not valid.
export function loadMap(map) {
  const errors = validateMap(map);
  if (errors.length) throw new Error(`the SMRS map has ${errors.length} problem(s):\n  ${errors.join('\n  ')}`);
  const byBone = new Map(), byId = new Map();
  for (const s of map.segments) { byId.set(s.id, s); for (const b of s.bones) byBone.set(b, s.id); }
  return { map, byBone, byId, noSegment: new Set(map.no_segment || []), jointPieces: new Set(map.joints.pieces), jointMaterials: new Set(map.joints.materials) };
}

// The canonical ID of an ID or an alias (SHOULDER_R → UPPER_ARM_R); undefined when unknown.
export function resolveId(m, id) {
  if (id === JOINTS || m.byId.has(id)) return id;
  return (m.map.aliases || {})[id];
}

// The segment a bone moves: its ID, null for a bone that carries no segment, undefined for a bone the map does not know.
export function segmentOfBone(m, bone) {
  if (m.byBone.has(bone)) return m.byBone.get(bone);
  return m.noSegment.has(bone) ? null : undefined;
}

// The segment of a generated piece (generator.js pieces[]: { name, bone }): a joint piece by its name, any other by its bone.
export function segmentOfPiece(m, piece) {
  return m.jointPieces.has(piece.name) ? JOINTS : segmentOfBone(m, piece.bone);
}

// The segment of a modelled mannequin's vertex: the joint material by its name, any other by the vertex's bone.
export function segmentOfVertex(m, materialName, bone) {
  return m.jointMaterials.has(materialName) ? JOINTS : segmentOfBone(m, bone);
}

export function colorOf(m, id) {
  const r = resolveId(m, id);
  if (r === JOINTS) return m.map.joints.color;
  return r ? m.byId.get(r).color : undefined;
}
