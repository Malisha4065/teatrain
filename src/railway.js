// Ballast, sleepers and rails, all swept along the shared track curve.
import * as THREE from 'three';
import { frameAt, slab, sweep } from './frame.js';

const RAIL_TOP = 0; // the curve itself is the top of the rails
const SLEEPER_SPACING = 1.15;

export function createRailway(track) {
  const group = new THREE.Group();

  const ballast = new THREE.Mesh(
    sweep(track, [[-2.3, -0.75], [-1.6, -0.3], [1.6, -0.3], [2.3, -0.75]], 1.5),
    new THREE.MeshLambertMaterial({ color: '#a89a88', flatShading: true }),
  );
  ballast.receiveShadow = true;
  group.add(ballast);

  const half = track.data.gauge / 2;
  const railMaterial = new THREE.MeshStandardMaterial({ color: '#8d8782', metalness: 0.5, roughness: 0.45, flatShading: true });
  for (const x of [-half, half]) {
    const rail = new THREE.Mesh(sweep(track, slab(x - 0.07, x + 0.07, -0.2, RAIL_TOP), 1), railMaterial);
    rail.castShadow = rail.receiveShadow = true;
    group.add(rail);
  }

  const count = Math.round(track.length / SLEEPER_SPACING);
  const sleepers = new THREE.InstancedMesh(
    new THREE.BoxGeometry(2.5, 0.18, 0.42),
    new THREE.MeshLambertMaterial({ color: '#6b4f3c' }),
    count,
  );
  const matrix = new THREE.Matrix4();
  for (let i = 0; i < count; i++) {
    const { position, side, up, forward } = frameAt(track, (i / count) * track.length);
    matrix.makeBasis(side, up, forward).setPosition(position.addScaledVector(up, -0.27));
    sleepers.setMatrixAt(i, matrix);
  }
  sleepers.receiveShadow = true;
  group.add(sleepers);
  return group;
}
