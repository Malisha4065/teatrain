// The bridge, tunnel, waterfall and stream. Blender builds them in place along the shared track.
import * as THREE from 'three';
import { copyPart } from './assets.js';

export function createLandmarks(assets) {
  const object = new THREE.Group();
  object.add(copyPart(assets, 'bridge'), copyPart(assets, 'tunnel'), copyPart(assets, 'cliff'));
  for (const name of ['stream', 'fall', 'spray', 'foam']) {
    const water = copyPart(assets, name);
    for (const mesh of water.children) {
      mesh.castShadow = false;
      if (name === 'spray') mesh.renderOrder = 3; // see-through layers go over the finished ground
      if (name === 'foam') mesh.renderOrder = 4;
    }
    object.add(water);
  }
  return object;
}
