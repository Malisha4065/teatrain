// Loads the Blender models and textures, and prepares their materials for the game.
import * as THREE from 'three';
import { GLTFLoader } from 'three/addons/loaders/GLTFLoader.js';

const MODELS = ['train', 'estate', 'town', 'halts', 'houses', 'landmarks', 'falls', 'people', 'plants', 'sleeper', 'ground', 'far'];
const FAR = 62; // from here on, buildings and landmarks use their simple shapes
const TEXTURES = ['ballast_color', 'ballast_normal', 'grass_detail', 'grass_normal'];

// Leaf sprays carry soft outward normals, so both sides must be lit the same way.
const oneSidedLight = (shader) => {
  shader.fragmentShader = shader.fragmentShader.replace(
    '#include <normal_fragment_begin>',
    THREE.ShaderChunk.normal_fragment_begin.replace('gl_FrontFacing ? 1.0 : - 1.0', '1.0'),
  );
};

function prepare(material) {
  if (material.userData.ready) return;
  material.userData.ready = true;
  if (material.name.startsWith('spray')) {
    material.transparent = false;
    material.alphaTest = 0.45;
    material.alphaToCoverage = true; // smooth leaf edges
    // Leave the canvas's own transparency alone, or the page shows through as white specks.
    material.blending = THREE.CustomBlending;
    material.blendSrc = THREE.OneFactor;
    material.blendDst = THREE.ZeroFactor;
    material.blendSrcAlpha = THREE.ZeroFactor;
    material.blendDstAlpha = THREE.OneFactor;
    material.side = THREE.DoubleSide;
    material.onBeforeCompile = oneSidedLight;
  } else if (material.transparent) {
    material.depthWrite = false;
  } else {
    material.side = THREE.FrontSide;
    // The packed texture keeps contact shading in its red channel.
    if (material.roughnessMap) material.aoMap = material.roughnessMap;
  }
  for (const map of [material.map, material.normalMap, material.roughnessMap]) if (map) map.anisotropy = 8;
}

/** Returns { parts: { name: [mesh, ...] }, textures }. A part may have a second, see-through mesh. */
export async function loadAssets() {
  const base = import.meta.env.BASE_URL;
  const loader = new GLTFLoader();
  const parts = {};
  const textures = {};
  await Promise.all([
    ...MODELS.map(async (name) => {
      const { scene } = await loader.loadAsync(`${base}models/${name}.glb`);
      scene.updateMatrixWorld(true);
      scene.traverse((o) => {
        if (!o.isMesh) return;
        if (name !== 'far') prepare(o.material);
        const part = (o.parent !== scene && !o.parent.isMesh ? o.parent.name : o.name).replace(/_glass(_\d+)?$/, '').replace(/_\d+$/, '');
        (parts[part] ??= []).push(o);
      });
    }),
    ...TEXTURES.map(async (name) => {
      const texture = await new THREE.TextureLoader().loadAsync(`${base}textures/${name}.webp`);
      texture.wrapS = texture.wrapT = THREE.RepeatWrapping;
      texture.anisotropy = 8;
      if (name.endsWith('_color')) texture.colorSpace = THREE.SRGBColorSpace;
      textures[name] = texture;
    }),
  ]);
  return { parts, textures };
}

/**
 * A fresh copy of a part, sharing its geometry and materials. Parts with a simple version switch
 * to it by themselves when the camera is far away.
 */
export function copyPart(assets, name) {
  const group = new THREE.Group();
  for (const source of assets.parts[name]) {
    const mesh = new THREE.Mesh(source.geometry, source.material);
    mesh.castShadow = !source.material.transparent;
    mesh.receiveShadow = true;
    group.add(mesh);
  }
  const simple = assets.parts[`${name}_far`]?.[0];
  if (!simple || group.children.length > 1) return group;
  const [near] = group.children;
  const far = new THREE.Mesh(simple.geometry, near.material);
  far.castShadow = far.receiveShadow = true;
  // Distance is measured from the middle of the model, wherever its own origin is.
  near.geometry.computeBoundingSphere();
  const { center, radius } = near.geometry.boundingSphere;
  const lod = new THREE.LOD();
  lod.position.copy(center);
  near.position.copy(center).negate();
  far.position.copy(near.position);
  lod.addLevel(near, 0);
  lod.addLevel(far, FAR + radius * 0.5);
  group.add(lod);
  group.near = near;
  return group;
}

/**
 * Adds fine grass fibers to a ground material, tiled over the world and fading with distance.
 */
export function addGrassDetail(material, textures) {
  material.onBeforeCompile = (shader) => {
    shader.uniforms.detailMap = { value: textures.grass_detail };
    shader.uniforms.detailNormal = { value: textures.grass_normal };
    shader.vertexShader = shader.vertexShader
      .replace('#include <common>', '#include <common>\nvarying vec3 vGround;')
      .replace('#include <project_vertex>', '#include <project_vertex>\nvGround = (modelMatrix * vec4(transformed, 1.0)).xyz;');
    shader.fragmentShader = shader.fragmentShader
      .replace('#include <common>', '#include <common>\nvarying vec3 vGround;\nuniform sampler2D detailMap;\nuniform sampler2D detailNormal;')
      .replace(
        '#include <color_fragment>',
        `#include <color_fragment>
        float detailFade = smoothstep(110.0, 20.0, length(vViewPosition));
        float fibers = texture2D(detailMap, vGround.xz * 0.31).r * 0.65 + texture2D(detailMap, vGround.zx * 0.083).r * 0.35;
        diffuseColor.rgb *= mix(1.0, fibers * 2.0, 0.8 * detailFade);`,
      )
      .replace(
        '#include <normal_fragment_maps>',
        `#include <normal_fragment_maps>
        vec2 fiberTilt = texture2D(detailNormal, vGround.xz * 0.31).xy * 2.0 - 1.0;
        normal = normalize(normal + (viewMatrix * vec4(fiberTilt.x, 0.0, -fiberTilt.y, 0.0)).xyz * 0.5 * detailFade);`,
      );
  };
  return material;
}
