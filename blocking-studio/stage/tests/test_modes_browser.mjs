// The view modes in a real browser (#197): a round trip through the four modes changes no transform, bone or camera,
// NEUTRAL comes back with its very materials and the same pixels, and the materials a mode made are disposed of.
// Needs Google Chrome or Chromium and the network (Three.js comes from a CDN); skipped when no browser is found.
//   node --test blocking-studio/stage/tests/test_modes_browser.mjs     (CI=1 draws on the CPU, with SwiftShader)
import { test } from 'node:test';
import assert from 'node:assert/strict';
import { findChrome, openStage } from '../browser.mjs';
import { MODES } from '../modes.js';

const chrome = findChrome();
const T = 3.8;

test('a round trip through the view modes changes no pose, camera or NEUTRAL material', { skip: !chrome && 'no Chrome or Chromium found', timeout: 120000 }, async () => {
  const page = await openStage({ query: 'render=1&shot=shots%2Fwindow-point.json', chrome, swift: !!process.env.CI });
  try {
    const at = (expr) => page.evaluate(`(() => { const s = window.stage; ${expr} })()`);
    assert.equal(await at('return s.mode'), 'NEUTRAL');
    const base = await at(`s.renderAt(${T}); return { snap: s.snapshot(), frame: s.frame(${T}), resources: s.resources(), intact: s.neutralIntact() }`);
    assert.equal(base.intact, true);
    const frames = {};
    for (const m of [...MODES.slice(1), 'NEUTRAL', ...MODES.slice(1).reverse(), 'NEUTRAL']) {
      const r = await at(`const m = s.setViewMode('${m}'); return { m, snap: s.snapshot(), frame: s.frame(${T}), resources: s.resources(), legend: s.legend[0] }`);
      assert.equal(r.m, m);
      assert.deepEqual(r.snap, base.snap, `${m} moved something`);
      if (m === 'NEUTRAL') {
        assert.equal(r.frame, base.frame, 'NEUTRAL after a round trip is not the same frame');
        assert.equal(r.resources, base.resources, 'a mode left materials behind');
        assert.equal(await at('return s.neutralIntact()'), true);
      } else {
        assert.notEqual(r.frame, base.frame, `${m} looks like NEUTRAL`);
        assert.ok(r.resources > base.resources, `${m} made no material`);
        if (frames[m]) assert.equal(r.frame, frames[m], `${m} is not the same twice`);
        frames[m] = r.frame;
      }
    }
    assert.equal(new Set(Object.values(frames)).size, 3, 'the three coloured modes look alike');
    // removing an actor in a coloured mode disposes of the materials made for it too
    const gone = await at(`s.setViewMode('HYBRID'); const before = s.resources(); const freed = s.removeActor('ACTOR_01'); return { before, freed, after: s.resources() }`);
    assert.ok(gone.freed > 0);
    assert.equal(gone.after, gone.before - gone.freed);
  } finally { await page.close(); }
});
