import * as THREE from 'three';
import trackData from '../shared/track.json';
import { createTrack } from './track.js';
import { createDrive, updateDrive } from './drive.js';
import { createInput } from './input.js';
import { createGround, createPlaceholderTrees, createTerrain } from './terrain.js';
import { createRailway } from './railway.js';
import { createTrain } from './train.js';
import { createFollowCamera } from './followCamera.js';
import { createHud } from './hud.js';

const canvas = document.getElementById('game');
const renderer = new THREE.WebGLRenderer({ canvas, antialias: true, powerPreference: 'high-performance' });
renderer.toneMapping = THREE.ACESFilmicToneMapping;
renderer.shadowMap.enabled = true;

const scene = new THREE.Scene();
const MIST = '#cfdbe0';
scene.background = new THREE.Color(MIST);
scene.fog = new THREE.Fog(MIST, 70, 260);
const camera = new THREE.PerspectiveCamera(48, 1, 0.5, 400);

// Early morning: warm low sun, cool blue fill.
scene.add(new THREE.HemisphereLight('#c3d8ec', '#6f7a58', 1.7));
const sun = new THREE.DirectionalLight('#ffd9a3', 3);
const SUN_OFFSET = new THREE.Vector3(-55, 48, 30);
const SHADOW_SIZE = 90;
sun.castShadow = true;
sun.shadow.mapSize.set(2048, 2048);
sun.shadow.normalBias = 0.05;
Object.assign(sun.shadow.camera, {
  left: -SHADOW_SIZE / 2, right: SHADOW_SIZE / 2, top: SHADOW_SIZE / 2, bottom: -SHADOW_SIZE / 2, near: 1, far: 180,
});
scene.add(sun, sun.target);

const track = createTrack(trackData);
const ground = createGround(track);
const train = createTrain(track);
scene.add(createTerrain(ground), createPlaceholderTrees(ground), createRailway(track), train.object);

const drive = createDrive(trackData.startDistance);
const updateCamera = createFollowCamera(track, camera);
const hud = createHud(renderer);
const held = createInput({
  KeyP: hud.toggleStats,
  KeyF: () => {
    if (document.fullscreenElement) document.exitFullscreen();
    else document.documentElement.requestFullscreen().catch(() => {});
  },
});

function resize() {
  renderer.setPixelRatio(Math.min(window.devicePixelRatio, 1.5));
  renderer.setSize(window.innerWidth, window.innerHeight, false);
  camera.aspect = window.innerWidth / window.innerHeight;
  camera.updateProjectionMatrix();
}
window.addEventListener('resize', resize);
resize();

// Keeps the shadow area on the train, moving it in whole shadow pixels so edges don't shimmer.
const lightRotation = new THREE.Quaternion().setFromRotationMatrix(
  new THREE.Matrix4().lookAt(SUN_OFFSET, new THREE.Vector3(), new THREE.Vector3(0, 1, 0)),
);
const lightRotationInverse = lightRotation.clone().invert();
const texel = SHADOW_SIZE / 2048;
function updateSun() {
  const p = sun.target.position.copy(train.vehicles[1].group.position).applyQuaternion(lightRotationInverse);
  p.x = Math.round(p.x / texel) * texel;
  p.y = Math.round(p.y / texel) * texel;
  p.applyQuaternion(lightRotation);
  sun.position.copy(p).add(SUN_OFFSET);
}

let last = performance.now();
renderer.setAnimationLoop((now) => {
  const real = Math.max(0, (now - last) / 1000);
  last = now;
  const dt = Math.min(real, 0.1); // after a pause (hidden tab) carry on gently instead of leaping

  updateDrive(drive, held, dt);
  train.update(drive.distance);
  updateCamera(drive.distance, dt);
  updateSun();
  renderer.render(scene, camera);
  hud.update(drive, real);
});

if (import.meta.env.DEV) window.teaTrain = { drive, track, train, ground, camera, renderer, scene };
