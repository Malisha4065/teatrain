import test from 'node:test';
import assert from 'node:assert/strict';
import { createDrive, updateDrive, DRIVE } from '../src/drive.js';

const run = (s, keys, seconds, fps = 60) => {
  for (let i = 0; i < seconds * fps; i++) updateDrive(s, { up: false, down: false, ...keys }, 1 / fps);
  return s;
};

test('holding Up reaches top speed and stays there', () => {
  const s = run(createDrive(), { up: true }, 20);
  assert.ok(s.speed > DRIVE.maxSpeed * 0.98 && s.speed <= DRIVE.maxSpeed, `${s.speed}`);
});

test('the train keeps its speed when no key is pressed', () => {
  const s = run(createDrive(), { up: true }, 4);
  run(s, {}, 1);
  const before = s.speed;
  run(s, {}, 30);
  assert.ok(Math.abs(s.speed - before) < 0.05, `${before} -> ${s.speed}`);
});

test('braking stops, pauses, then reverses only while Down is held', () => {
  const s = run(createDrive(), { up: true }, 20);
  let t = 0;
  while (s.speed > 0) { run(s, { down: true }, 1 / 60); t += 1 / 60; assert.ok(t < 12); }
  console.log(`full stop from top speed: ${t.toFixed(1)} s`);
  run(s, { down: true }, 0.4);
  assert.equal(s.speed, 0);
  run(s, { down: true }, 5);
  assert.ok(s.speed < -DRIVE.reverseSpeed * 0.95);
  run(s, {}, 6);
  assert.equal(s.speed, 0);
});

test('Up while reversing stops and then goes forward', () => {
  const s = run(createDrive(), { down: true }, 5);
  assert.ok(s.speed < 0);
  run(s, { up: true }, 8);
  assert.ok(s.speed > 3);
});

test('acceleration never jumps, except the tiny settle at a stop', () => {
  const s = createDrive();
  let last = 0;
  for (const [keys, secs] of [[{ up: true }, 6], [{}, 2], [{ down: true }, 9], [{ up: true }, 5]]) {
    for (let i = 0; i < secs * 60; i++) {
      run(s, keys, 1 / 60);
      if (s.speed !== 0) assert.ok(Math.abs(s.push - last) <= DRIVE.jerk / 60 * 1.6, `jump ${last} -> ${s.push}`);
      last = s.push;
    }
  }
});

test('drives the same at 30 and 144 fps', () => {
  const a = run(createDrive(), { up: true }, 10, 30);
  const b = run(createDrive(), { up: true }, 10, 144);
  assert.ok(Math.abs(a.distance - b.distance) < 0.3, `${a.distance} ${b.distance}`);
});
