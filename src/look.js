// Looking around with the mouse: drag to turn the view, scroll to zoom. Once the train is moving
// and the mouse has been left alone for a moment, the view drifts back behind the train.
// Pure maths, so tests can run it.

export const LOOK = { turn: 0.005, near: 0.4, far: 1.8, wait: 2.5, smooth: 0.09, drift: 1.3 };
const clamp = (v, a, b) => Math.min(b, Math.max(a, v));

export function createLook() {
  const wanted = { yaw: 0, pitch: 0, zoom: 1 };
  const look = {
    yaw: 0,
    pitch: 0,
    zoom: 1,
    held: false,
    /** How far the view has been moved, from 0 (untouched) to 1. */
    get amount() {
      return clamp((Math.abs(look.yaw) + Math.abs(look.pitch) + Math.abs(Math.log(look.zoom))) / 0.3, 0, 1);
    },
  };
  let idle = 0;

  return Object.assign(look, {
    drag(dx, dy) {
      wanted.yaw -= dx * LOOK.turn;
      wanted.pitch = clamp(wanted.pitch + dy * LOOK.turn, -1.2, 1.2);
      idle = 0;
    },
    scroll(delta) {
      wanted.zoom = clamp(wanted.zoom * Math.exp(clamp(delta, -120, 120) * 0.0012), LOOK.near, LOOK.far);
      idle = 0;
    },
    reset() {
      Object.assign(wanted, { yaw: 0, pitch: 0, zoom: 1 });
      Object.assign(look, wanted);
    },
    update(dt, driving) {
      idle = look.held ? 0 : idle + dt;
      if (driving && idle > LOOK.wait) {
        // Go home the short way round, however many turns were made.
        const turns = Math.round(wanted.yaw / (2 * Math.PI)) * 2 * Math.PI;
        wanted.yaw -= turns;
        look.yaw -= turns;
        const back = Math.exp(-dt / LOOK.drift);
        wanted.yaw *= back;
        wanted.pitch *= back;
      }
      const t = 1 - Math.exp(-dt / LOOK.smooth);
      for (const k of ['yaw', 'pitch', 'zoom']) look[k] += (wanted[k] - look[k]) * t;
    },
  });
}

/** Connects the mouse to a look. */
export function listenToMouse(element, look) {
  element.addEventListener('pointerdown', (e) => {
    if (e.button !== 0 && e.button !== 2) return;
    element.setPointerCapture(e.pointerId);
    look.held = true;
  });
  element.addEventListener('pointermove', (e) => {
    if (look.held) look.drag(e.movementX, e.movementY);
  });
  for (const end of ['pointerup', 'pointercancel', 'lostpointercapture']) element.addEventListener(end, () => (look.held = false));
  element.addEventListener('contextmenu', (e) => e.preventDefault());
  element.addEventListener(
    'wheel',
    (e) => {
      e.preventDefault();
      if (!e.ctrlKey) look.scroll(e.deltaMode === 1 ? e.deltaY * 33 : e.deltaY);
    },
    { passive: false },
  );
}
