// Keyboard state. Keys that are held go in `held`; single presses call a handler once.

const HELD = { ArrowUp: 'up', ArrowDown: 'down' };

export function createInput(onPress) {
  const held = { up: false, down: false };

  window.addEventListener('keydown', (e) => {
    if (e.ctrlKey || e.altKey || e.metaKey) return;
    if (HELD[e.code]) {
      held[HELD[e.code]] = true;
      e.preventDefault();
    } else if (onPress[e.code]) {
      e.preventDefault();
      if (!e.repeat) onPress[e.code]();
    }
  });
  window.addEventListener('keyup', (e) => {
    if (HELD[e.code]) held[HELD[e.code]] = false;
  });
  // A key released while another window is in front never sends keyup, so let go of everything.
  window.addEventListener('blur', () => {
    held.up = held.down = false;
  });

  return held;
}
