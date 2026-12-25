// Tea chests and toy passengers: waiting, hopping aboard, and hopping off again.
import * as THREE from 'three';

const COUNT = 5;
const WAIT_ROW = 2.7;
const ARRIVE_ROW = 4.1;
const PEOPLE = ['person_a', 'person_b', 'person_c', 'person_d', 'person_e'];

export function createCargo(track, stations, train, assets) {
  const object = new THREE.Group();
  const people = PEOPLE.map((name) => assets.parts[name][0]);
  const [chest] = assets.parts.chest;
  // Two sets take turns, so the last delivery can stand about while the next one waits.
  const sets = [0, 1].map(() =>
    Array.from({ length: COUNT }, () => {
      const mesh = new THREE.Mesh(chest.geometry, chest.material);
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
      mesh.geometry = cargo === 'tea' ? chest.geometry : people[i].geometry;
      mesh.material = cargo === 'tea' ? chest.material : people[i].material;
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
