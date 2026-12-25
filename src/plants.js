// Stand-in trees and tea bushes, instanced.
import * as THREE from 'three';
import { frameAt } from './frame.js';
import { TABLE } from './terrain.js';

function randomFrom(seed) {
  return () => {
    seed = (seed * 16807) % 2147483647;
    return seed / 2147483647;
  };
}

function instanced(geometry, spots, { hue, light }) {
  const random = randomFrom(11);
  const mesh = new THREE.InstancedMesh(geometry, new THREE.MeshLambertMaterial({ flatShading: true }), spots.length);
  const matrix = new THREE.Matrix4();
  const spin = new THREE.Quaternion();
  const up = new THREE.Vector3(0, 1, 0);
  const color = new THREE.Color();
  spots.forEach(({ x, y, z, size }, i) => {
    spin.setFromAxisAngle(up, random() * Math.PI * 2);
    matrix.compose(new THREE.Vector3(x, y, z), spin, new THREE.Vector3(size, size, size));
    mesh.setMatrixAt(i, matrix);
    mesh.setColorAt(i, color.setHSL(hue + random() * 0.06, 0.3, light + random() * 0.08));
  });
  mesh.castShadow = true;
  return mesh;
}

export function createTrees(track, ground, count = 460) {
  const random = randomFrom(7);
  const { fall } = ground;
  const areas = track.data.stations.map(({ id, distance }) => {
    const { position, forward, side } = frameAt(track, distance);
    return { position, forward, side, depth: { town: 34, estate: 48, waterfall: 14, village: 31 }[id] };
  });
  const free = (x, z) => {
    const { distance, along, across } = ground.sample(x, z);
    if (distance < 12) return false; // keeps the follow camera's view of the train clear in bends
    if (ground.streamDistance(x, z) < 9 || Math.hypot(ground.pond.x - x, ground.pond.z - z) < 13) return false;
    if (Math.abs(x - fall.x) < 24 && z > fall.z - 16 && z < fall.z + 40) return false; // open view of the falls
    if (across < 14 && along > track.data.tunnel.start - 8 && along < track.data.tunnel.end + 8) return false;
    const f = frameAt(track, along);
    const inward = (x - f.position.x) * f.side.x + (z - f.position.z) * f.side.z;
    if (inward > 0 && distance < 21) return false; // room for the side camera
    return areas.every((a) => {
      const dx = x - a.position.x;
      const dz = z - a.position.z;
      const out = -(dx * a.side.x + dz * a.side.z);
      return Math.abs(dx * a.forward.x + dz * a.forward.z) > 34 || out < 0 || out > a.depth;
    });
  };
  const spots = [];
  while (spots.length < count) {
    const x = TABLE.minX + 5 + random() * (TABLE.maxX - TABLE.minX - 10);
    const z = TABLE.minZ + 5 + random() * (TABLE.maxZ - TABLE.minZ - 10);
    if (free(x, z)) spots.push({ x, y: ground.sample(x, z).height - 0.2, z, size: 0.75 + random() * 0.8 });
  }
  return instanced(new THREE.ConeGeometry(1.1, 6.6, 6).translate(0, 3.3, 0), spots, { hue: 0.28, light: 0.28 });
}

/** Rows of tea on the slope behind the estate. */
export function createTea(track, ground) {
  const random = randomFrom(3);
  const { distance } = track.data.stations.find((s) => s.id === 'estate');
  const { position, forward, side } = frameAt(track, distance);
  const spots = [];
  for (let out = 16; out < 46; out += 2.3) {
    for (let a = -36; a <= 34; a += 1.7) {
      const x = position.x - side.x * out + forward.x * a;
      const z = position.z - side.z * out + forward.z * a;
      if (Math.abs(a - 2) < 1.2) continue; // a footpath up through the rows
      spots.push({ x, y: ground.sample(x, z).height + 0.25, z, size: 0.85 + random() * 0.25 });
    }
  }
  return instanced(new THREE.IcosahedronGeometry(0.95).scale(1, 0.75, 1), spots, { hue: 0.25, light: 0.3 });
}
