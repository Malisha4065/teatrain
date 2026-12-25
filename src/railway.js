// Ballast and rails swept along the shared track curve, and the places where sleepers go.
import * as THREE from 'three';
import { frameAt, sweep } from './frame.js';

const SLEEPER_SPACING = 1.15;
const SECTIONS = 16; // the line is built in pieces, so those out of view are not drawn
// Half a rail, from the middle of its foot up to the middle of its head. The curve is the rail top.
const RAIL = [[0.11, -0.2], [0.11, -0.17], [0.03, -0.14], [0.03, -0.06], [0.065, -0.045], [0.065, 0]];

export function createRailway(track, { textures }) {
  const group = new THREE.Group();

  const stones = [textures.ballast_color, textures.ballast_normal].map((source) => {
    const texture = source.clone();
    // 0.5 repeats per unit, rounded so the pattern meets itself after a full loop.
    texture.repeat.set(0.5, Math.round(track.length * 0.5) / track.length);
    return texture;
  });
  const lay = (outline, spacing, material, shadow) => {
    for (let i = 0; i < SECTIONS; i++) {
      const from = (i / SECTIONS) * track.length;
      const piece = new THREE.Mesh(sweep(track, outline, spacing, from, from + track.length / SECTIONS, false), material);
      piece.castShadow = shadow;
      piece.receiveShadow = true;
      group.add(piece);
    }
  };
  lay(
    [[-2.45, -0.8], [-1.6, -0.27], [1.6, -0.27], [2.45, -0.8]], 1.5,
    new THREE.MeshStandardMaterial({ color: '#fff0dc', map: stones[0], normalMap: stones[1], normalScale: new THREE.Vector2(1.3, 1.3), roughness: 0.95 }),
    false,
  );
  const steel = new THREE.MeshStandardMaterial({ color: '#8f857b', metalness: 0.75, roughness: 0.38, flatShading: true });
  for (const x of [-track.data.gauge / 2, track.data.gauge / 2]) {
    lay([...RAIL.map(([s, u]) => [x - s, u]), ...RAIL.map(([s, u]) => [x + s, u]).reverse()], 1.4, steel, true);
  }
  return group;
}

export function sleeperSpots(track) {
  const count = Math.round(track.length / SLEEPER_SPACING);
  return Array.from({ length: count }, (_, i) => {
    const { position, side, up, forward } = frameAt(track, (i / count) * track.length);
    return { matrix: new THREE.Matrix4().makeBasis(side, up, forward).setPosition(position) };
  });
}
