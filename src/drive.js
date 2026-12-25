// How the train speeds up, brakes and reverses. Pure logic, no graphics.

export const DRIVE = {
  maxSpeed: 12, // units per second
  reverseSpeed: 3,
  acceleration: 1.7,
  brakingStart: 1.4, // a fresh press brakes gently...
  brakingGrowth: 0.8, // ...and grows by this much every second the key is held...
  brakingMax: 3.8, // ...up to this. Short presses therefore make smoother stops.
  softStopBelow: 1.6, // brakes ease off under this speed, so the train settles instead of jolting
  softStopBraking: 0.9,
  jerk: 4.5, // how quickly the push itself may change; this is what makes it feel heavy and smooth
  reversePause: 0.6, // seconds at a standstill before holding Down becomes reverse
};

const STEP = 1 / 120;

export function createDrive(distance = 0) {
  return { distance, speed: 0, push: 0, brakeHeld: 0, stoppedFor: Infinity, leftover: 0 };
}

function step(s, up, down) {
  const c = DRIVE;
  const wasMoving = Math.sign(s.speed);
  let target = 0; // speed we want
  let limit = 0; // strongest push allowed towards it
  s.brakeHeld = down && s.speed > 0 ? s.brakeHeld + STEP : 0;

  if (s.speed > 0) {
    if (down) {
      limit = s.speed < c.softStopBelow ? c.softStopBraking : Math.min(c.brakingMax, c.brakingStart + c.brakingGrowth * s.brakeHeld);
    } else {
      target = up ? c.maxSpeed : s.speed;
      limit = c.acceleration;
    }
  } else if (s.speed < 0) {
    if (down && !up) {
      target = -c.reverseSpeed;
      limit = c.acceleration * 0.6;
    } else {
      limit = c.softStopBraking * (up ? 2 : 1);
    }
  } else if (up && !down) {
    target = c.maxSpeed;
    limit = c.acceleration;
  } else if (down && s.stoppedFor >= c.reversePause) {
    target = -c.reverseSpeed;
    limit = c.acceleration * 0.6;
  }

  const gap = target - s.speed;
  // Ease the push off as the speed gets close to a cruising target. Stops use the full push.
  const wanted = Math.sign(gap) * (target === 0 ? limit : Math.min(limit, Math.abs(gap) * 1.5));
  const change = c.jerk * STEP;
  s.push += Math.max(-change, Math.min(change, wanted - s.push));

  // Leftover push from before a key was released must not start or hold a movement by itself.
  if (gap === 0 && s.speed === 0) s.push = 0;

  s.speed = Math.max(-c.reverseSpeed, Math.min(c.maxSpeed, s.speed + s.push * STEP));

  const crossedZero = wasMoving !== 0 && Math.sign(s.speed) !== wasMoving;
  const creeping = target === 0 && Math.abs(s.speed) < 0.02;
  if (crossedZero || creeping) {
    s.speed = 0;
    s.push = 0;
  }

  if (s.speed === 0) s.stoppedFor = wasMoving !== 0 ? 0 : s.stoppedFor + STEP;
  else s.stoppedFor = 0;

  s.distance += s.speed * STEP;
}

/** Advances the train by dt seconds in small equal steps, so it drives the same at any fps. */
export function updateDrive(state, { up, down }, dt) {
  state.leftover += dt;
  while (state.leftover >= STEP) {
    step(state, up, down);
    state.leftover -= STEP;
  }
}
