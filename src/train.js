// The block train. Each vehicle rests on two wheel sets that follow the curve separately,
// so the train bends through corners like a real one.
import * as THREE from 'three';

const RED = '#b23a32';
const CREAM = '#f3e3c3';
const DARK = '#3b3532';
const WHEEL_RADIUS = 0.42;

// Front to back. `offset` is how far the middle of the vehicle is behind the front of the train.
const VEHICLES = [
  { build: buildEngine, offset: 3.2, wheelbase: 3.6 },
  { build: buildCarriage, offset: 9.9, wheelbase: 3.8 },
  { build: buildCarriage, offset: 16.6, wheelbase: 3.8 },
];
export const TRAIN_LENGTH = 19.7;

const materials = Object.fromEntries(
  Object.entries({ red: RED, cream: CREAM, dark: DARK, glass: '#6f8a94', brass: '#d9a441', roof: '#d8c6a4' }).map(([name, color]) => [
    name,
    new THREE.MeshStandardMaterial({ color, roughness: 0.55 }),
  ]),
);

function add(parent, geometry, material, x, y, z) {
  const mesh = new THREE.Mesh(geometry, materials[material]);
  mesh.position.set(x, y, z);
  mesh.castShadow = mesh.receiveShadow = true;
  parent.add(mesh);
  return mesh;
}
const box = (w, h, l) => new THREE.BoxGeometry(w, h, l);
const barrel = (r, l) => new THREE.CylinderGeometry(r, r, l, 20).rotateX(Math.PI / 2);

function addWheels(group, positions) {
  const geometry = new THREE.CylinderGeometry(WHEEL_RADIUS, WHEEL_RADIUS, 0.16, 14).rotateZ(Math.PI / 2);
  const spoke = box(0.18, WHEEL_RADIUS * 1.5, 0.12);
  return positions.map((z) => {
    const axle = new THREE.Group();
    axle.position.set(0, WHEEL_RADIUS, z);
    for (const x of [-0.75, 0.75]) {
      add(axle, geometry, 'dark', x, 0, 0);
      add(axle, spoke, 'brass', x, 0, 0);
    }
    group.add(axle);
    return axle;
  });
}

// Models face +Z and stand on the rails at y = 0.
function buildEngine(group) {
  add(group, box(1.9, 0.35, 6.2), 'dark', 0, 0.85, 0);
  add(group, barrel(0.85, 3.6), 'red', 0, 1.85, 1.0);
  add(group, barrel(0.9, 0.35), 'dark', 0, 1.85, 2.85);
  add(group, new THREE.CylinderGeometry(0.34, 0.26, 1.0, 14), 'dark', 0, 3.1, 2.2);
  add(group, new THREE.SphereGeometry(0.36, 14, 10), 'brass', 0, 2.75, 0.8);
  add(group, box(2.1, 1.7, 2.0), 'red', 0, 1.85, -1.8);
  add(group, box(2.14, 0.65, 1.3), 'glass', 0, 2.25, -1.8);
  add(group, box(2.4, 0.2, 2.5), 'roof', 0, 2.8, -1.8);
  add(group, box(2.0, 0.3, 0.25), 'red', 0, 0.8, 3.1);
  return addWheels(group, [-2.2, -0.7, 0.8, 2.2]);
}

function buildCarriage(group) {
  add(group, box(1.9, 0.3, 6.0), 'dark', 0, 0.85, 0);
  add(group, box(2.1, 0.9, 6.0), 'red', 0, 1.4, 0);
  add(group, box(2.1, 0.8, 6.0), 'cream', 0, 2.25, 0);
  for (const z of [-2.1, -0.7, 0.7, 2.1]) add(group, box(2.14, 0.55, 0.95), 'glass', 0, 2.22, z);
  add(group, box(2.35, 0.22, 6.3), 'roof', 0, 2.75, 0);
  add(group, box(0.25, 0.2, 0.9), 'dark', 0, 0.8, 3.3); // coupling to the vehicle in front
  return addWheels(group, [-2.3, -1.5, 1.5, 2.3]);
}

export function createTrain(track) {
  const object = new THREE.Group();
  const vehicles = VEHICLES.map(({ build, offset, wheelbase }) => {
    const group = new THREE.Group();
    const axles = build(group);
    object.add(group);
    return { group, axles, offset, wheelbase };
  });

  const front = new THREE.Vector3();
  const back = new THREE.Vector3();

  /** Places the train with its front at `distance` along the line. */
  function update(distance) {
    for (const { group, axles, offset, wheelbase } of vehicles) {
      const middle = distance - offset;
      front.fromArray(track.pointAt(middle + wheelbase / 2));
      back.fromArray(track.pointAt(middle - wheelbase / 2));
      group.position.addVectors(front, back).multiplyScalar(0.5);
      group.lookAt(front);
      for (const axle of axles) axle.rotation.x = distance / WHEEL_RADIUS;
    }
  }

  return { object, vehicles, update };
}
