// The railway line as a smooth closed curve, measured by distance along the line.
// Pure maths with no Three.js, so tests can run it and Blender scripts can copy it exactly.

const SAMPLES_PER_POINT = 200;

function splinePoint(points, u) {
  const n = points.length;
  const i = Math.floor(u);
  const t = u - i;
  const t2 = t * t;
  const t3 = t2 * t;
  const weights = [
    (1 - 3 * t + 3 * t2 - t3) / 6,
    (4 - 6 * t2 + 3 * t3) / 6,
    (1 + 3 * t + 3 * t2 - 3 * t3) / 6,
    t3 / 6,
  ];
  const out = [0, 0, 0];
  for (let k = 0; k < 4; k++) {
    const p = points[(((i + k - 1) % n) + n) % n];
    for (let axis = 0; axis < 3; axis++) out[axis] += weights[k] * p[axis];
  }
  return out;
}

export function createTrack(data) {
  const { points } = data;
  const count = points.length * SAMPLES_PER_POINT;
  const samples = [];
  const lengths = new Float64Array(count + 1);
  for (let i = 0; i <= count; i++) {
    samples.push(splinePoint(points, i / SAMPLES_PER_POINT));
    if (i > 0) {
      const a = samples[i - 1];
      const b = samples[i];
      lengths[i] = lengths[i - 1] + Math.hypot(b[0] - a[0], b[1] - a[1], b[2] - a[2]);
    }
  }
  const length = lengths[count];

  /** Wraps any distance into 0..length, so trains can go round forever in both directions. */
  function wrap(distance) {
    return ((distance % length) + length) % length;
  }

  function pointAt(distance, out = [0, 0, 0]) {
    const d = wrap(distance);
    let lo = 0;
    let hi = count;
    while (hi - lo > 1) {
      const mid = (lo + hi) >> 1;
      if (lengths[mid] <= d) lo = mid;
      else hi = mid;
    }
    const t = (d - lengths[lo]) / (lengths[hi] - lengths[lo]);
    const a = samples[lo];
    const b = samples[hi];
    for (let axis = 0; axis < 3; axis++) out[axis] = a[axis] + (b[axis] - a[axis]) * t;
    return out;
  }

  function tangentAt(distance) {
    const a = pointAt(distance - 0.25);
    const b = pointAt(distance + 0.25);
    const d = [b[0] - a[0], b[1] - a[1], b[2] - a[2]];
    const l = Math.hypot(...d);
    return [d[0] / l, d[1] / l, d[2] / l];
  }

  return { data, length, wrap, pointAt, tangentAt };
}
