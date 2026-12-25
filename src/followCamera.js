// The follow camera rides above the line behind the train. Because it uses the track curve,
// it swings gently through bends and can never end up inside a hill or a tree.
import * as THREE from 'three';
import { TRAIN_LENGTH } from './train.js';

const BEHIND = TRAIN_LENGTH + 10;
const HEIGHT = 9.5;
const SIDE = 4;
const LOOK_BACK = 11; // looks at a spot this far behind the front of the train
const LAG = 0.55; // seconds the camera trails behind speed changes

export function createFollowCamera(track, camera) {
  let trailing = null;
  const target = new THREE.Vector3();
  const forward = new THREE.Vector3();
  const position = new THREE.Vector3();

  return function update(distance, dt) {
    if (trailing === null) trailing = distance;
    trailing += (distance - trailing) * (1 - Math.exp(-dt / LAG));

    position.fromArray(track.pointAt(trailing - BEHIND));
    forward.fromArray(track.tangentAt(trailing - BEHIND));
    camera.position.set(position.x + forward.z * SIDE, position.y + HEIGHT, position.z - forward.x * SIDE);

    target.fromArray(track.pointAt((trailing + distance) / 2 - LOOK_BACK));
    camera.lookAt(target.x, target.y + 2, target.z);
  };
}
