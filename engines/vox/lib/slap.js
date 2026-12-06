(() => {
  // Hand-crafted tactile motion primitives: 30fps crisp Paper Slap, 12fps Hand Slide & 12fps Paper Tear.
  const {hash, hold12, D12, E, clamp} = VOX;
  const poses = [
    [1, 1.10, 3, 18, 1.2, 0, 0],
    [.35, 1.035, 1, 6, .4, 0, 0],
    [0, .994, 0, 0, 0, 3, 1.5],
    [0, 1, 0, 0, 0, 1.2, .5],
  ];

  // Paper Slap: impact should be F30(cue) - 2 (2 frames = 66ms ahead of speech audio).
  function slap(frame, impact, seed, yellow = false) {
    const k = frame - impact;
    if (k < -2) return null;
    let [height, scale, rotation, distance, blur, shake, neighbor] = poses[k + 2] || poses[3];
    if (k > 1) shake = neighbor = 0;
    if (yellow) {
      if (k === -2) scale = 1.06;
      rotation = distance = 0;
      shake = k === 0 ? 4 : k === 1 ? 1.5 : 0;
    }
    const direction = [-1, 0, 1][Math.floor(hash(seed) * 3)];
    const offset = distance / Math.hypot(direction, 1);
    return {k, height, scale, rotation, blur, shake, neighbor, dx: direction * offset, dy: -offset};
  }

  // Rubber Stamp: 3-frame drop without rotation tilt.
  function rubberStamp(frame, impact) {
    const k = frame - impact;
    if (k < -2) return null;
    const [height, scale, , , blur, shake] = poses[k + 2] || poses[3];
    return {k, height, scale, rotation: 0, blur, shake: k > 1 ? 0 : shake, neighbor: 0, dx: 0, dy: 0};
  }

  // 12fps Hand Slide-In (6-8 drafts, E.out12 sampled on hold12).
  function slide12(time, start, duration = .55, fromX = -220, fromY = 0) {
    if (time < start) return null;
    const p = clamp((hold12(time, start) - start) / duration);
    const k = E.out12(p);
    return {
      k: D12(time - start),
      dx: fromX * (1 - k),
      dy: fromY * (1 - k),
      height: .22 * (1 - k),
      scale: 1 + .02 * (1 - k),
      rotation: 0,
      blur: 0,
      shake: 0,
      neighbor: 0,
    };
  }

  // 12fps Paper Tear (J6: 6 discrete drafts from 2px fiber crack to off-screen split).
  const tearDrafts = [
    [0, 0, 0],
    [14, .4, .12],
    [80, 1.2, .26],
    [300, 2.5, .42],
    [760, 4.0, .55],
    [1200, 5.0, .6],
  ];
  function tear12(time, start) {
    if (time < start) return {active: false, draft: -1, sep: 0, rot: 0, height: 0, done: false};
    const draft = D12(time - start);
    const [sep, rot, height] = tearDrafts[Math.min(draft, tearDrafts.length - 1)];
    return {active: true, draft, sep, rot, height, done: draft >= tearDrafts.length - 1};
  }

  Object.assign(VOX, {slap, rubberStamp, slide12, tear12});
})();
