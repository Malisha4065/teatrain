// Turns distances along the track into positions, directions and swept shapes.
import * as THREE from 'three';

const UP = new THREE.Vector3(0, 1, 0);

/** Position plus directions at a distance along the line. `side` points left, into the loop. */
export function frameAt(track, distance) {
  const position = new THREE.Vector3(...track.pointAt(distance));
  const forward = new THREE.Vector3(...track.tangentAt(distance));
  const side = new THREE.Vector3().crossVectors(UP, forward).normalize();
  const up = new THREE.Vector3().crossVectors(forward, side);
  return { position, forward, side, up };
}

/**
 * Pulls a closed outline of [sideways, up] points along the line, over the whole loop or just
 * from `start` to `end` with closed ends. List the outline bottom, top, top, bottom going from
 * -side to +side and its faces point outwards. Without `caps` the ends stay open.
 */
export function sweep(track, outline, spacing, start = null, end = null, caps = true) {
  const loop = start === null;
  const from = loop ? 0 : start;
  const span = loop ? track.length : end - start;
  const steps = Math.max(1, Math.round(span / spacing));
  const rings = loop ? steps : steps + 1;
  const n = outline.length;
  const vertices = [];
  const uvs = [];
  const indices = [];
  const around = [0];
  for (let k = 1; k < n; k++) around.push(around[k - 1] + Math.hypot(outline[k][0] - outline[k - 1][0], outline[k][1] - outline[k - 1][1]));
  for (let r = 0; r < rings; r++) {
    const { position, side, up } = frameAt(track, from + (r / steps) * span);
    for (const [k, [s, u]] of outline.entries()) {
      uvs.push(around[k], from + (r / steps) * span);
      vertices.push(
        position.x + side.x * s + up.x * u,
        position.y + side.y * s + up.y * u,
        position.z + side.z * s + up.z * u,
      );
    }
  }
  for (let r = 0; r < steps; r++) {
    const next = ((r + 1) % rings) * n;
    for (let k = 0; k < n; k++) {
      const a = r * n + k;
      const b = r * n + ((k + 1) % n);
      const c = next + k;
      const d = next + ((k + 1) % n);
      indices.push(a, c, b, b, c, d);
    }
  }
  if (!loop && caps) {
    const last = steps * n;
    for (const [i, j, k] of THREE.ShapeUtils.triangulateShape(outline.map(([s, u]) => new THREE.Vector2(s, u)), [])) {
      indices.push(i, k, j, last + i, last + j, last + k);
    }
  }
  const geometry = new THREE.BufferGeometry();
  geometry.setAttribute('position', new THREE.Float32BufferAttribute(vertices, 3));
  geometry.setAttribute('uv', new THREE.Float32BufferAttribute(uvs, 2)); // in game units
  geometry.setIndex(indices);
  geometry.computeVertexNormals();
  return geometry;
}

/** A rectangle outline for sweep(). */
export const slab = (left, right, bottom, top) => [[left, bottom], [left, top], [right, top], [right, bottom]];
