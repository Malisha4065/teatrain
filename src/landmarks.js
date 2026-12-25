// The stone arch bridge, tunnel, stream and waterfall, in plain shapes.
import * as THREE from 'three';
import { frameAt, slab, sweep } from './frame.js';

const stone = new THREE.MeshLambertMaterial({ color: '#b5ab9b', flatShading: true });
const darkStone = new THREE.MeshLambertMaterial({ color: '#6b635b', side: THREE.DoubleSide, flatShading: true });
const waterMaterial = new THREE.MeshStandardMaterial({ color: '#7fb0bf', roughness: 0.25, side: THREE.DoubleSide });
const foam = new THREE.MeshLambertMaterial({ color: '#eaf4f5', side: THREE.DoubleSide });

function shaded(mesh) {
  mesh.castShadow = mesh.receiveShadow = true;
  return mesh;
}

/** An arched wall drawn flat (x along the line, y up), then bent to follow the track. */
export function createBridge(track) {
  const { start, end } = track.data.bridge;
  const group = new THREE.Group();
  const length = end - start;
  const arches = 3;
  const pier = 1.8;
  const span = (length - 6 - pier * (arches - 1)) / arches;
  const deck = -0.5;
  const foot = -9.5;

  // Columns along the line, each from the underside up to the deck. Pier edges get two columns.
  const columns = [[0, foot]];
  for (let i = 0; i < arches; i++) {
    const left = 3 + i * (span + pier);
    const spring = deck - 0.9 - span / 2;
    columns.push([left, foot]);
    for (let a = 0; a <= 16; a++) {
      const t = Math.PI * (1 - a / 16);
      columns.push([left + (span / 2) * (1 + Math.cos(t)), spring + (Math.sin(t) * span) / 2]);
    }
    columns.push([left + span, foot]);
  }
  columns.push([length, foot]);

  const half = 2.5;
  const vertices = [];
  const indices = [];
  columns.forEach(([x, low], i) => {
    const { position: p, side } = frameAt(track, start + x);
    for (const [s, y] of [[-half, low], [-half, deck], [half, deck], [half, low]]) {
      vertices.push(p.x + side.x * s, p.y + y, p.z + side.z * s);
    }
    if (i === 0) return;
    const n = i * 4;
    for (let k = 0; k < 4; k++) {
      const next = (k + 1) % 4;
      indices.push(n - 4 + k, n + k, n - 4 + next, n - 4 + next, n + k, n + next);
    }
  });
  const geometry = new THREE.BufferGeometry();
  geometry.setAttribute('position', new THREE.Float32BufferAttribute(vertices, 3));
  geometry.setIndex(indices);
  geometry.computeVertexNormals();
  group.add(shaded(new THREE.Mesh(geometry, stone)));
  for (const x of [-2.35, 2.35]) {
    group.add(shaded(new THREE.Mesh(sweep(track, slab(x - 0.2, x + 0.2, deck, 0.55), 1, start, end), stone)));
  }
  return group;
}

export const BORE = { half: 2.6, spring: 2.6 }; // tunnel opening: straight walls, then a round top

export function createTunnel(track) {
  const { start, end } = track.data.tunnel;
  const group = new THREE.Group();
  const { half, spring } = BORE;
  const arch = [];
  for (let a = 0; a <= 12; a++) arch.push([-half * Math.cos((Math.PI * a) / 12), spring + half * Math.sin((Math.PI * a) / 12)]);

  const lining = [[-half, -0.6], ...arch, [half, -0.6]];
  const inner = sweep(track, lining, 2, start, end);
  // Only the walls: drop the end caps that sweep() adds.
  inner.setIndex(Array.from(inner.index.array).slice(0, Math.round((end - start) / 2) * lining.length * 6));
  group.add(new THREE.Mesh(inner, darkStone));

  const face = new THREE.Shape([[-8.4, -1], [8.4, -1], [8.4, 5], [5, 7.6], [-5, 7.6], [-8.4, 5]].map(([x, y]) => new THREE.Vector2(x, y)));
  face.holes.push(new THREE.Path([[-half, -0.9], [half, -0.9], ...arch.slice().reverse()].map(([x, y]) => new THREE.Vector2(x, y))));
  const geometry = new THREE.ExtrudeGeometry(face, { depth: 1, bevelEnabled: false }).translate(0, 0, -0.5);
  for (const d of [start, end]) {
    const { position, forward, side } = frameAt(track, d);
    const portal = shaded(new THREE.Mesh(geometry, stone));
    portal.matrixAutoUpdate = false;
    portal.matrix.makeBasis(side, new THREE.Vector3(0, 1, 0), new THREE.Vector3(forward.x, 0, forward.z).normalize());
    portal.matrix.setPosition(position);
    group.add(portal);
  }
  return group;
}

export function createWater(track, ground) {
  const group = new THREE.Group();
  const { water, fall, pond } = ground;
  const width = track.data.stream.halfWidth + 0.7;

  const vertices = [];
  const indices = [];
  water.forEach((p, i) => {
    const a = water[Math.max(0, i - 1)];
    const b = water[Math.min(water.length - 1, i + 1)];
    const l = Math.hypot(b.x - a.x, b.z - a.z);
    const nx = -(b.z - a.z) / l;
    const nz = (b.x - a.x) / l;
    vertices.push(p.x + nx * width, p.y + 0.45, p.z + nz * width, p.x - nx * width, p.y + 0.45, p.z - nz * width);
    if (i) indices.push(i * 2 - 2, i * 2, i * 2 - 1, i * 2 - 1, i * 2, i * 2 + 1);
  });
  const geometry = new THREE.BufferGeometry();
  geometry.setAttribute('position', new THREE.Float32BufferAttribute(vertices, 3));
  geometry.setIndex(indices);
  geometry.computeVertexNormals();
  const stream = new THREE.Mesh(geometry, waterMaterial);
  const disc = (radius, p) => new THREE.Mesh(new THREE.CircleGeometry(radius, 28).rotateX(-Math.PI / 2).translate(p.x, p.y + 0.47, p.z), waterMaterial);
  for (const mesh of [stream, disc(8.7, pond), disc(5.2, fall)]) {
    mesh.receiveShadow = true;
    group.add(mesh);
  }

  // The fall: a curved white sheet from the cliff top to the pool, with rocks around it.
  const topY = ground.sample(fall.x, fall.z - 13).height;
  const drop = topY - fall.y;
  const sheet = new THREE.PlaneGeometry(7, 1, 6, 14);
  const position = sheet.attributes.position;
  for (let i = 0; i < position.count; i++) {
    const t = 0.5 - position.getY(i); // 0 at the top, 1 at the pool
    const x = position.getX(i);
    position.setXYZ(i, fall.x + x * (0.8 + t * 0.35), topY + 0.4 - drop * t ** 1.6, fall.z - 13 + 10.5 * Math.sqrt(t) - Math.abs(x) * 0.18);
  }
  sheet.computeVertexNormals();
  group.add(new THREE.Mesh(sheet, foam));

  const rock = new THREE.DodecahedronGeometry(1);
  for (const [x, y, z, s] of [
    [-8, 0.7, -9.5, 4.4], [8.2, 0.62, -9.5, 4.8], [-7.6, 0.25, -5, 3], [7.8, 0.2, -4.5, 3.2],
    [-3.4, 0.03, -1.5, 1.3], [3.8, 0.03, -0.5, 1.6], [0.8, 0.02, -1.8, 1.1], [-4.5, 0.02, 2, 1],
  ]) {
    const mesh = shaded(new THREE.Mesh(rock, stone));
    mesh.position.set(fall.x + x, fall.y + drop * y, fall.z + z);
    mesh.scale.set(s, s * 1.25, s * 0.9);
    mesh.rotation.set(x, z, s);
    group.add(mesh);
  }
  return group;
}
