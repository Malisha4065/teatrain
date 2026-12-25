// Three cameras: follow (behind and above), side (level with the train) and wide (the whole table).
// The mouse can turn and zoom each of them around the train (see look.js), and `solid` things such
// as buildings never come between the two.
import * as THREE from 'three';
import { TRAIN_LENGTH } from './train.js';
import { createLook } from './look.js';
import { smoothstep } from './terrain.js';

const LAG = 0.55; // seconds the cameras trail behind speed changes
const BLEND = 1.1; // seconds to glide from one camera to the next
const mix = (a, b, t) => a + (b - a) * t;

export const CAMERAS = [
  { id: 'follow', name: 'Follow camera', fog: [80, 330], shadow: 90 },
  { id: 'side', name: 'Side camera', fog: [70, 260], shadow: 90 },
  { id: 'wide', name: 'Wide camera', fog: [240, 900], shadow: 380 },
];

export function createCameras(track, ground, camera, fog, solid = []) {
  const { tunnel } = track.data;
  const pose = { position: new THREE.Vector3(), look: new THREE.Vector3() };
  const from = { position: new THREE.Vector3(), look: new THREE.Vector3(), fog: [...CAMERAS[0].fog] };
  const shown = { position: new THREE.Vector3(), look: new THREE.Vector3() };
  let mode = 0;
  let blend = 1;
  let trailing = null;
  let sideHeight = null;
  const look = createLook();
  const pivot = new THREE.Vector3();
  const arm = new THREE.Spherical();
  const offset = new THREE.Vector3();

  const ray = new THREE.Raycaster();

  /** Swings the camera around the train, or around the middle of the view for the wide camera. */
  function lookAround(id) {
    if (look.amount < 0.001) return;
    const middle = trailing - TRAIN_LENGTH / 2;
    if (id === 'wide') pivot.copy(pose.look);
    else beside(pivot, middle, 0, 2);
    // Inside the tunnel there is only room behind the train.
    const at = track.wrap(middle);
    const free = id === 'follow' ? 1 - smoothstep(tunnel.start - 24, tunnel.start - 6, at) * smoothstep(tunnel.end + 26, tunnel.end + 8, at) : 1;
    arm.setFromVector3(offset.subVectors(pose.position, pivot));
    arm.radius *= 1 + (look.zoom - 1) * free;
    arm.theta += look.yaw * free;
    if (look.pitch * free) arm.phi = Math.min(1.53, Math.max(0.12, arm.phi - look.pitch * free));
    pose.position.setFromSpherical(arm).add(pivot);
    const floor = ground.sample(pose.position.x, pose.position.z, true).height + 1.3;
    if (free > 0.5 && pose.position.y < floor) pose.position.y = floor;
    if (id !== 'wide') {
      // Stay on this side of any building between the train and the camera.
      const reach = offset.subVectors(pose.position, pivot).length();
      ray.set(pivot, offset.normalize());
      ray.far = reach + 1;
      const [hit] = ray.intersectObjects(solid, false);
      if (hit) pose.position.copy(pivot).addScaledVector(offset, Math.max(4, hit.distance - 1));
    }
    pose.look.lerp(pivot, look.amount * free);
  }

  /** A point beside and above the line. */
  function beside(out, distance, side, height) {
    const p = track.pointAt(distance);
    const f = track.tangentAt(distance);
    const l = Math.hypot(f[0], f[2]);
    return out.set(p[0] + (f[2] / l) * side, p[1] + height, p[2] - (f[0] / l) * side);
  }

  const place = {
    // Rides above the line, so it swings through bends and never enters a hill or a tree.
    // It sits towards the platform side, so waiting passengers stay in view.
    // Near the tunnel it dips down and closes in, and goes through behind the train.
    follow(distance) {
      const behind = TRAIN_LENGTH + 10;
      const at = track.wrap(trailing - behind);
      const dip = smoothstep(tunnel.start - 40, tunnel.start - 16, at) * smoothstep(tunnel.end + 24, tunnel.end + 2, at);
      beside(pose.position, trailing - mix(behind, TRAIN_LENGTH + 5.5, dip), mix(-4.5, 0, dip), mix(9.5, 3.8, dip));
      beside(pose.look, (trailing + distance) / 2 - 11, 0, 2);
    },
    side(distance, dt) {
      const middle = trailing - TRAIN_LENGTH / 2;
      beside(pose.position, middle, 19, 6.5);
      const wanted = Math.max(pose.position.y, ground.sample(pose.position.x, pose.position.z).height + 3);
      sideHeight = sideHeight === null ? wanted : mix(sideHeight, wanted, 1 - Math.exp(-dt / 0.6));
      pose.position.y = sideHeight;
      beside(pose.look, (middle + distance - TRAIN_LENGTH / 2) / 2, 0, 2);
    },
    wide(distance) {
      const far = Math.max(1, 1.6 / camera.aspect);
      pose.position.set(-10, 190 * far, 232 * far);
      beside(pose.look, distance - TRAIN_LENGTH / 2, 0, 0);
      pose.look.lerp(shown.look.set(-10, 0, 5), 0.75);
    },
  };

  return {
    look,
    get current() {
      return CAMERAS[mode];
    },
    next() {
      from.position.copy(camera.position);
      from.look.copy(from.lastLook ?? pose.look);
      from.fog = [fog.near, fog.far];
      mode = (mode + 1) % CAMERAS.length;
      blend = 0;
      sideHeight = null;
      look.reset();
      return CAMERAS[mode];
    },
    reset() {
      trailing = null;
      look.reset();
    },
    update(distance, dt, speed = 0) {
      if (trailing === null) trailing = distance;
      trailing += (distance - trailing) * (1 - Math.exp(-dt / LAG));
      const { id, fog: range } = CAMERAS[mode];
      place[id](distance, dt);
      look.update(dt, id !== 'wide' && Math.abs(speed) > 1);
      lookAround(id);

      blend = Math.min(1, blend + dt / BLEND);
      const t = smoothstep(0, 1, blend);
      camera.position.lerpVectors(from.position, pose.position, t);
      shown.look.lerpVectors(from.look, pose.look, t);
      from.lastLook = (from.lastLook ?? new THREE.Vector3()).copy(shown.look);
      fog.near = mix(from.fog[0], range[0], t);
      fog.far = mix(from.fog[1], range[1], t);
      camera.lookAt(shown.look);
    },
  };
}
