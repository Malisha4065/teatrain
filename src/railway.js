// Ballast, sleepers and rails, all swept along the shared track curve.
import * as THREE from 'three';

const RAIL_TOP = 0; // the curve itself is the top of the rails
const SLEEPER_SPACING = 1.15;

const UP = new THREE.Vector3(0, 1, 0);

/** Position plus sideways and upward directions at a distance along the line. */
function frameAt(track, distance) {
  const position = new THREE.Vector3(...track.pointAt(distance));
  const forward = new THREE.Vector3(...track.tangentAt(distance));
  const side = new THREE.Vector3().crossVectors(UP, forward).normalize();
  const up = new THREE.Vector3().crossVectors(forward, side);
  return { position, forward, side, up };
}

/** Pulls a closed outline of [sideways, up] points along the whole loop. */
function sweep(track, outline, spacing) {
  const rings = Math.round(track.length / spacing);
  const n = outline.length;
  const vertices = [];
  const indices = [];
  for (let r = 0; r < rings; r++) {
    const { position, side, up } = frameAt(track, (r / rings) * track.length);
    for (const [s, u] of outline) {
      vertices.push(
        position.x + side.x * s + up.x * u,
        position.y + side.y * s + up.y * u,
        position.z + side.z * s + up.z * u,
      );
    }
    const next = ((r + 1) % rings) * n;
    for (let k = 0; k < n; k++) {
      const a = r * n + k;
      const b = r * n + ((k + 1) % n);
      const c = next + k;
      const d = next + ((k + 1) % n);
      indices.push(a, c, b, b, c, d);
    }
  }
  const geometry = new THREE.BufferGeometry();
  geometry.setAttribute('position', new THREE.Float32BufferAttribute(vertices, 3));
  geometry.setIndex(indices);
  geometry.computeVertexNormals();
  return geometry;
}

export function createRailway(track) {
  const group = new THREE.Group();

  // Outlines go bottom, top, top, bottom from -side to +side; sweep() faces them outwards.
  const ballast = new THREE.Mesh(
    sweep(track, [[-2.3, -0.75], [-1.6, -0.3], [1.6, -0.3], [2.3, -0.75]], 1.5),
    new THREE.MeshLambertMaterial({ color: '#a89a88', flatShading: true }),
  );
  ballast.receiveShadow = true;
  group.add(ballast);

  const half = track.data.gauge / 2;
  const railMaterial = new THREE.MeshStandardMaterial({ color: '#8d8782', metalness: 0.5, roughness: 0.45, flatShading: true });
  for (const x of [-half, half]) {
    const outline = [[x - 0.07, -0.2], [x - 0.07, RAIL_TOP], [x + 0.07, RAIL_TOP], [x + 0.07, -0.2]];
    const rail = new THREE.Mesh(sweep(track, outline, 1), railMaterial);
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
