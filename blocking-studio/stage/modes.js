// The view modes (#197): how the same actors look, never where they are or how they move. Pure, no Three.js: what each
// mode paints, decided here; paint.js applies it on the stage and in the viewer.
//
//   NEUTRAL   the look the stage builds: the shot's colour for the actor, else gray. Its materials are kept, and come
//             back as the very same objects.
//   IDENTITY  each actor in its own SAIS colour, blocks and joints alike: who is who, in groups and wide shots.
//   ANATOMY   every vertex in the colour of its SMRS segment, warm right and cool left; joints in the joints' gray.
//   HYBRID    ANATOMY, with the joints in the actor's colour. The bands, symbols and markers come with #198.

export const MODES = ['NEUTRAL', 'IDENTITY', 'ANATOMY', 'HYBRID'];
export const DEFAULT_MODE = 'NEUTRAL';

export const isMode = (m) => MODES.includes(m);

// The mode to use: the one asked for (a URL or a command line), else the shot's "view", else NEUTRAL.
export function pickMode(asked, shot) {
  const m = asked ? String(asked).toUpperCase() : (shot && shot.view) || DEFAULT_MODE;
  if (!isMode(m)) throw new Error(`unknown view mode "${asked ?? shot.view}": one of ${MODES.join(', ')}`);
  return m;
}

// What one mesh of an actor gets in a mode. joint: whether it is the GLB's joint material (SMRS map, joints.materials).
//   { kind: 'base' }            the material the stage built (NEUTRAL)
//   { kind: 'color', color }    one solid colour, made for this actor
//   { kind: 'vertex' }          the colour of each vertex's segment, the same for every actor (shared)
export function planFor(mode, { joint, identityColor, jointsColor }) {
  switch (mode) {
    case 'NEUTRAL': return { kind: 'base' };
    case 'IDENTITY': return { kind: 'color', color: identityColor };
    case 'ANATOMY': return joint ? { kind: 'color', color: jointsColor, shared: true } : { kind: 'vertex' };
    case 'HYBRID': return joint ? { kind: 'color', color: identityColor } : { kind: 'vertex' };
    default: throw new Error(`unknown view mode "${mode}"`);
  }
}
