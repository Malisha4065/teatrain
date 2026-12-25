import { DRIVE } from './drive.js';

export function createHud(renderer) {
  const state = document.getElementById('speed-state');
  const fill = document.getElementById('speed-fill');
  const stats = document.getElementById('stats');
  let frames = 0;
  let elapsed = 0;

  return {
    toggleStats() {
      stats.hidden = !stats.hidden;
    },
    update(drive, dt) {
      const { speed } = drive;
      const text = speed === 0 ? 'Stopped' : speed < 0 ? 'Reversing' : 'Rolling';
      if (state.textContent !== text) state.textContent = text;
      fill.style.transform = `scaleX(${(Math.abs(speed) / DRIVE.maxSpeed).toFixed(3)})`;
      fill.classList.toggle('reverse', speed < 0);

      frames++;
      elapsed += dt;
      if (elapsed >= 0.5) {
        const { triangles, calls } = renderer.info.render;
        stats.textContent =
          `${Math.round(frames / elapsed)} fps\n` +
          `${triangles.toLocaleString('en')} triangles, shadows included\n` +
          `${calls} draw calls`;
        frames = elapsed = 0;
      }
    },
  };
}
