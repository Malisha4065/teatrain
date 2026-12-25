// Where the trees, tea bushes and grass tufts go. scatter.js draws them.
import * as THREE from 'three';
import { frameAt } from './frame.js';
import { TABLE } from './terrain.js';

function randomFrom(seed) {
  return () => {
    seed = (seed * 16807) % 2147483647;
    return seed / 2147483647;
  };
}

export function treeSpots(track, ground, count = 460) {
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
    if (Math.hypot(x - ground.house.x, z - ground.house.z) < 10) return false;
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
    if (!free(x, z)) continue;
    spots.push({
      x,
      y: ground.sample(x, z).height,
      z,
      size: 0.8 + random() * 0.45,
      turn: random() * 6.28,
      tint: new THREE.Color().setHSL(0.1 + random() * 0.12, 0.25, 0.84 + random() * 0.12),
    });
  }
  return spots;
}

/** Grass tufts and rocks on the verges, and a few around the estate yard. */
export function vergeSpots(track, ground) {
  const random = randomFrom(19);
  const tufts = [];
  const rocks = [];
  for (let i = 0; i < 4200; i++) {
    const d = random() * track.length;
    const s = (random() < 0.5 ? -1 : 1) * (2.9 + random() ** 1.6 * 9);
    const { position, side } = frameAt(track, d);
    const x = position.x + side.x * s;
    const z = position.z + side.z * s;
    const byPlatform = track.data.stations.some((p) => s < 0 && Math.abs(d - p.distance) < 17);
    const { tunnel, bridge } = track.data;
    if (byPlatform || (d > tunnel.start - 4 && d < tunnel.end + 4) || (d > bridge.start - 2 && d < bridge.end + 2)) continue;
    const rock = random() < 0.025;
    (rock ? rocks : tufts).push({
      x,
      y: ground.sample(x, z).height,
      z,
      size: rock ? 0.3 + random() * 0.5 : 0.35 + random() * 0.45,
      turn: random() * 6.28,
      tint: rock ? undefined : new THREE.Color().setHSL(0.13 + random() * 0.05, 0.3, 0.95),
    });
  }
  return { tufts, rocks };
}

/** Rows of tea along the terraces behind the estate. Every row follows the hill at one height. */
export function teaSpots(ground) {
  const random = randomFrom(3);
  const spots = [];
  for (let a = -46; a <= 27; a += 1.45) {
    if (Math.abs(a - 14) < 1.3) continue; // the steps up through the rows
    let before = null;
    for (let out = 13; out < 60.5; out += 0.25) {
      const { x, z } = ground.estateSpot(a, out);
      if (x > TABLE.maxX - 1) break;
      const { terrace, height, distance } = ground.sample(x, z);
      if (!terrace || terrace.slope < 0.6 || distance < 13) continue;
      const row = Math.floor(terrace.level * 2 - 0.24); // two rows on each terrace
      const wasRow = before;
      before = row;
      if (wasRow === null || row <= wasRow) continue;
      if (Math.hypot(x - ground.house.x, z - ground.house.z) < 7.5) continue;
      spots.push({ x, y: height + 0.18, z, size: 0.8 + random() * 0.2, turn: random() * 6.28 });
    }
  }
  return spots;
}
