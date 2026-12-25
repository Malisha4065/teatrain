// The train. Each vehicle rests on two points that follow the curve separately, so the train
// bends through corners like a real one. Wheels and side rods turn with the distance travelled.
import * as THREE from 'three';
import { copyPart } from './assets.js';

const CRANK = 0.22; // matches blender/train.py

// Front to back. `offset` is how far the middle of the vehicle is behind the front of the train.
const VEHICLES = [
  {
    body: 'engine',
    offset: 3.2,
    wheelbase: 3.6,
    axles: [['pilot', 0.36, 2.28], ['driver', 0.55, 1.05], ['driver', 0.55, -0.2], ['driver', 0.55, -1.45]],
    rods: { radius: 0.55, z: -0.2, x: 0.92 },
  },
  ...[9.9, 16.6].map((offset) => ({
    body: 'carriage',
    offset,
    wheelbase: 3.8,
    axles: [-2.3, -1.5, 1.5, 2.3].map((z) => ['wheelset', 0.42, z]),
  })),
];
export const TRAIN_LENGTH = 19.7;

export function createTrain(track, assets) {
  const object = new THREE.Group();
  const vehicles = VEHICLES.map(({ body, offset, wheelbase, axles, rods }) => {
    const group = copyPart(assets, body);
    const wheels = axles.map(([part, radius, z]) => {
      const axle = copyPart(assets, part);
      axle.position.set(0, radius, z);
      group.add(axle);
      return { axle, radius };
    });
    const sides = (rods ? [-1, 1] : []).map((s) => {
      const rod = copyPart(assets, 'rod');
      rod.position.x = s * rods.x;
      rod.rotation.y = s > 0 ? 0 : Math.PI;
      group.add(rod);
      return rod;
    });
    object.add(group);
    return { group, wheels, rods, sides, offset, wheelbase };
  });

  const front = new THREE.Vector3();
  const back = new THREE.Vector3();

  /** Places the train with its front at `distance` along the line. */
  function update(distance) {
    for (const { group, wheels, rods, sides, offset, wheelbase } of vehicles) {
      const middle = distance - offset;
      front.fromArray(track.pointAt(middle + wheelbase / 2));
      back.fromArray(track.pointAt(middle - wheelbase / 2));
      group.position.addVectors(front, back).multiplyScalar(0.5);
      group.lookAt(front);
      for (const { axle, radius } of wheels) axle.rotation.x = distance / radius;
      for (const rod of sides) {
        const turn = distance / rods.radius;
        rod.position.y = rods.radius + CRANK * Math.cos(turn);
        rod.position.z = rods.z + CRANK * Math.sin(turn);
      }
    }
  }

  return { object, vehicles, update };
}
