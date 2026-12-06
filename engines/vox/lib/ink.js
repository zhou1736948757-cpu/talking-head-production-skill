(() => {
  // Ink rendering: 12fps Boiling Line, pen replay, 2-frame Ink Stamp, and 30fps multiply highlighter.
  const {D12, hold12, sgn, fmt, clamp, E} = VOX;
  const mix = (first, second, frac) => first.map((value, index) => value + (second[index] - value) * frac);
  const distance = (first, second) => Math.hypot(first[0] - second[0], first[1] - second[1]);

  function resample(points) {
    const sampled = [points[0]];
    let offset = 0;
    for (let index = 1; index < points.length; index++) {
      const before = points[index - 1], after = points[index], length = distance(before, after);
      if (!length) continue;
      for (let at = 12 - offset; at <= length; at += 12) sampled.push(mix(before, after, at / length));
      offset = (offset + length) % 12;
    }
    if (sampled.at(-1)[2] < points.at(-1)[2]) sampled.push(points.at(-1));
    return sampled;
  }

  const prepare = strokes => strokes.map(resample);

  function replay(time, start, duration, strokes, seed, amplitude, width) {
    if (time < start) return {draft: null, path: ''};
    const draft = D12(time) % 3;
    const end = Math.max(...strokes.map(stroke => stroke.at(-1)[2]));
    const elapsed = clamp((hold12(time, start) - start) / duration);
    const stableWidth = width * (1 + .06 * sgn(seed, 999, draft));
    const path = strokes.map((stroke, strokeIndex) => {
      const until = end * elapsed;
      if (until <= stroke[0][2]) return '';
      const positions = stroke.map(([xx, yy, tick, pressure], index) => [
        xx + amplitude * sgn(seed + strokeIndex, index, 2 * draft),
        yy + amplitude * sgn(seed + strokeIndex, index, 2 * draft + 1), tick, pressure,
      ]);
      const smooth = [];
      for (let index = 0; index < positions.length - 1; index++) {
        const before = positions[Math.max(0, index - 1)], first = positions[index];
        const second = positions[index + 1], after = positions[Math.min(positions.length - 1, index + 2)];
        const count = Math.max(2, Math.ceil(distance(first, second) / 2.35));
        for (let step = 0; step < count + (index === positions.length - 2); step++) {
          const frac = step / count;
          const pt = mix(first, second, frac);
          for (let axis = 0; axis < 2; axis++) {
            const aa = before[axis], bb = first[axis], cc = second[axis], dd = after[axis];
            pt[axis] = bb + .5 * ((cc - aa) * frac + (2 * aa - 5 * bb + 4 * cc - dd) * frac ** 2 + (3 * bb - aa - 3 * cc + dd) * frac ** 3);
          }
          smooth.push(pt);
        }
      }
      const visible = smooth.filter(point => point[2] <= until);
      const following = smooth[visible.length];
      if (visible.length && following) {
        const last = visible.at(-1);
        if (until > last[2]) visible.push(mix(last, following, (until - last[2]) / (following[2] - last[2])));
      }
      if (visible.length < 2) return '';
      const near = [], far = [];
      for (let index = 0; index < visible.length; index++) {
        const [xx, yy, , pressure] = visible[index];
        const prev = visible[Math.max(0, index - 1)], next = visible[Math.min(visible.length - 1, index + 1)];
        const dx = next[0] - prev[0], dy = next[1] - prev[1], length = Math.hypot(dx, dy) || 1;
        const tip = .24 + .76 * Math.min(1, index / 6, (visible.length - 1 - index) / 6);
        const half = .5 * stableWidth * (.55 + .6 * pressure) * tip;
        near.push(`${fmt(xx - dy / length * half)},${fmt(yy + dx / length * half)}`);
        far.push(`${fmt(xx + dy / length * half)},${fmt(yy - dx / length * half)}`);
      }
      return `M${near.concat(far.reverse()).join('L')}Z`;
    }).join('');
    return {draft, path};
  }

  // Standalone 12fps boiling SVG polyline/curve (for hand-drawn circles, arrows, underlines).
  function boilPath(pts, seed, time, amp = 1.2) {
    const draft = D12(time) % 3;
    const boiled = pts.map(([x, y], i) => [
      x + amp * sgn(seed, i, 2 * draft),
      y + amp * sgn(seed, i, 2 * draft + 1),
    ]);
    return {
      draft,
      d: boiled.map(([x, y], i) => `${i ? 'L' : 'M'}${fmt(x)},${fmt(y)}`).join(''),
    };
  }

  // 2-frame Ink Stamp (printed type appearing on paper; never fades slowly).
  function stamp(frame, start, xx, yy, contents, reversed = false) {
    if (frame < start) return '';
    if (frame !== start) return contents;
    return `<g class="printed" opacity=".6" style="filter:blur(.6px)" transform="translate(${xx} ${yy}) scale(${reversed ? .97 : 1.03}) translate(${-xx} ${-yy})">${contents}</g>`;
  }

  // 30fps multiply highlighter sweep (start = speech cue - 1/30).
  function highlight(time, start, rect, opts = {}) {
    if (time < start) return '';
    const dur = opts.dur ?? Math.max(.25, Math.min(.6, rect.w / 1500));
    const k = E.hl(clamp((time - start) / dur));
    if (k <= 0) return '';
    const w = rect.w * k;
    const color = opts.color ?? 'var(--hl)';
    const op = opts.opacity ?? .85;
    return `<g class="printed" opacity="${op}" transform="translate(${fmt(rect.x)} ${fmt(rect.y)}) skewX(-1.2)">` +
      `<rect x="0" y="0" width="${fmt(w)}" height="${fmt(rect.h)}" fill="${color}"/></g>`;
  }

  const penPath = ({draft, path}, id) => path ? `<path class="printed red-pen" data-pen="${id}" data-draft="${draft}" d="${path}"/>` : '';

  Object.assign(VOX, {prepare, replay, boilPath, stamp, highlight, penPath});
})();
