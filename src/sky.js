// Early morning light: a warm low sun, cool blue shade, and a soft sky for reflections.
import * as THREE from 'three';

export const MIST = '#d3dcdc';
export const SUN_DIRECTION = new THREE.Vector3(-55, 44, 34).normalize();

/** A small painted sky dome, blurred into light that reaches every surface. */
export function createSkyLight(renderer) {
  const dome = new THREE.Mesh(
    new THREE.SphereGeometry(10, 32, 16),
    new THREE.ShaderMaterial({
      side: THREE.BackSide,
      uniforms: { sun: { value: SUN_DIRECTION } },
      vertexShader: 'varying vec3 d; void main() { d = position; gl_Position = projectionMatrix * modelViewMatrix * vec4(position, 1.0); }',
      fragmentShader: `varying vec3 d; uniform vec3 sun;
        void main() {
          vec3 n = normalize(d);
          vec3 sky = mix(vec3(0.95, 0.80, 0.64), vec3(0.36, 0.55, 0.82), smoothstep(-0.05, 0.55, n.y));
          vec3 ground = vec3(0.24, 0.23, 0.15);
          vec3 c = mix(ground, sky, smoothstep(-0.12, 0.04, n.y));
          c += vec3(1.0, 0.62, 0.3) * 1.6 * pow(max(dot(n, sun), 0.0), 12.0);
          gl_FragColor = vec4(c, 1.0);
        }`,
    }),
  );
  const scene = new THREE.Scene();
  scene.add(dome);
  const generator = new THREE.PMREMGenerator(renderer);
  const { texture } = generator.fromScene(scene, 0.02);
  generator.dispose();
  dome.geometry.dispose();
  dome.material.dispose();
  return texture;
}
