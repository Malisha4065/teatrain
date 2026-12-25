// The ground. Its height comes from the shared track data, so it always meets the line:
// flat beside stations, cut away for the stream and raised into a hill over the tunnel.
import * as THREE from 'three';
import { addGrassDetail, copyPart } from './assets.js';
import { frameAt } from './frame.js';

export const TABLE = { minX: -180, maxX: 161, minZ: -150, maxZ: 131, cell: 2.4, top: -3 };
const BELOW_LINE = 0.45; // ground sits this far under the track, leaving room for the ballast
const TUNNEL_HILL = 12;
const TERRACE = 1.25; // height of each tea terrace behind the estate
const PAD_DEPTH = { town: 26, estate: 11, waterfall: 7, village: 26 }; // flat ground behind platforms

const NX = Math.round((TABLE.maxX - TABLE.minX) / TABLE.cell);
const NZ = Math.round((TABLE.maxZ - TABLE.minZ) / TABLE.cell);
export const gridX = (i) => TABLE.minX + (i / NX) * (TABLE.maxX - TABLE.minX);
export const gridZ = (j) => TABLE.minZ + (j / NZ) * (TABLE.maxZ - TABLE.minZ);
/** The finished sample area around the estate, in grid steps. Blender models this part. */
export const SAMPLE_AREA = { i0: 105, i1: NX, j0: 49, j1: 80 };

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
      if (d < 24) height = Math.min(height, p.y + Math.max(0, d - stream.halfWidth) * p.steep);
    }
    height = Math.min(height, pond.y + Math.max(0, Math.hypot(pond.x - x, pond.z - z) - 8) * 0.8);
    return { height, distance, along, across, terrace };
  }

  return { sample, streamDistance, water, fall, pond, house, estateSpot };
}

const COLORS = { low: '#8b985c', high: '#6d8650', rock: '#8a7d69' };

function finish(geometry, material) {
  geometry.computeVertexNormals();
  const { position, normal } = geometry.attributes;
  const colors = new Float32Array(position.count * 3);
  const [low, high, rock] = Object.values(COLORS).map((c) => new THREE.Color(c));
  const color = new THREE.Color();
  for (let i = 0; i < position.count; i++) {
    color.lerpColors(low, high, smoothstep(4, 20, position.getY(i)));
    color.lerp(rock, smoothstep(0.72, 0.5, normal.getY(i))).toArray(colors, i * 3);
  }
  geometry.setAttribute('color', new THREE.BufferAttribute(colors, 3));
  const mesh = new THREE.Mesh(geometry, material);
  mesh.receiveShadow = true;
  return mesh;
}

export function createTerrain(track, ground, assets) {
  const group = new THREE.Group();
  const { top } = TABLE;
  const nx = NX;
  const nz = NZ;
  const { tunnel, stations } = track.data;
  const material = addGrassDetail(new THREE.MeshStandardMaterial({ vertexColors: true, roughness: 0.95 }), assets.textures);

  // The finished area around the Tea Estate comes from Blender, already in place.
  const sample = copyPart(assets, 'ground');
  addGrassDetail(sample.children[0].material, assets.textures, {
    area: new THREE.Vector4(gridX(SAMPLE_AREA.i0), gridZ(SAMPLE_AREA.j0), gridX(SAMPLE_AREA.i1), gridZ(SAMPLE_AREA.j1)),
    low: new THREE.Color(COLORS.low),
    high: new THREE.Color(COLORS.high),
  });
  const steps = copyPart(assets, 'steps');
  for (const mesh of [...sample.children, ...steps.children]) mesh.castShadow = false; // baked in already
  group.add(sample, steps);
  const { i0, i1, j0, j1 } = SAMPLE_AREA;

  const heights = [];
  const vertices = [];
  const replaced = []; // spots around the tunnel that the finer patches below cover instead
  for (let j = 0; j <= nz; j++) {
    for (let i = 0; i <= nx; i++) {
      const x = gridX(i);
      const z = gridZ(j);
      const s = ground.sample(x, z);
      heights.push(s.height);
      vertices.push(x, s.height, z);
      replaced.push(s.across < 10 && s.distance < 11 && s.along > tunnel.start - 5 && s.along < tunnel.end + 5);
    }
  }
  const indices = [];
  for (let j = 0; j < nz; j++) {
    for (let i = 0; i < nx; i++) {
      if (i >= i0 && i < i1 && j >= j0 && j < j1) continue;
      const a = j * (nx + 1) + i;
      const b = a + 1;
      const c = a + nx + 1;
      const d = c + 1;
      if (replaced[a] || replaced[b] || replaced[c] || replaced[d]) continue;
      indices.push(a, c, b, b, c, d);
    }
  }
  const geometry = new THREE.BufferGeometry();
  geometry.setAttribute('position', new THREE.Float32BufferAttribute(vertices, 3));
  geometry.setIndex(indices);
  group.add(finish(geometry, material));

  // The hill has a sharp step at each tunnel mouth, so it is built as three separate pieces.
  const estate = stations.find((s) => s.id === 'estate').distance;
  const edge = estate + track.pointAt(estate)[2] - gridZ(j0); // where the Blender ground stops
  const patches = [
    [Math.max(tunnel.start - 10, edge), tunnel.start, false],
    [tunnel.start, tunnel.end, true],
    [tunnel.end, tunnel.end + 10, false],
  ];
  for (const [from, to, overTunnel] of patches) {
    const long = Math.ceil((to - from) / 1.2);
    const wide = 26;
    const points = [];
    const faces = [];
    for (let r = 0; r <= long; r++) {
      const { position, side } = frameAt(track, from + (r / long) * (to - from));
      for (let k = 0; k <= wide; k++) {
        const s = -15 + (k / wide) * 30;
        const x = position.x + side.x * s;
        const z = position.z + side.z * s;
        points.push(x, ground.sample(x, z, overTunnel).height + 0.01, z);
        if (r < long && k < wide) {
          const a = r * (wide + 1) + k;
          faces.push(a, a + wide + 1, a + 1, a + 1, a + wide + 1, a + wide + 2);
        }
      }
    }
    const patch = new THREE.BufferGeometry();
    patch.setAttribute('position', new THREE.Float32BufferAttribute(points, 3));
    patch.setIndex(faces);
    const mesh = finish(patch, material);
    mesh.castShadow = overTunnel;
    group.add(mesh);
  }

  // Straight sides down to a wooden table, like a model railway board.
  const rim = [];
  for (let i = 0; i <= nx; i++) rim.push(i);
  for (let j = 1; j <= nz; j++) rim.push(j * (nx + 1) + nx);
  for (let i = nx - 1; i >= 0; i--) rim.push(nz * (nx + 1) + i);
  for (let j = nz - 1; j >= 0; j--) rim.push(j * (nx + 1));
  const wall = [];
  const wallFaces = [];
  rim.forEach((v, i) => {
    wall.push(vertices[v * 3], heights[v], vertices[v * 3 + 2], vertices[v * 3], top, vertices[v * 3 + 2]);
    if (i < rim.length - 1) wallFaces.push(i * 2, i * 2 + 2, i * 2 + 1, i * 2 + 1, i * 2 + 2, i * 2 + 3);
  });
  const side = new THREE.BufferGeometry();
  side.setAttribute('position', new THREE.Float32BufferAttribute(wall, 3));
  side.setIndex(wallFaces);
  side.computeVertexNormals();
  group.add(new THREE.Mesh(side, new THREE.MeshLambertMaterial({ color: '#7d5b43', side: THREE.DoubleSide })));

  const table = new THREE.Mesh(
    new THREE.PlaneGeometry(1400, 1400).rotateX(-Math.PI / 2).translate(0, top, 0),
    new THREE.MeshLambertMaterial({ color: '#957e6a' }),
  );
  group.add(table);
  // Draw the ground after everything standing on it, so its hidden parts are skipped.
  group.traverse((o) => (o.renderOrder = 1));
  table.renderOrder = 2;
  return group;
}
