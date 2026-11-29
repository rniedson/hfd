// The colour science of the palette check, against published values. Run: node --test blocking-studio/config/sais/tests/test_color.mjs
import { test } from 'node:test';
import assert from 'node:assert/strict';
import { deltaE2000, hexToLab, hexAs, deltaE } from '../color.js';

test('CIEDE2000 matches the test data of Sharma, Wu and Dalal (2005)', () => {
  const pairs = [   // [Lab 1, Lab 2, ΔE00]: rows 1, 7, 13, 17, 19, 25 and 34 of their table
    [[50, 2.6772, -79.7751], [50, 0, -82.7485], 2.0425],
    [[50, 0, 0], [50, -1, 2], 2.3669],
    [[50, 2.4900, -0.0010], [50, -2.4900, 0.0011], 7.2195],
    [[50, 2.5, 0], [73, 25, -18], 27.1492],
    [[50, 2.5, 0], [50, 3.1736, 0.5854], 1.0],
    [[60.2574, -34.0099, 36.2677], [60.4626, -34.1751, 39.4387], 1.2644],
    [[2.0776, 0.0795, -1.1350], [0.9033, -0.0636, -0.5514], 0.9082],
  ];
  for (const [a, b, want] of pairs) assert.ok(Math.abs(deltaE2000(a, b) - want) < 1e-4, `${a} ${b}: ${deltaE2000(a, b)} ≠ ${want}`);
});

test('sRGB to CIELAB: white, black and pure red', () => {
  const near = (x, y, tol = 0.05) => x.every((v, i) => Math.abs(v - y[i]) < tol);
  assert.ok(near(hexToLab('#FFFFFF'), [100, 0, 0]), hexToLab('#FFFFFF'));
  assert.ok(near(hexToLab('#000000'), [0, 0, 0]));
  assert.ok(near(hexToLab('#FF0000'), [53.24, 80.09, 67.2]), hexToLab('#FF0000'));
});

test('colour-vision deficiency: greys stay grey; red and green collapse for the red-green deficiencies', () => {
  for (const v of ['protanopia', 'deuteranopia', 'tritanopia']) assert.ok(deltaE('#808080', hexAs('#808080', v)) < 1, v);
  const red = '#D03030', green = '#5A8A2A';
  assert.ok(deltaE(red, green) > 40);
  assert.ok(deltaE(red, green, 'deuteranopia') < deltaE(red, green) / 2);
  assert.ok(deltaE(red, green, 'protanopia') < deltaE(red, green) / 2);
});
