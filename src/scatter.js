// Many copies of small things (trees, tea, sleepers, grass), drawn with instancing.
// Copies near the camera use the detailed model, distant ones a simple model, and copies that
// are out of sight are left out.
import * as THREE from 'three';

const EVERY = 6; // frames between updates; the margin below hides the wait
const MARGIN = 7;
const SHADOW_REACH = 50; // keep copies near the train even when out of sight, for their shadows

const up = new THREE.Vector3(0, 1, 0);

/**
 * kinds: [{ near: [mesh...], far: [mesh...] | null, limit, reach, spots, shadows }]
 * spots: [{ x, y, z, size, turn, tint }]. `limit` is where near becomes far; past `reach` nothing is drawn.
 */
export function createScatter(kinds) {
  const object = new THREE.Group();
  const frustum = new THREE.Frustum();
  const view = new THREE.Matrix4();
  const sphere = new THREE.Sphere();
  const white = new THREE.Color(1, 1, 1);
  let frame = 0;

  const groups = kinds.map(({ near, far, limit, reach = Infinity, spots, shadows = true, radius = 1 }) => {
    const matrices = spots.map(({ x, y, z, size = 1, turn = 0, matrix }) =>
      matrix ?? new THREE.Matrix4().compose(new THREE.Vector3(x, y, z), new THREE.Quaternion().setFromAxisAngle(up, turn), new THREE.Vector3(size, size, size)),
    );
    const at = matrices.map((m) => new THREE.Vector3().setFromMatrixPosition(m));
    const make = (sources) =>
      (sources ?? []).map((source) => {
        const mesh = new THREE.InstancedMesh(source.geometry, source.material, spots.length);
        const leaves = source.material.alphaTest > 0;
        mesh.castShadow = shadows && !leaves;
        mesh.receiveShadow = true;
        mesh.frustumCulled = false;
        mesh.setColorAt(0, white);
        mesh.count = 0;
        object.add(mesh);
        return mesh;
      });
    return { near: make(near), far: make(far), limit, reach, spots, matrices, at, radius };
  });

  return {
    object,
    update(camera, trainPosition, force = false) {
      if (!force && frame++ % EVERY) return;
      camera.updateMatrixWorld();
      frustum.setFromProjectionMatrix(view.multiplyMatrices(camera.projectionMatrix, camera.matrixWorldInverse));
      for (const g of groups) {
        let n = 0;
        let f = 0;
        g.at.forEach((p, i) => {
          const distance = p.distanceTo(camera.position);
          if (distance > g.reach) return;
          sphere.center.copy(p).y += g.radius;
          sphere.radius = g.radius + MARGIN;
          if (!frustum.intersectsSphere(sphere) && p.distanceTo(trainPosition) > SHADOW_REACH) return;
          const close = distance < g.limit || g.far.length === 0;
          const slot = close ? n++ : f++;
          for (const mesh of close ? g.near : g.far) {
            mesh.setMatrixAt(slot, g.matrices[i]);
            mesh.setColorAt(slot, g.spots[i].tint ?? white);
          }
        });
        for (const [list, count] of [[g.near, n], [g.far, f]]) {
          for (const mesh of list) {
            mesh.count = count;
            mesh.visible = count > 0;
            mesh.instanceMatrix.needsUpdate = true;
            mesh.instanceColor.needsUpdate = true;
          }
        }
      }
    },
  };
}
