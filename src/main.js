import * as THREE from 'three';
import trackData from '../shared/track.json';
import { createTrack } from './track.js';
import { createDrive, updateDrive } from './drive.js';
import { createLevel } from './level.js';
import { LEVEL_1 } from './deliveries.js';
import { createInput } from './input.js';
import { createGround, createTerrain } from './terrain.js';
import { createTea, createTrees } from './plants.js';
import { createRailway } from './railway.js';
import { createBridge, createTunnel, createWater } from './landmarks.js';
import { createStations } from './stations.js';
import { createTrain } from './train.js';
import { createCargo } from './cargo.js';
import { createCameras } from './cameras.js';
import { createHud } from './hud.js';

const canvas = document.getElementById('game');
const renderer = new THREE.WebGLRenderer({ canvas, antialias: true, powerPreference: 'high-performance' });
renderer.toneMapping = THREE.ACESFilmicToneMapping;
renderer.shadowMap.enabled = true;

const scene = new THREE.Scene();
const MIST = '#cfdbe0';
scene.background = new THREE.Color(MIST);
scene.fog = new THREE.Fog(MIST, 80, 330);
const camera = new THREE.PerspectiveCamera(48, 1, 1, 1000);

// Early morning: warm low sun, cool blue fill.
scene.add(new THREE.HemisphereLight('#c3d8ec', '#6f7a58', 1.7));
const sun = new THREE.DirectionalLight('#ffd9a3', 3);
const SUN_DIRECTION = new THREE.Vector3(-55, 48, 30).normalize();
const SHADOW_PIXELS = 2048;
sun.castShadow = true;
sun.shadow.mapSize.set(SHADOW_PIXELS, SHADOW_PIXELS);
scene.add(sun, sun.target);

const track = createTrack(trackData);
const ground = createGround(track);
const train = createTrain(track);
const stations = createStations(track);
const cargo = createCargo(track, stations, train);
scene.add(
  createTerrain(track, ground),
  createTrees(track, ground),
  createTea(track, ground),
  createRailway(track),
  createBridge(track),
  createTunnel(track),
  createWater(track, ground),
  stations.object,
  train.object,
  cargo.object,
);

let drive;
let level;
const cameras = createCameras(track, ground, camera, scene.fog);
function restart() {
  drive = createDrive(trackData.startDistance);
  level = createLevel(track, LEVEL_1);
  cameras.reset();
}
restart();

const hud = createHud(renderer, track, { onAgain: restart, onKeepDriving() {} });
const held = createInput({
  KeyC: () => hud.toast(cameras.next().name, 1500),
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

// The shadow area sits on the train, or on the whole table for the wide camera. It moves in
// whole shadow pixels so edges don't shimmer.
const lightRotation = new THREE.Quaternion().setFromRotationMatrix(
  new THREE.Matrix4().lookAt(SUN_DIRECTION, new THREE.Vector3(), new THREE.Vector3(0, 1, 0)),
);
const lightRotationInverse = lightRotation.clone().invert();
let shadowSize = 0;
function updateSun() {
  const { id, shadow: size } = cameras.current;
  if (size !== shadowSize) {
    shadowSize = size;
    const half = size / 2;
    Object.assign(sun.shadow.camera, { left: -half, right: half, top: half, bottom: -half, near: 1, far: size * 2 });
    sun.shadow.camera.updateProjectionMatrix();
    sun.shadow.normalBias = size / 1500;
  }
  const p = sun.target.position;
  if (id === 'wide') p.set(-10, 5, -10);
  else p.copy(train.vehicles[1].group.position);
  const texel = size / SHADOW_PIXELS;
  p.applyQuaternion(lightRotationInverse);
  p.x = Math.round(p.x / texel) * texel;
  p.y = Math.round(p.y / texel) * texel;
  p.applyQuaternion(lightRotation);
  sun.position.copy(p).addScaledVector(SUN_DIRECTION, size);
}

const STILL = { up: false, down: false };
let time = 0;
function tick(dt, keys) {
  time += dt;
  updateDrive(drive, level.busy ? STILL : keys, dt);
  const event = level.update(drive, dt);
  if (event === 'unloading') hud.showStop(level.stars.at(-1));
  if (event === 'finished') hud.showEnding(level);
  train.update(drive.distance);
  stations.update(level.target?.id, time);
  cargo.update(level, drive.distance, time);
  cameras.update(drive.distance, dt);
}

let last = performance.now();
renderer.setAnimationLoop((now) => {
  const real = Math.max(0, (now - last) / 1000);
  last = now;
  tick(Math.min(real, 0.1), held); // after a pause (hidden tab) carry on gently instead of leaping
  updateSun();
  renderer.render(scene, camera);
  hud.update(level, drive, real);
});

if (import.meta.env.DEV) {
  window.teaTrain = {
    track, train, ground, stations, cameras, camera, renderer, scene, tick,
    get drive() { return drive; },
    get level() { return level; },
  };
}
