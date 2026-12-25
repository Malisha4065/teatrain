import test from 'node:test';
import assert from 'node:assert/strict';
import { createLook, LOOK } from '../src/look.js';

const run = (look, seconds, driving) => {
  for (let t = 0; t < seconds; t += 1 / 60) look.update(1 / 60, driving);
};

test('dragging turns the view and it stays put while the train is stopped', () => {
  const look = createLook();
  look.drag(-200, 40);
  run(look, 20, false);
  assert.ok(Math.abs(look.yaw - 1) < 0.01 && Math.abs(look.pitch - 0.2) < 0.01);
  assert.equal(look.amount, 1);
});
test('the view drifts back behind the moving train, but zoom is kept', () => {
  const look = createLook();
  look.drag(-1500, 40);
  look.scroll(-120);
  run(look, 1.5, true);
  assert.ok(look.yaw > 7, 'waits a moment first');
  run(look, 14, true);
  assert.ok(Math.abs(look.yaw) < 0.01 && Math.abs(look.pitch) < 0.01 && look.zoom < 0.9);
});
test('it never drifts while the button is held', () => {
  const look = createLook();
  look.held = true;
  look.drag(-200, 0);
  run(look, 20, true);
  assert.ok(Math.abs(look.yaw - 1) < 0.01);
});
test('zoom and tilt have limits', () => {
  const look = createLook();
  for (let i = 0; i < 200; i++) look.scroll(-500), look.drag(0, 900);
  run(look, 3, false);
  assert.ok(look.zoom >= LOOK.near - 1e-6 && look.pitch <= 1.2);
});
