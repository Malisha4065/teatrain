// Keeps the game smooth on slower computers by drawing at a slightly lower resolution when frames
// run late, and sharpening up again when there is time to spare.

const STEPS = [1, 0.9, 0.8, 0.7];
const CHECK = 2; // seconds between decisions

export function createSharpness(onChange) {
  let step = 0;
  let frames = 0;
  let elapsed = 0;
  let calm = 0; // seconds of smooth running at this step
  let patience = 8; // calm needed before trying a sharper picture
  let trying = false; // just went sharper, not yet proven
  let before = 0; // fps at full sharpness, before lowering anything
  let settled = false; // lowering doesn't help here, for example on a 50 Hz screen

  const change = (to) => {
    step = to;
    calm = 0;
    onChange();
  };

  return {
    get scale() {
      return STEPS[step];
    },
    update(dt) {
      if (settled || dt > 0.25) return; // long gaps mean a hidden tab, not a slow computer
      frames++;
      elapsed += dt;
      if (elapsed < CHECK) return;
      const fps = frames / elapsed;
      frames = elapsed = 0;

      if (fps < 54) {
        if (trying) patience *= 2;
        trying = false;
        if (step === 0) before = fps;
        if (step < STEPS.length - 1) change(step + 1);
        else if (fps < before * 1.1) {
          settled = true;
          change(0);
        }
        return;
      }
      calm += CHECK;
      if (calm >= 6) trying = false;
      if (step > 0 && fps > 58 && calm >= patience) {
        change(step - 1);
        trying = true;
      }
    },
  };
}
