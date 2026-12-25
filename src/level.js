// The rules of a level: where to go next, loading and unloading, and stars. No graphics.

export const LEVEL = {
  carriagesMiddle: 13.25, // how far the middle of the two carriages is behind the front of the train
  window: 6.5, // the carriages may stop this far either side of the platform's middle
  loadTime: 2.6,
  approach: 70, // braking is judged from this far before the platform
  gentle: 2.4, // strongest braking allowed for 3 stars
  firm: 3.2, // strongest braking allowed for 2 stars
};

export const starsFor = (braking) => (braking <= LEVEL.gentle ? 3 : braking <= LEVEL.firm ? 2 : 1);

/**
 * phase: 'pickup' (drive to the cargo), 'loading', 'deliver' (drive to the destination),
 * 'unloading' or 'done'.
 */
export function createLevel(track, deliveries) {
  const stations = new Map(track.data.stations.map((s) => [s.id, s]));
  const level = {
    deliveries,
    stars: [],
    index: 0,
    phase: 'pickup',
    progress: 0, // 0..1 while loading or unloading
    braking: 0, // strongest braking so far on this approach
    offset: 0, // how far past the platform's middle the carriages are; negative means still ahead
    get job() {
      return deliveries[this.index] ?? null;
    },
    get target() {
      if (this.phase === 'done') return null;
      return stations.get(this.phase === 'pickup' || this.phase === 'loading' ? this.job.from : this.job.to);
    },
    get busy() {
      return this.phase === 'loading' || this.phase === 'unloading';
    },
  };
  let wasStopped = true;

  function measure(drive) {
    if (!level.target) return;
    const gap = track.wrap(drive.distance - LEVEL.carriagesMiddle - level.target.distance);
    level.offset = gap > track.length / 2 ? gap - track.length : gap;
  }

  /** Returns the name of what just happened, or null. */
  level.update = (drive, dt) => {
    if (level.phase === 'done') return null;
    measure(drive);

    if (level.busy) {
      level.progress = Math.min(1, level.progress + dt / LEVEL.loadTime);
      if (level.progress < 1) return null;
      level.progress = 0;
      level.braking = 0;
      if (level.phase === 'loading') {
        level.phase = 'deliver';
        measure(drive);
        return 'loaded';
      }
      level.index++;
      level.phase = level.index === deliveries.length ? 'done' : 'pickup';
      measure(drive);
      return level.phase === 'done' ? 'finished' : 'delivered';
    }

    const stopped = drive.speed === 0;
    // Only the stop that ends at the platform counts, so missing it and trying again costs nothing.
    if ((wasStopped && !stopped) || Math.abs(level.offset) > LEVEL.approach) level.braking = 0;
    if (drive.speed > 0) level.braking = Math.max(level.braking, -drive.push);
    wasStopped = stopped;

    if (stopped && drive.stoppedFor > 0.3 && Math.abs(level.offset) <= LEVEL.window) {
      if (level.phase === 'pickup') {
        level.phase = 'loading';
        return 'loading';
      }
      level.phase = 'unloading';
      level.stars.push(starsFor(level.braking));
      return 'unloading';
    }
    return null;
  };

  measure({ distance: track.data.startDistance });
  return level;
}
