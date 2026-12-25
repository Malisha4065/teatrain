import { DRIVE } from './drive.js';
import { LEVEL } from './level.js';

const $ = (id) => document.getElementById(id);
const PRAISE = { 3: 'Lovely smooth stop', 2: 'Good stop', 1: 'Delivered' };
const TIP = 'Brake earlier, in short presses, for a smoother stop';

const starsHtml = (n) => `<span class="stars" aria-label="${n} of 3 stars">${'★'.repeat(n)}<i>${'★'.repeat(3 - n)}</i></span>`;

function set(element, text) {
  if (element.textContent !== text) element.textContent = text;
}

export function createHud(renderer, track, { onAgain, onKeepDriving }) {
  const names = new Map(track.data.stations.map((s) => [s.id, s.name]));
  let frames = 0;
  let elapsed = 0;
  let toastTimer = 0;

  $('again').addEventListener('click', () => {
    $('ending').hidden = true;
    onAgain();
  });
  $('keep').addEventListener('click', () => {
    $('ending').hidden = true;
    onKeepDriving();
  });

  function toast(html, ms = 4500) {
    $('toast').innerHTML = html;
    $('toast').classList.add('on');
    clearTimeout(toastTimer);
    toastTimer = setTimeout(() => $('toast').classList.remove('on'), ms);
  }

  function hintFor(level, drive) {
    const { offset } = level;
    const { speed } = drive;
    if (level.phase === 'loading') return [level.job.cargo === 'tea' ? 'Loading tea' : 'Passengers boarding'];
    if (level.phase === 'unloading') return [level.job.cargo === 'tea' ? 'Unloading tea' : 'Passengers getting off'];
    if (Math.abs(offset) <= LEVEL.window) return [speed === 0 ? '' : 'Stop here', true];
    if (offset > 0 && offset < 60) return ['Just past it. Hold ↓ to go back, or go round'];
    const ahead = offset > 0 ? track.length - offset : -offset;
    if (speed > 1.5 && ahead < (speed * speed) / 2.1 + speed * 0.6) return ['Brake gently now', true];
    return [`${Math.round(ahead / 5) * 5} m ahead`];
  }

  return {
    toast,
    toggleStats() {
      $('stats').hidden = !$('stats').hidden;
    },
    showStop(stars) {
      toast(`${starsHtml(stars)}<br>${PRAISE[stars]}${stars < 3 ? `<br>${TIP}` : ''}`);
    },
    showEnding(level) {
      const total = level.stars.reduce((a, b) => a + b, 0);
      $('ending-total').textContent = `You earned ${total} of ${level.stars.length * 3} stars for smooth stops.`;
      $('ending-list').innerHTML = level.deliveries
        .map(({ cargo, to }, i) => `<li><span>${cargo === 'tea' ? 'Tea' : 'Passengers'} to ${names.get(to)}</span>${starsHtml(level.stars[i])}</li>`)
        .join('');
      $('ending').hidden = false;
      $('again').focus();
    },
    update(level, drive, dt) {
      const { speed } = drive;
      const braking = speed > 0 ? -drive.push : 0;
      const force = braking < 0.3 ? '' : braking <= LEVEL.gentle ? 'gentle' : braking <= LEVEL.firm ? 'firm' : 'hard';
      const word = { gentle: 'Braking gently', firm: 'Braking firmly', hard: 'Braking hard' }[force];
      set($('speed-state'), word ?? (speed === 0 ? 'Stopped' : speed < 0 ? 'Reversing' : 'Rolling'));
      $('speed-state').className = force;
      $('speed-fill').style.transform = `scaleX(${(Math.abs(speed) / DRIVE.maxSpeed).toFixed(3)})`;
      $('speed-fill').classList.toggle('reverse', speed < 0);

      $('job').hidden = level.phase === 'done';
      if (level.phase !== 'done') {
        const { job, index, deliveries } = level;
        const fetching = level.phase === 'pickup' || level.phase === 'loading';
        const [hint, urgent = false] = hintFor(level, drive);
        set($('job-count'), `Delivery ${index + 1} of ${deliveries.length}`);
        set($('job-goal'), fetching ? `Collect ${job.cargo} at ${names.get(job.from)}` : `Take ${job.cargo} to ${names.get(job.to)}`);
        set($('job-hint'), hint);
        $('job-hint').classList.toggle('brake', urgent);
        $('job-load').classList.toggle('on', level.busy);
        $('job-load-fill').style.transform = `scaleX(${level.progress.toFixed(3)})`;
      }

      frames++;
      elapsed += dt;
      if (elapsed >= 0.5) {
        const { triangles, calls } = renderer.info.render;
        $('stats').textContent =
          `${Math.round(frames / elapsed)} fps\n` +
          `${triangles.toLocaleString('en')} triangles, shadows included\n` +
          `${calls} draw calls`;
        frames = elapsed = 0;
      }
    },
  };
}
