// How the Chrome driver waits for the browser to start (issue #223). No browser needed: a temporary folder stands in
// for Chrome's profile, and the test writes DevToolsActivePort into it as Chrome would.
//   node --test blocking-studio/stage/tests/test_browser.mjs
import { test } from 'node:test';
import assert from 'node:assert/strict';
import { mkdtempSync, rmSync, writeFileSync } from 'node:fs';
import { tmpdir } from 'node:os';
import { join } from 'node:path';
import { waitForDevToolsPort, CHROME_START_MS } from '../browser.mjs';

const profile = () => mkdtempSync(join(tmpdir(), 'blocking-start-'));
const writeLater = (dir, ms, text = '9222\n/devtools/browser/x\n') => setTimeout(() => writeFileSync(join(dir, 'DevToolsActivePort'), text), ms);

test('Chrome may take 30 s to open its debugging port (it was 10 s: a busy CI runner went past that)', () => {
  assert.equal(CHROME_START_MS, 30000);
});

test('a port opened late is read, with the time it took', async () => {
  const dir = profile();
  try {
    writeLater(dir, 300);
    const r = await waitForDevToolsPort(dir, { limitMs: 5000, stepMs: 20 });
    assert.equal(r.port, '9222');
    assert.ok(r.ms >= 250 && r.ms < 5000, `took ${r.ms} ms`);
  } finally { rmSync(dir, { recursive: true, force: true }); }
});

test('a port file still empty is waited for, not read as no port', async () => {
  const dir = profile();
  try {
    writeFileSync(join(dir, 'DevToolsActivePort'), '');
    writeLater(dir, 200);
    assert.equal((await waitForDevToolsPort(dir, { limitMs: 5000, stepMs: 20 })).port, '9222');
  } finally { rmSync(dir, { recursive: true, force: true }); }
});

test('no port within the limit is a failure that names the browser and the limit', async () => {
  const dir = profile();
  try {
    await assert.rejects(waitForDevToolsPort(dir, { name: 'google-chrome', limitMs: 300, stepMs: 20 }),
      /google-chrome did not open its debugging port in 0\.3 s/);
  } finally { rmSync(dir, { recursive: true, force: true }); }
});

test('a browser that stops before it opens the port fails at once, not after the wait', async () => {
  const dir = profile();
  try {
    const t0 = Date.now();
    await assert.rejects(waitForDevToolsPort(dir, { name: 'google-chrome', stepMs: 20, exited: () => 'exit code 1' }),
      /google-chrome stopped before it opened its debugging port \(exit code 1\)/);
    assert.ok(Date.now() - t0 < 1000);
  } finally { rmSync(dir, { recursive: true, force: true }); }
});
