// Tea chests and toy passengers: waiting, hopping aboard, and hopping off again.
import * as THREE from 'three';
import { mergeGeometries } from 'three/addons/utils/BufferGeometryUtils.js';

const COUNT = 5;
const WAIT_ROW = 2.7;
const ARRIVE_ROW = 4.1;
const COATS = ['#c4574a', '#4f7f8c', '#d9a441', '#7b8f57', '#9a6a8c'];
const material = new THREE.MeshLambertMaterial({ vertexColors: true });

function painted(geometry, color) {
  const g = geometry.index ? geometry.toNonIndexed() : geometry;
  const c = new THREE.Color(color);
  const colors = new Float32Array(g.attributes.position.count * 3);
  for (let i = 0; i < colors.length; i += 3) c.toArray(colors, i);
  return g.setAttribute('color', new THREE.BufferAttribute(colors, 3));
}

function passenger(i) {
  return mergeGeometries([
    painted(new THREE.CapsuleGeometry(0.36, 0.62, 5, 12).translate(0, 0.67, 0), COATS[i]),
    painted(new THREE.SphereGeometry(0.31, 14, 10).translate(0, 1.55, 0), '#a8734f'),
    painted(new THREE.SphereGeometry(0.32, 12, 6, 0, Math.PI * 2, 0, Math.PI * 0.42).translate(0, 1.6, 0), '#2f2725'),
  ]);
}

function chest() {
  return mergeGeometries([
    painted(new THREE.BoxGeometry(1, 0.85, 1).translate(0, 0.43, 0), '#a9794f'),
    painted(new THREE.BoxGeometry(1.08, 0.12, 1.08).translate(0, 0.9, 0), '#6d4a34'),
    painted(new THREE.BoxGeometry(1.04, 0.3, 0.5).translate(0, 0.45, 0), '#6f9457'),
  ]);
}

export function createCargo(track, stations, train) {
  const object = new THREE.Group();
  const people = COATS.map((_, i) => passenger(i));
  const box = chest();
  // Two sets take turns, so the last delivery can stand about while the next one waits.
  const sets = [0, 1].map(() =>
    Array.from({ length: COUNT }, () => {
      const mesh = new THREE.Mesh(box, material);
      mesh.castShadow = true;
      object.add(mesh);
      return mesh;
    }),
  );
  const stand = new THREE.Vector3();
  const door = new THREE.Vector3();

  /** aboard: 0 = on the platform, 1 = inside the train. */
  function show(set, cargo, stationId, row, aboard, time) {
    const { platform } = stations.byId.get(stationId);
    set.forEach((mesh, i) => {
      mesh.geometry = cargo === 'tea' ? box : people[i];
      platform.localToWorld(stand.set(row + (i % 2) * 0.35, 0, (i - (COUNT - 1) / 2) * 2.1));
      const t = THREE.MathUtils.clamp((aboard - i * 0.11) / 0.55, 0, 1);
      mesh.visible = t < 1;
      if (!mesh.visible) return;
      mesh.position.copy(stand);
      mesh.rotation.y = platform.rotation.y - Math.PI / 2;
      if (t > 0) {
        // z on the platform runs against the train, so the first ones belong to the front carriage.
        train.vehicles[i < 3 ? 1 : 2].group.localToWorld(door.set(-0.9, 1.1, i < 3 ? 1 - i : 3.5 - i));
        mesh.position.lerp(door, t);
        mesh.position.y += Math.sin(t * Math.PI) * 1.3;
      } else if (cargo === 'passengers') {
        mesh.position.y += Math.max(0, Math.sin(time * 2.2 + i * 1.7)) * 0.07;
      }
      mesh.scale.setScalar(1 - 0.75 * THREE.MathUtils.smoothstep(t, 0.7, 1));
    });
  }
  const hide = (set) => set.forEach((mesh) => (mesh.visible = false));

  return {
    object,
    update(level, distance, time) {
      const { index, phase, job, progress } = level;
      const now = sets[index % 2];
      if (phase === 'pickup' || phase === 'loading') show(now, job.cargo, job.from, WAIT_ROW, progress, time);
      else if (phase === 'unloading') show(now, job.cargo, job.to, ARRIVE_ROW, 1 - progress, time);
      else hide(now);

      const before = level.deliveries[index - 1];
      const other = sets[(index + 1) % 2];
      const gone = before && track.wrap(distance - stations.byId.get(before.to).distance);
      if (before && (gone < 110 || gone > track.length - 40)) show(other, before.cargo, before.to, ARRIVE_ROW, 0, time);
      else hide(other);
    },
  };
}
