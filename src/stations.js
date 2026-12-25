// The four stations: the Tea Estate from Blender, the others in plain shapes for now. Everything is placed from the station's distance on the line.
import * as THREE from 'three';
import { copyPart } from './assets.js';
import { frameAt, slab, sweep } from './frame.js';

export const PLATFORM = { near: 1.55, far: 6.2, top: 0.75 };

const lambert = (color) => new THREE.MeshLambertMaterial({ color, flatShading: true });
const wall = lambert('#efe4cd');
const wallBlue = lambert('#a9c0c4');
const wallOchre = lambert('#d9b77c');
const tin = lambert('#a8604a');
const tinGrey = lambert('#8b9699');
const wood = lambert('#7a5a44');
const window_ = lambert('#5d757e');
const paving = lambert('#b9ad9b');
const line = lambert('#f7efdc');

function shaded(mesh) {
  mesh.castShadow = mesh.receiveShadow = true;
  return mesh;
}

function box(parent, material, w, h, l, x, y, z) {
  const mesh = shaded(new THREE.Mesh(new THREE.BoxGeometry(w, h, l), material));
  mesh.position.set(x, y + h / 2, z);
  parent.add(mesh);
  return mesh;
}

/** Gable roof with its ridge along z. */
function roof(parent, material, w, h, l, x, y, z) {
  const shape = new THREE.Shape([new THREE.Vector2(-w / 2, 0), new THREE.Vector2(w / 2, 0), new THREE.Vector2(0, h)]);
  const mesh = shaded(new THREE.Mesh(new THREE.ExtrudeGeometry(shape, { depth: l, bevelEnabled: false }).translate(0, 0, -l / 2), material));
  mesh.position.set(x, y, z);
  parent.add(mesh);
}

function house(parent, x, z, turn, { w = 4, h = 2.6, l = 5, walls = wall, top = tin } = {}) {
  const group = new THREE.Group();
  box(group, walls, w, h, l, 0, 0, 0);
  roof(group, top, w + 1, 1.6, l + 0.9, 0, h, 0);
  box(group, wood, 0.12, 1.7, 0.9, -w / 2, 0, 0);
  for (const s of [-1, 1]) box(group, window_, 0.12, 0.8, 0.8, -w / 2, 1, s * l * 0.32);
  group.position.set(x, 0, z);
  group.rotation.y = turn;
  parent.add(group);
}

/** Open shelter on the platform: posts and a roof. */
function shelter(parent, x, z, l, top) {
  for (const s of [-1, 0, 1]) box(parent, wood, 0.22, 2.7, 0.22, x + 1.7, 0, z + (s * (l - 1)) / 2);
  roof(parent, top, 2.6, 0.9, l, x + 1.3, 2.7, z);
}

function nameBoard(name) {
  const canvas = document.createElement('canvas');
  canvas.width = 512;
  canvas.height = 112;
  const g = canvas.getContext('2d');
  g.fillStyle = '#f7efdc';
  g.fillRect(0, 0, 512, 112);
  g.strokeStyle = '#a5382f';
  g.lineWidth = 8;
  g.strokeRect(10, 10, 492, 92);
  g.fillStyle = '#3a302a';
  g.font = '700 56px "Trebuchet MS", "Segoe UI", sans-serif';
  g.textAlign = 'center';
  g.textBaseline = 'middle';
  g.fillText(name, 256, 59);
  const texture = new THREE.CanvasTexture(canvas);
  texture.colorSpace = THREE.SRGBColorSpace;
  texture.anisotropy = 8;
  return texture;
}

// In every builder: x points away from the track, z points against the travel direction,
// y = 0 is the platform top (or the ground, for `land`).
const BUILD = {
  town(platform, land) {
    box(platform, wall, 3.6, 3.4, 11, 8.6, -0.75, 0);
    roof(platform, tin, 4.8, 1.9, 12, 8.6, 2.65, 0);
    box(platform, wallOchre, 2.6, 8, 2.6, 9.4, -0.75, -7.2);
    roof(platform, tin, 3.4, 1.8, 3.4, 9.4, 7.25, -7.2);
    box(platform, line, 0.2, 1.4, 1.4, 8, 5.2, -7.2);
    for (const s of [-1, 0, 1]) box(platform, window_, 0.12, 1.5, 1.4, 6.78, 0.4, s * 3.3);
    shelter(platform, 4, 0, 11, tinGrey);
    [[16, -18, 0.1, { walls: wallBlue }], [17, -10, 0, {}], [17, 9, 0, { walls: wallOchre }], [16, 17, -0.1, { top: tinGrey }],
      [26, -14, 0.1, { h: 4.2, w: 5 }], [27, -3, 0, { walls: wallOchre, h: 3.6, l: 8 }], [26, 8, 0, { walls: wallBlue, h: 4.4, top: tinGrey }], [27, 18, 0.2, {}],
    ].forEach(([x, z, r, o]) => house(land, x, z, r, o));
  },
  waterfall(platform) {
    shelter(platform, 3.8, 7, 7, tin);
    for (let i = 0; i <= 13; i++) box(platform, wood, 0.16, 1.1, 0.16, 6, 0, -13 + i * 2);
    box(platform, wood, 0.18, 0.14, 26, 6, 1.05, 0);
  },
  village(platform, land) {
    shelter(platform, 4, -4, 7, tin);
    [[12, -14, 0.2, { walls: wallBlue }], [11.5, -4, -0.1, {}], [12.5, 6, 0.1, { walls: wallOchre, top: tinGrey }], [12, 16, -0.2, {}],
      [22, -9, 0, { top: tinGrey }], [23, 2, 0.2, { walls: wallBlue }], [22, 13, -0.1, { walls: wallOchre }],
    ].forEach(([x, z, r, o]) => house(land, x, z, r, o));
  },
};

export function createStations(track, ground, assets) {
  const object = new THREE.Group();
  const half = track.data.platformLength / 2;
  const marked = new THREE.MeshLambertMaterial({ color: '#e9b44c', emissive: '#e9b44c', emissiveIntensity: 0.35 });
  const byId = new Map();

  for (const { id, name, distance } of track.data.stations) {
    const { near, far, top } = PLATFORM;
    const from = distance - half;
    const to = distance + half;
    const finished = id === 'estate'; // modelled in Blender; the others are stand-ins until stage 4
    if (!finished) object.add(shaded(new THREE.Mesh(sweep(track, slab(-far, -near, -0.6, top), 2, from, to), paving)));

    // The marked stopping area: an edge stripe with a cross stripe at each end.
    const markings = new THREE.Group();
    const stripe = (a, b, s0, s1) => markings.add(new THREE.Mesh(sweep(track, slab(-s1, -s0, top, top + 0.03), 2, a, b), line));
    stripe(from, to, near + 0.05, near + 0.5);
    stripe(from, from + 0.6, near + 0.5, far);
    stripe(to - 0.6, to, near + 0.5, far);
    object.add(markings);

    const { position, forward, side } = frameAt(track, distance);
    const basis = new THREE.Matrix4().makeBasis(side.clone().negate(), new THREE.Vector3(0, 1, 0), forward.clone().negate());
    const place = (y) => {
      const group = new THREE.Group();
      group.applyMatrix4(basis);
      group.position.copy(position).y += y;
      object.add(group);
      return group;
    };
    const platform = place(top);
    byId.set(id, { id, name, distance, platform, markings });
    if (finished) {
      place(0).add(copyPart(assets, 'platform'), copyPart(assets, 'factory'));
      const house = copyPart(assets, 'house');
      house.position.copy(ground.house);
      house.rotation.y = platform.rotation.y + 0.12;
      object.add(house);
      continue;
    }
    BUILD[id](platform, place(-0.5));

    // Name boards face the line, one near each end.
    const face = new THREE.MeshLambertMaterial({ map: nameBoard(name) });
    for (const z of [-10.5, 10.5]) {
      for (const s of [-1.6, 1.6]) box(platform, wood, 0.16, 2, 0.16, 5.5, 0, z + s);
      const sign = shaded(new THREE.Mesh(new THREE.BoxGeometry(0.14, 0.9, 4.1), [wood, face, wood, wood, wood, wood]));
      sign.position.set(5.4, 2, z);
      platform.add(sign);
    }
  }

  // A floating arrow over the next stop.
  const arrow = new THREE.Mesh(new THREE.ConeGeometry(0.9, 1.8, 4).rotateX(Math.PI), marked);
  object.add(arrow);

  let current;
  return {
    object,
    byId,
    /** Highlights the station with this id, or none. */
    update(id, time) {
      if (id !== current) {
        for (const s of byId.values()) for (const mesh of s.markings.children) mesh.material = s.id === id ? marked : line;
        current = id;
        arrow.visible = Boolean(id);
        if (id) byId.get(id).platform.getWorldPosition(arrow.position);
      }
      if (id) {
        arrow.position.y = byId.get(id).platform.position.y + 7 + Math.sin(time * 2) * 0.4;
        arrow.rotation.y = time * 0.8;
      }
    },
  };
}
