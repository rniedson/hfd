// Rendering in a real browser: a frame looks the same whatever frame was drawn before it. A body is a skinned mesh,
// and Three.js decides whether to draw one from a bounding sphere it computes once, in the pose of that moment; after
// a cut that takes an actor far away, the body was drawn with its old bones, a ghost where the actor had been.
// Needs Google Chrome or Chromium and the network (Three.js comes from a CDN); skipped when no browser is found.
//   node --test blocking-studio/stage/tests/test_render_browser.mjs     (CI=1 draws on the CPU, with SwiftShader)
import { test } from 'node:test';
import assert from 'node:assert/strict';
import { findChrome, openStage } from '../browser.mjs';

const chrome = findChrome();
const QUERY = 'render=1&shot=tests%2Ffixtures%2Fcut-away.json';

test('a cut that takes an actor out of view leaves no ghost on screen', { skip: !chrome && 'no Chrome or Chromium found', timeout: 120000 }, async () => {
  const open = () => openStage({ query: QUERY, chrome, swift: !!process.env.CI, size: [320, 180] });
  let clean;
  const fresh = await open();
  try { clean = await fresh.evaluate('window.stage.frame(1.5)'); } finally { await fresh.close(); }
  const page = await open();
  try {
    const before = await page.evaluate('window.stage.frame(0)');
    assert.notEqual(before, clean, 'the actor is not in view before the cut: the fixture tests nothing');
    const after = await page.evaluate('window.stage.frame(1.5)');
    assert.equal(after, clean, 'after the cut the frame keeps something of the actor that left');
  } finally { await page.close(); }
});
