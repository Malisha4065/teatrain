// Writes the track, ground heights and places of everything for the Blender scripts, using the
// game's own code, so models always line up with the line. Run: npm run layout
import { mkdirSync, readFileSync, writeFileSync } from 'node:fs';
import { createTrack } from '../src/track.js';
import { frameAt } from '../src/frame.js';
import { createGround, gridX, gridZ, NX, NZ, TABLE } from '../src/terrain.js';
import { teaSpots, treeSpots } from '../src/plants.js';
import { housePlaces } from '../src/stations.js';

const root = new URL('..', import.meta.url);
const track = createTrack(JSON.parse(readFileSync(new URL('shared/track.json', root))));
const ground = createGround(track);
const { tunnel, bridge, stations } = track.data;
const r = (v) => Math.round(v * 1000) / 1000;

const DETAIL = 3; // heights are measured this much finer than the coarse grid
const xs = Array.from({ length: NX * DETAIL + 1 }, (_, i) => gridX(i / DETAIL));
const zs = Array.from({ length: NZ * DETAIL + 1 }, (_, j) => gridZ(j / DETAIL));
const height = [];
const distance = [];
const terrace = [];
const water = [];
const covered = []; // spots around the tunnel that the shaped strips below replace
for (const z of zs) {
  for (const x of xs) {
    const s = ground.sample(x, z);
    height.push(r(s.height));
    distance.push(r(Math.min(s.distance, 60)));
    terrace.push(r(s.terrace?.slope ?? 0));
    water.push(r(Math.min(ground.streamDistance(x, z) - 2.6, Math.hypot(ground.pond.x - x, ground.pond.z - z) - 8, 60)));
    covered.push(s.across < 10 && s.distance < 11 && s.along > tunnel.start - 5 && s.along < tunnel.end + 5 ? 1 : 0);
  }
}

// The hill has a sharp step at each tunnel mouth, so it is built from three strips along the line.
const strips = [[tunnel.start - 10, tunnel.start, false], [tunnel.start, tunnel.end, true], [tunnel.end, tunnel.end + 10, false]].map(
  ([from, to, hill]) => {
    const long = Math.ceil((to - from) / 1);
    const wide = 30;
    const points = [];
    for (let k = 0; k <= long; k++) {
      const { position, side } = frameAt(track, from + (k / long) * (to - from));
      for (let n = 0; n <= wide; n++) {
        const s = -15 + (n / wide) * 30;
        const x = position.x + side.x * s;
        const z = position.z + side.z * s;
        points.push([x, ground.sample(x, z, hill).height + 0.01, z].map(r));
      }
    }
    return { long, wide, hill, points };
  },
);

const frames = (from, to) => {
  const list = [];
  for (let d = from; d <= to + 1e-6; d += 0.25) {
    const { position: p, side: s, forward: f } = frameAt(track, d);
    list.push([d, p.x, p.y, p.z, s.x, s.z, f.x, f.z].map((v) => Math.round(v * 1e5) / 1e5));
  }
  return list;
};

const estate = stations.find((s) => s.id === 'estate');
const steps = [];
for (let out = 13.4; out < 46; out += 0.55) {
  const { x, z } = ground.estateSpot(14, out);
  const { terrace: t } = ground.sample(x, z);
  if (t) steps.push([x, track.pointAt(estate.distance)[1] + t.level * 1.25, z].map(r));
}

const houses = housePlaces(track, ground);
const tea = teaSpots(ground);
const trees = treeSpots(track, ground);
mkdirSync(new URL('blender/.cache/', root), { recursive: true });
writeFileSync(
  new URL('blender/.cache/layout.json', root),
  JSON.stringify({
    table: TABLE,
    detail: DETAIL,
    xs: xs.map(r),
    zs: zs.map(r),
    height,
    distance,
    terrace,
    water,
    covered,
    strips,
    stations: stations.map(({ id, distance: d }) => {
      const { position: p, forward: f } = frameAt(track, d);
      return { id, position: [p.x, p.y, p.z].map(r), forward: [f.x, f.z].map((v) => Math.round(v * 1e5) / 1e5) };
    }),
    bridge: { start: bridge.start, end: bridge.end, frames: frames(bridge.start - 2, bridge.end + 2) },
    tunnel: { start: tunnel.start, end: tunnel.end, frames: frames(tunnel.start - 2, tunnel.end + 2) },
    stream: ground.water.map((p) => [p.x, p.y, p.z].map(r)),
    houses: houses.map(({ part, x, y, z, turn }) => [part, r(x), r(y), r(z), r(turn)]),
    tea: tea.map(({ x, y, z, size }) => [x, y, z, size].map(r)),
    trees: trees.map(({ x, y, z, size, turn }) => [x, y, z, size, turn].map(r)),
    steps,
  }),
);
console.log('grid', xs.length, 'x', zs.length, 'tea', tea.length, 'trees', trees.length, 'steps', steps.length, 'houses', houses.length);
