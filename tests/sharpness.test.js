import test from 'node:test';
import assert from 'node:assert/strict';
import { createSharpness } from '../src/sharpness.js';

/** Runs for some seconds on a pretend computer whose fps depends on the drawing scale. */
function run(seconds, fpsAt) {
  let changes = 0;
  const s = createSharpness(() => changes++);
  for (let t = 0; t < seconds; ) {
    const dt = 1 / fpsAt(s.scale);
    s.update(dt);
    t += dt;
  }
  return { scale: s.scale, changes };
}

test('a fast computer stays sharp', () => assert.deepEqual(run(60, () => 60), { scale: 1, changes: 0 }));
test('a slower computer settles at a lower scale', () => {
  const r = run(300, (scale) => (scale > 0.85 ? 48 : 60));
  assert.ok(r.scale <= 0.9 && r.changes < 14, JSON.stringify(r));
});
test('a 50 Hz screen goes back to full sharpness', () => assert.equal(run(60, () => 50).scale, 1));
