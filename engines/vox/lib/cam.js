(() => {
  // Rostrum 30fps coplanar camera with hard zero-black-border assertion & directional whip blur.
  const {E, fmt, clamp} = VOX;
  const HOME = {cx: 960, cy: 540, s: 1};
  const PAPER = {left: -160, top: -90, right: 2080, bottom: 1170};

  function dolly(from, to, progress, easing = E.push) {
    const amount = easing(clamp(progress));
    return {
      cx: from.cx + (to.cx - from.cx) * amount,
      cy: from.cy + (to.cy - from.cy) * amount,
      s: from.s + (to.s - from.s) * amount,
    };
  }

  function assertInPaper(position, shake = 0, blur = 0, time = 0) {
    const {cx, cy, s} = position;
    const effectiveY = cy - shake / s;
    const view = {left: cx - 960 / s, top: effectiveY - 540 / s, right: cx + 960 / s, bottom: effectiveY + 540 / s};
    if (![cx, cy, s, shake, blur].every(Number.isFinite) || s < 1 ||
        view.left < PAPER.left || view.top < PAPER.top || view.right > PAPER.right || view.bottom > PAPER.bottom) {
      throw Error(`Camera outside paper at ${time}: ${JSON.stringify(view)}`);
    }
    return {cx, cy, s, blur, shake, view};
  }

  // Generic keyframe rostrum camera:
  // keyframes = [{at, cx, cy, s, dur=0.75, ease='push', whip=false}, ...]
  function camKeys(time, keyframes = [], shake = 0, debugHome = false) {
    if (debugHome || !keyframes.length) return assertInPaper(HOME, shake, 0, time);
    let current = {...HOME};
    let blur = 0;
    for (const kf of keyframes) {
      const target = {cx: kf.cx ?? current.cx, cy: kf.cy ?? current.cy, s: kf.s ?? current.s};
      const dur = kf.dur ?? .75;
      if (time < kf.at) break;
      const ease = typeof kf.ease === 'function' ? kf.ease : (E[kf.ease] ?? E.push);
      if (dur <= 0 || time >= kf.at + dur) {
        current = target;
        blur = 0;
      } else {
        const progress = (time - kf.at) / dur;
        const next = dolly(current, target, progress, ease);
        if (kf.whip || kf.ease === 'pan') {
          const slope = ease.slope ? ease.slope(progress) : 1;
          blur = Math.min(6, Math.abs((target.cx - current.cx) * next.s * slope / dur) / 400);
        } else {
          blur = 0;
        }
        current = next;
        break;
      }
    }
    return assertInPaper(current, shake, blur, time);
  }

  const project = (cam, xx, yy) => [(xx - cam.cx) * cam.s + 960, (yy - cam.cy) * cam.s + 540 + cam.shake];
  const whipDefs = blur => `<svg class="svg-defs" aria-hidden="true"><defs><filter id="whip" x="-10%" y="-10%" width="120%" height="120%"><feGaussianBlur stdDeviation="${fmt(blur)} 0"/></filter></defs></svg>`;
  const cameraMarkup = (cam, contents) => `${cam.blur > 0 ? whipDefs(cam.blur) : ''}<div class="camera"${cam.blur > 0 ? ' style="filter:url(#whip)"' : ''}>` +
    `<div class="world" style="transform:translate(${fmt(960 - cam.cx * cam.s)}px,${fmt(540 - cam.cy * cam.s + cam.shake)}px) scale(${fmt(cam.s)})">${contents}</div></div>`;

  Object.assign(VOX, {PAPER, HOME, dolly, assertInPaper, camKeys, project, cameraMarkup});
})();
