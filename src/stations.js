// The four stations and the houses behind them, all modelled in Blender. Everything is placed from
// the station's distance on the line.
import * as THREE from 'three';
import { copyPart } from './assets.js';
import { frameAt, slab, sweep } from './frame.js';

export const PLATFORM = { near: 1.55, far: 6.2, top: 0.75 };
const GROUND = -0.45; // the ground beside a platform, from the rail top

// Parts of each station. Those marked `solid` are tall: the mouse camera stays in front of them.
const PARTS = {
  town: [['town'], ['townhall', 'solid']],
  estate: [['platform'], ['factory', 'solid']],
  waterfall: [['waterfall']],
  village: [['village']],
};

// Houses: [model, away from the line, against the travel direction, turn]
const HOUSES = {
  town: [
    ['shop', 16.5, -17.5, 0.08], ['cottage_cream', 17.5, -9.5, 0], ['townhouse', 17, 9.5, 0], ['cottage_blue', 16.5, 17.5, -0.1],
    ['townhouse', 27, -14.5, 0.05], ['bungalow', 27.5, -3, 0], ['shop', 27, 8, 0], ['cottage_cream', 27, 17.5, 0.15],
  ],
  village: [
    ['cottage_blue', 13, -15, 0.2], ['cottage_cream', 13, -6, -0.08], ['townhouse', 14.5, 12, 0.1], ['cottage_blue', 13.5, 20, -0.2],
    ['bungalow', 23, -10, 0.05], ['cottage_cream', 23.5, 2, 0.2], ['cottage_blue', 23.5, 12, -0.1],
  ],
};

/** Where every house stands: [{ part, x, y, z, turn }]. The Blender ground script uses this too. */
export function housePlaces(track, ground) {
  const places = [];
  for (const { id, distance } of track.data.stations) {
    const { position: p, forward: f, side: s } = frameAt(track, distance);
    const facing = Math.atan2(-f.x, -f.z);
    for (const [part, out, back, turn] of HOUSES[id] ?? []) {
      places.push({ part, x: p.x - s.x * out - f.x * back, y: p.y + GROUND, z: p.z - s.z * out - f.z * back, turn: facing + turn });
    }
    if (id === 'estate') places.push({ part: 'house', ...ground.house, turn: facing + 0.12 });
  }
  return places;
}

export function createStations(track, ground, assets) {
  const object = new THREE.Group();
  const half = track.data.platformLength / 2;
  const marked = new THREE.MeshLambertMaterial({ color: '#e9b44c', emissive: '#e9b44c', emissiveIntensity: 0.35 });
  const line = new THREE.MeshLambertMaterial({ color: '#f7efdc', flatShading: true });
  const byId = new Map();
  const solid = [];

  for (const { id, name, distance } of track.data.stations) {
    const { near, far, top } = PLATFORM;
    const from = distance - half;
    const to = distance + half;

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
    byId.set(id, { id, name, distance, platform: place(top), markings });
    const base = place(0);
    for (const [part, tall] of PARTS[id]) {
      const copy = copyPart(assets, part);
      base.add(copy);
      if (tall) solid.push(copy.near);
    }
  }

  for (const { part, x, y, z, turn } of housePlaces(track, ground)) {
    const house = copyPart(assets, part);
    house.position.set(x, y, z);
    house.rotation.y = turn;
    object.add(house);
    solid.push(house.near);
  }

  // A floating arrow over the next stop.
  const arrow = new THREE.Mesh(new THREE.ConeGeometry(0.9, 1.8, 4).rotateX(Math.PI), marked);
  object.add(arrow);

  let current;
  return {
    object,
    byId,
    solid,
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
