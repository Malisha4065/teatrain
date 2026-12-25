// Writes the track, ground heights and plant rows for the Blender scripts, using the game's own
// code, so models always line up with the line. Run: npm run layout
import { mkdirSync, readFileSync, writeFileSync } from 'node:fs';
import { createTrack } from '../src/track.js';
import { createGround, gridX, gridZ, SAMPLE_AREA } from '../src/terrain.js';
import { teaSpots } from '../src/plants.js';

const root = new URL('..', import.meta.url);
const track = createTrack(JSON.parse(readFileSync(new URL('shared/track.json', root))));
const ground = createGround(track);
const r = (v) => Math.round(v * 1000) / 1000;

const DETAIL = 3; // Blender's grid is this much finer than the game's
const { i0, i1, j0, j1 } = SAMPLE_AREA;
const nx = (i1 - i0) * DETAIL;
const nz = (j1 - j0) * DETAIL;
const xs = Array.from({ length: nx + 1 }, (_, i) => gridX(i0 + i / DETAIL));
const zs = Array.from({ length: nz + 1 }, (_, j) => gridZ(j0 + j / DETAIL));
const points = zs.map((z) => xs.map((x) => ground.sample(x, z)));
const height = points.map((row) => row.map((p) => p.height));
// Along the border, follow the game's coarser ground exactly so there are no gaps.
const straighten = (get, set, n) => {
  for (let i = 0; i < n; i++) {
    const k = Math.floor(i / DETAIL) * DETAIL;
    const t = (i - k) / DETAIL;
    if (t) set(i, get(k) * (1 - t) + get(k + DETAIL) * t);
  }
};
for (const j of [0, nz]) straighten((i) => height[j][i], (i, v) => (height[j][i] = v), nx);
for (const i of [0, nx]) straighten((j) => height[j][i], (j, v) => (height[j][i] = v), nz);

const station = track.data.stations.find((s) => s.id === 'estate');
const steps = [];
for (let out = 13.4; out < 46; out += 0.55) {
  const { x, z } = ground.estateSpot(14, out);
  const { terrace } = ground.sample(x, z);
  if (terrace) steps.push([x, track.pointAt(station.distance)[1] + terrace.level * 1.25, z].map(r));
}

mkdirSync(new URL('blender/.cache/', root), { recursive: true });
writeFileSync(
  new URL('blender/.cache/layout.json', root),
  JSON.stringify({
    xs: xs.map(r),
    zs: zs.map(r),
    height: height.map((row) => row.map(r)),
    distance: points.map((row) => row.map((p) => r(p.distance))),
    terrace: points.map((row) => row.map((p) => r(p.terrace?.slope ?? 0))),
    station: { position: track.pointAt(station.distance).map(r), forward: track.tangentAt(station.distance).map(r) },
    line: Array.from({ length: 140 }, (_, i) => track.pointAt(120 + i).map(r)),
    house: [ground.house.x, ground.house.y, ground.house.z].map(r),
    tea: teaSpots(ground).map(({ x, y, z, size }) => [x, y, z, size].map(r)),
    steps,
  }),
);
console.log('area', [xs[0], xs.at(-1), zs[0], zs.at(-1)].map(r).join(' '), 'grid', nx, 'x', nz, 'tea', teaSpots(ground).length, 'steps', steps.length, 'house', ground.house);
