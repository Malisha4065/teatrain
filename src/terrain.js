// Ground that always meets the line: its height comes from the same track curve.
import * as THREE from 'three';

const TABLE = { minX: -172, maxX: 164, minZ: -148, maxZ: 128, cell: 3 };
const BELOW_LINE = 0.45; // ground sits this far under the track, leaving room for the ballast

const smoothstep = (a, b, x) => {
  const t = Math.min(1, Math.max(0, (x - a) / (b - a)));
  return t * t * (3 - 2 * t);
};

export function createGround(track) {
  const line = [];
  for (let d = 0; d < track.length; d += 1.5) line.push(track.pointAt(d));

  /** Ground height at x, z, and how far that spot is from the line. */
  function sample(x, z) {
    let near = Infinity;
    let nearY = 0;
    let sum = 0;
    let weights = 0;
    for (const p of line) {
      const d2 = (p[0] - x) ** 2 + (p[2] - z) ** 2;
      if (d2 < near) {
        near = d2;
        nearY = p[1];
      }
      const w = 1 / (d2 + 30) ** 2;
      sum += w * p[1];
      weights += w;
    }
    const distance = Math.sqrt(near);
    const flat = smoothstep(16, 5, distance);
    const base = (sum / weights) * (1 - flat) + nearY * flat;
    const rolling = Math.sin(x * 0.045 + 1.3) * Math.cos(z * 0.052) + 0.5 * Math.sin(x * 0.09 - z * 0.075);
    const hills = smoothstep(7, 62, distance) * (6 + rolling * 5.5);
    return { height: base - BELOW_LINE + hills, distance };
  }

  return { sample };
}

export function createTerrain(ground) {
  const { minX, maxX, minZ, maxZ, cell } = TABLE;
  const nx = Math.round((maxX - minX) / cell);
  const nz = Math.round((maxZ - minZ) / cell);
  const geometry = new THREE.PlaneGeometry(maxX - minX, maxZ - minZ, nx, nz).rotateX(-Math.PI / 2);
  geometry.translate((minX + maxX) / 2, 0, (minZ + maxZ) / 2);

  const position = geometry.attributes.position;
  const colors = new Float32Array(position.count * 3);
  const low = new THREE.Color('#93a474');
  const high = new THREE.Color('#6f8b6c');
  const color = new THREE.Color();
  for (let i = 0; i < position.count; i++) {
    const { height } = ground.sample(position.getX(i), position.getZ(i));
    position.setY(i, height);
    color.lerpColors(low, high, smoothstep(4, 18, height)).toArray(colors, i * 3);
  }
  geometry.setAttribute('color', new THREE.BufferAttribute(colors, 3));
  geometry.computeVertexNormals();

  const mesh = new THREE.Mesh(geometry, new THREE.MeshLambertMaterial({ vertexColors: true }));
  mesh.receiveShadow = true;
  return mesh;
}

/** Simple stand-in trees, so there is something to judge speed against. */
export function createPlaceholderTrees(ground, count = 420) {
  let seed = 7;
  const random = () => {
    seed = (seed * 16807) % 2147483647;
    return seed / 2147483647;
  };
  const geometry = new THREE.ConeGeometry(1.2, 6, 6).translate(0, 3, 0);
  const trees = new THREE.InstancedMesh(geometry, new THREE.MeshLambertMaterial({ flatShading: true }), count);
  const matrix = new THREE.Matrix4();
  const spin = new THREE.Quaternion();
  const up = new THREE.Vector3(0, 1, 0);
  const color = new THREE.Color();
  let placed = 0;
  while (placed < count) {
    const x = TABLE.minX + 6 + random() * (TABLE.maxX - TABLE.minX - 12);
    const z = TABLE.minZ + 6 + random() * (TABLE.maxZ - TABLE.minZ - 12);
    const { height, distance } = ground.sample(x, z);
    if (distance < 12) continue; // keeps the follow camera's view of the train clear in bends
    const size = 0.7 + random() * 0.8;
    spin.setFromAxisAngle(up, random() * Math.PI * 2);
    matrix.compose(new THREE.Vector3(x, height - 0.2, z), spin, new THREE.Vector3(size, size * 1.1, size));
    trees.setMatrixAt(placed, matrix);
    trees.setColorAt(placed, color.setHSL(0.28 + random() * 0.08, 0.28, 0.28 + random() * 0.1));
    placed++;
  }
  trees.castShadow = true;
  return trees;
}
