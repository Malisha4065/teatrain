// The ground. Its height comes from the shared track data, so it always meets the line:
// flat beside stations, cut away for the stream and raised into a hill over the tunnel.
import * as THREE from 'three';
import { addGrassDetail } from './assets.js';
import { frameAt } from './frame.js';

export const TABLE = { minX: -180, maxX: 161, minZ: -150, maxZ: 131, cell: 2.4, top: -3 };
const BELOW_LINE = 0.45; // ground sits this far under the track, leaving room for the ballast
const TUNNEL_HILL = 12;
const TERRACE = 1.25; // height of each tea terrace behind the estate
const PAD_DEPTH = { town: 26, estate: 11, waterfall: 7, village: 26 }; // flat ground behind platforms

export const NX = Math.round((TABLE.maxX - TABLE.minX) / TABLE.cell);
export const NZ = Math.round((TABLE.maxZ - TABLE.minZ) / TABLE.cell);
export const gridX = (i) => TABLE.minX + (i / NX) * (TABLE.maxX - TABLE.minX);
export const gridZ = (j) => TABLE.minZ + (j / NZ) * (TABLE.maxZ - TABLE.minZ);
export const smoothstep = (a, b, x) => {
  const t = Math.min(1, Math.max(0, (x - a) / (b - a)));
  return t * t * (3 - 2 * t);
};

export function createGround(track) {
  const { tunnel, stream, stations } = track.data;

  const count = Math.round(track.length / 1.5);
  const line = Array.from({ length: count }, (_, i) => {
    const distance = (i / count) * track.length;
    const { position: p, forward: f, side: s } = frameAt(track, distance);
    return { distance, x: p.x, y: p.y, z: p.z, fx: f.x, fz: f.z, sx: s.x, sz: s.z };
  });

  const curve = new THREE.CatmullRomCurve3(stream.path.map(([x, y, z]) => new THREE.Vector3(x, y, z)));
  const steepness = stream.path.map((p) => p[3]);
  const water = curve.getPoints(80).map((p, i) => {
    const u = (i / 80) * (steepness.length - 1);
    const k = Math.min(steepness.length - 2, Math.floor(u));
    return { x: p.x, y: p.y, z: p.z, steep: steepness[k] + (steepness[k + 1] - steepness[k]) * (u - k) };
  });
  const pond = water.at(-1);
  const fall = water[0];
  // Below the falls the bank towards the line opens into a gentle bowl, so the platform has a view.
  for (const p of water) p.open = smoothstep(27, 9, p.x - fall.x);

  const pads = stations.map(({ id, distance }) => {
    const { position: p, forward: f, side: s } = frameAt(track, distance);
    return { x: p.x, y: p.y, z: p.z, fx: f.x, fz: f.z, sx: s.x, sz: s.z, depth: PAD_DEPTH[id] };
  });

  // The tea slope and a small house on it, measured from the estate platform:
  // `a` runs along the line in the travel direction, `out` away from the track.
  const estate = pads[stations.findIndex((s) => s.id === 'estate')];
  const estateSpot = (a, out) => ({ x: estate.x + estate.fx * a - estate.sx * out, z: estate.z + estate.fz * a - estate.sz * out });
  const house = { ...estateSpot(-29, 21), y: estate.y + 1.1 };

  function streamDistance(x, z) {
    let near = Infinity;
    for (const p of water) near = Math.min(near, (p.x - x) ** 2 + (p.z - z) ** 2);
    return Math.sqrt(near);
  }

  /**
   * Ground height at x, z, and how far that spot is from the line.
   * `overTunnel` gives the top of the hill instead of the railway cutting that leads into it.
   */
  function sample(x, z, overTunnel = false) {
    let near = Infinity;
    let at = line[0];
    let sum = 0;
    let weights = 0;
    for (const p of line) {
      const d2 = (p.x - x) ** 2 + (p.z - z) ** 2;
      if (d2 < near) {
        near = d2;
        at = p;
      }
      const w = 1 / (d2 + 30) ** 2;
      sum += w * p.y;
      weights += w;
    }
    const distance = Math.sqrt(near);
    const along = at.distance + (x - at.x) * at.fx + (z - at.z) * at.fz;
    const across = Math.abs((x - at.x) * at.sx + (z - at.z) * at.sz);

    const flat = smoothstep(16, 5, distance);
    const rolling = Math.sin(x * 0.045 + 1.3) * Math.cos(z * 0.052) + 0.5 * Math.sin(x * 0.09 - z * 0.075);
    let height = (sum / weights) * (1 - flat) + at.y * flat - BELOW_LINE;
    height += smoothstep(7, 62, distance) * (6 + rolling * 5.5);
    height += 15 * Math.exp(-(((x - fall.x) / 32) ** 2) - ((z - fall.z + 27) / 22) ** 2);

    for (const p of pads) {
      const a = Math.abs((x - p.x) * p.fx + (z - p.z) * p.fz);
      const out = -((x - p.x) * p.sx + (z - p.z) * p.sz);
      const k = smoothstep(32, 20, a) * smoothstep(p.depth + 12, p.depth, out) * smoothstep(-8, 0, out);
      height += (p.y - BELOW_LINE - height) * k;
    }

    // Tea terraces: the slope is cut into steps with a bank between them.
    let terrace = null;
    {
      const a = (x - estate.x) * estate.fx + (z - estate.z) * estate.fz;
      const out = -((x - estate.x) * estate.sx + (z - estate.z) * estate.sz);
      const slope = smoothstep(-52, -34, a) * smoothstep(34, 19, a) * smoothstep(12, 17, out);
      if (slope > 0) {
        height += slope * 7 * smoothstep(13, 52, out);
        const level = (height - estate.y) / TERRACE;
        const step = Math.floor(level);
        height += (estate.y + TERRACE * (step + smoothstep(0.6, 0.94, level - step)) - height) * slope;
        terrace = { level, slope };
      }
      const k = smoothstep(10.5, 4.8, Math.hypot(x - house.x, z - house.z));
      height += (house.y - height) * k;
    }

    const inside = Math.min(along - tunnel.start, tunnel.end - along);
    if (inside > -20) {
      height += TUNNEL_HILL * smoothstep(-16, 14, inside) * smoothstep(26, 3, across);
      if (!overTunnel) height = Math.min(height, at.y - BELOW_LINE + Math.max(0, across - 3.2) * 1.3);
    }

    for (const p of water) {
      const d = Math.hypot(p.x - x, p.z - z);
      if (d >= 24) continue;
      const open = p.open && p.open * smoothstep(0.05, 0.75, (z - p.z) / (d + 0.01));
      height = Math.min(height, p.y + Math.max(0, d - stream.halfWidth) * (p.steep + (0.36 - p.steep) * open));
    }
    height = Math.min(height, pond.y + Math.max(0, Math.hypot(pond.x - x, pond.z - z) - 8) * 0.8);
    return { height, distance, along, across, terrace };
  }

  return { sample, streamDistance, water, fall, pond, house, estateSpot };
}

/** The board: hills, banks and wooden sides from Blender (blender/ground.py), and the table under it. */
export function createTerrain(assets) {
  const group = new THREE.Group();
  const soil = new Set();
  for (const [name, meshes] of Object.entries(assets.parts)) {
    if (!/^(ground|hill|steps|board)/.test(name)) continue;
    for (const { geometry, material } of meshes) {
      if (/^(ground|hill)/.test(name)) soil.add(material);
      const mesh = new THREE.Mesh(geometry, material);
      mesh.receiveShadow = true;
      mesh.castShadow = name === 'hill'; // keeps the sun out of the tunnel; other shade is baked in
      group.add(mesh);
    }
  }
  for (const material of soil) {
    addGrassDetail(material, assets.textures);
    material.map.wrapS = material.map.wrapT = THREE.ClampToEdgeWrapping; // no seams between pieces
  }

  const table = new THREE.Mesh(
    new THREE.PlaneGeometry(1400, 1400).rotateX(-Math.PI / 2).translate(0, TABLE.top, 0),
    new THREE.MeshLambertMaterial({ color: '#957e6a' }),
  );
  group.add(table);
  // Draw the ground after everything standing on it, so its hidden parts are skipped.
  group.traverse((o) => (o.renderOrder = 1));
  table.renderOrder = 2;
  return group;
}
