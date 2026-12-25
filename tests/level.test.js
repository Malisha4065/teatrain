import test from 'node:test';
import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';
import { createTrack } from '../src/track.js';
import { createDrive, updateDrive } from '../src/drive.js';
import { createLevel, LEVEL, starsFor } from '../src/level.js';
import { LEVEL_1 } from '../src/deliveries.js';

const track = createTrack(JSON.parse(readFileSync(new URL('../shared/track.json', import.meta.url))));
const DT = 1 / 60;

function start() {
  const drive = createDrive(track.data.startDistance);
  const level = createLevel(track, LEVEL_1);
  const events = [];
  let time = 0;
  const tick = (keys = {}) => {
    updateDrive(drive, level.busy ? { up: false, down: false } : { up: false, down: false, ...keys }, DT);
    const event = level.update(drive, DT);
    if (event) events.push(event);
    time += DT;
  };
  return { drive, level, events, tick, time: () => time };
}

/** Plays the level like a person: hold Up, then brake in presses of the given length. */
function play({ hold, brakeFrom, cruise = 12 }) {
  const g = start();
  let pressed = 0;
  while (g.level.phase !== 'done' && g.time() < 900) {
    const left = -g.level.offset;
    const v = g.drive.speed;
    let up = false, down = false;
    if (left > 0 && left < brakeFrom(v)) {
      if (pressed < hold) { down = v > 0.9 || left < 3; pressed += DT; }
      else { pressed += DT; if (pressed > hold + 0.15) pressed = 0; }
      if (v < 0.9 && left > 3) up = true;
    } else if (left > 0 || left < -LEVEL.window) { up = v < cruise; pressed = 0; }
    else down = v > 0;
    g.tick({ up, down });
  }
  return g;
}

test('six deliveries, three of tea and three of passengers, using every station', () => {
  assert.equal(LEVEL_1.filter((d) => d.cargo === 'tea').length, 3);
  assert.equal(LEVEL_1.filter((d) => d.cargo === 'passengers').length, 3);
  assert.equal(new Set(LEVEL_1.flatMap((d) => [d.from, d.to])).size, 4);
});

test('a careful player finishes the level with 3-star stops in about 5 minutes', () => {
  const g = play({ hold: 1, brakeFrom: (v) => (v * v) / 2.1 });
  console.log(`careful player: ${(g.time() / 60).toFixed(1)} min, stars ${g.level.stars}`);
  assert.equal(g.level.phase, 'done');
  assert.equal(g.level.stars.length, 6);
  assert.ok(g.level.stars.every((s) => s === 3), `${g.level.stars}`);
  assert.ok(g.time() > 210 && g.time() < 390);
});

test('braking late and hard still delivers, with fewer stars', () => {
  const g = play({ hold: 99, brakeFrom: (v) => (v * v) / 5 });
  console.log(`late braking: ${(g.time() / 60).toFixed(1)} min, stars ${g.level.stars}`);
  assert.equal(g.level.phase, 'done');
  assert.ok(g.level.stars.every((s) => s < 3), `${g.level.stars}`);
});

test('overshooting and reversing back into the platform costs nothing', () => {
  const g = start();
  while (g.level.phase !== 'deliver') g.tick();
  while (g.level.offset < 5) g.tick({ up: true });
  while (g.drive.speed > 0) g.tick({ down: true });
  assert.ok(g.level.offset > LEVEL.window && g.level.phase === 'deliver');
  while (g.level.offset > 2) g.tick({ down: true });
  for (let i = 0; i < 300; i++) g.tick();
  assert.deepEqual(g.level.stars, [3]);
});

test('stopping outside the marked area does nothing', () => {
  const g = start();
  while (g.level.phase !== 'deliver') g.tick();
  while (g.level.offset < -40) g.tick({ up: true });
  while (g.drive.speed > 0) g.tick({ down: true });
  for (let i = 0; i < 120; i++) g.tick();
  assert.equal(g.level.phase, 'deliver');
});

test('star limits', () => {
  assert.deepEqual([1, 2.4, 3, 3.8].map(starsFor), [3, 3, 2, 1]);
});
