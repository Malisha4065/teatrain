import test from 'node:test';
import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';
import { createTrack } from '../src/track.js';

const track = createTrack(JSON.parse(readFileSync(new URL('../shared/track.json', import.meta.url))));
const gap = (a, b) => Math.hypot(a[0] - b[0], a[1] - b[1], a[2] - b[2]);

test('the loop closes without a jump', () => {
  assert.ok(gap(track.pointAt(track.length - 0.001), track.pointAt(0.001)) < 0.01);
  assert.ok(gap(track.pointAt(-5), track.pointAt(track.length - 5)) < 1e-6);
});

test('equal distances are equal steps along the line', () => {
  for (let d = 0; d < track.length; d += 1) {
    const step = gap(track.pointAt(d), track.pointAt(d + 0.5));
    assert.ok(Math.abs(step - 0.5) < 0.002, `step ${step} at ${d}`);
  }
});

test('curves and hills are gentle', () => {
  let tightest = Infinity, steepest = 0, tightAt = 0, steepAt = 0;
  for (let d = 0; d < track.length; d += 1) {
    const a = track.tangentAt(d), b = track.tangentAt(d + 1);
    const turn = Math.acos(Math.min(1, (a[0]*b[0] + a[2]*b[2]) / (Math.hypot(a[0],a[2]) * Math.hypot(b[0],b[2]))));
    if (1 / turn < tightest) { tightest = 1 / turn; tightAt = d; }
    if (Math.abs(a[1]) > steepest) { steepest = Math.abs(a[1]); steepAt = d; }
  }
  console.log(`length ${track.length.toFixed(1)}, tightest radius ${tightest.toFixed(1)} at ${tightAt}, steepest ${(steepest*100).toFixed(1)}% at ${steepAt}`);
  assert.ok(tightest > 20);
  assert.ok(steepest < 0.08);
});
