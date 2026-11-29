// The cues on the body in a real browser (#198): every cue hangs from a bone and follows it, they show in IDENTITY
// and HYBRID only, and each view of the four fixed ones sees what it should: the face band and the sternum from the
// front, the spine dots from behind, the face band from both sides, the plates front and back.
// Needs Google Chrome or Chromium and the network; skipped when no browser is found. CI=1 draws on the CPU.
import { test } from 'node:test';
import assert from 'node:assert/strict';
import { findChrome, openStage } from '../browser.mjs';

const chrome = findChrome();
const ID = 'ACTOR_01';

test('cues: bound to bones, shown by mode, seen from the four fixed views, following the pose', { skip: !chrome && 'no Chrome or Chromium found', timeout: 180000 }, async () => {
  const page = await openStage({ query: 'render=1&shot=shots%2Fwindow-point.json', chrome, swift: !!process.env.CI });
  try {
    const ev = (x) => page.evaluate(`(() => { const s = window.stage; ${x} })()`);
    const count = await ev(`return s.cueCount('${ID}')`);
    assert.equal(count.boundToBones, true, 'a cue does not hang from a bone');
    assert.deepEqual(count.missing, [], `cues the body could not take: ${count.missing}`);
    assert.deepEqual({ band: count.band, plate: count.plate, face: count.face, sternum: count.sternum, spine: count.spine },
      { band: 9, plate: 2, face: 1, sternum: 1, spine: 4 });
    assert.ok(count.marker >= 13, `only ${count.marker} markers`);
    const all = 9 + 2 + 1 + 1 + 4;

    const visible = async (mode, markers) => ev(`s.setViewMode('${mode}'); s.setMarkers(${markers}); return s.cueCount('${ID}').visible`);
    assert.equal(await visible('NEUTRAL', true), 0, 'cues in NEUTRAL');
    assert.equal(await visible('ANATOMY', true), 0, 'cues in ANATOMY');
    assert.equal(await visible('IDENTITY', false), all);
    assert.equal(await visible('HYBRID', false), all);
    assert.equal(await visible('HYBRID', true), all + count.marker);

    for (const t of [0, 3.8]) {
      await ev(`s.setViewMode('IDENTITY'); s.setMarkers(false); s.renderAt(${t})`);
      const px = {};
      for (const v of ['front', 'back', 'left', 'right']) px[v] = await ev(`return s.cuePixels('${ID}', '${v}')`);
      const where = (v) => `t=${t} ${v}: ${JSON.stringify(px[v])}`;
      assert.ok(px.front.face >= 100 && px.front.sternum >= 30 && px.front.plate >= 400, where('front'));
      assert.ok(px.front.spine <= 15, where('front') + ' (sees the spine)');
      assert.ok(px.back.spine >= 60 && px.back.plate >= 400, where('back'));
      assert.ok(px.back.face <= 0.15 * px.front.face && px.back.sternum <= 15, where('back') + ' (sees the face or the sternum)');
      for (const v of ['left', 'right']) assert.ok(px[v].face >= 60 && px[v].band >= 400, where(v));
      for (const v of ['front', 'back', 'left', 'right']) assert.ok(px[v].band >= 400, where(v));
    }

    // the raised right arm carries its bands: they move with it, and stay on the same bone
    const at0 = await ev(`s.renderAt(0); return s.cueWorld('${ID}')`), at38 = await ev(`s.renderAt(3.8); return s.cueWorld('${ID}')`);
    const arm = at0.findIndex((c) => c.kind === 'band' && c.bone === 'UpperArm_R');
    assert.ok(arm >= 0);
    const moved = Math.hypot(...at0[arm].at.map((v, i) => v - at38[arm].at[i]));
    assert.ok(moved > 0.1, `the right upper arm's band moved only ${moved.toFixed(3)} m`);
    assert.deepEqual(at38.map((c) => c.bone), at0.map((c) => c.bone));
  } finally { await page.close(); }
});
