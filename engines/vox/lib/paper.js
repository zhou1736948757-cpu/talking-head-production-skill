(() => {
  // Paper stocks, single-source warm-brown dual shadows, scissor cut & dual-layer torn edges, film grain & page-flip shadow.
  const {sgn, fmt, hash} = VOX;

  function shadow(height) {
    const warm = 'var(--shadow-rgb)';
    const layer = (xx, yy, blur, opacity) => `drop-shadow(${fmt(xx)}px ${fmt(yy)}px ${fmt(blur)}px rgba(${warm},${fmt(opacity)}))`;
    return `${layer(1.5 + 10 * height, 2.5 + 22 * height, 3 + 36 * height, .28 - .10 * height)} ${layer(6 + 14 * height, 12 + 30 * height, 22 + 40 * height, .12 - .04 * height)}`;
  }

  function scissor(width, height, seed) {
    const corners = [
      [1.1, 2.0], [width * .61, .8], [width - 1.2, 1.2],
      [width - 1.8, height - .7], [width * .34, height - 1.1], [1.9, height - 2.1],
    ];
    return `polygon(${corners.map(([xx, yy], index) =>
      `${fmt(Math.max(0, Math.min(width, xx + 1.15 * sgn(seed, index, 0))))}px ${fmt(Math.max(0, Math.min(height, yy + .74 * sgn(seed, index, 1))))}px`
    ).join(',')})`;
  }

  function _vnoise(seed, pos) {
    const i = Math.floor(pos), f = pos - i;
    return sgn(seed, i, 71) * (1 - f) + sgn(seed, i + 1, 71) * f;
  }

  function tornEdge(seed, p0, p1, {amp = 6, step = 7} = {}) {
    const dx = p1[0] - p0[0], dy = p1[1] - p0[1];
    const len = Math.hypot(dx, dy) || 1;
    const nx = -dy / len, ny = dx / len;
    const count = Math.max(2, Math.floor(len / step));
    const pts = [];
    for (let i = 0; i <= count; i++) {
      const u = i / count;
      const disp = (i === 0 || i === count) ? 0 : amp * (.60 * _vnoise(seed, i / 4) + .28 * _vnoise(seed + 13, i / 1.5) + .12 * _vnoise(seed + 29, i));
      pts.push([p0[0] + dx * u + nx * disp, p0[1] + dy * u + ny * disp]);
    }
    return pts;
  }

  function tornPolygons(width, height, seed, sides = {top: true, right: true, bottom: true, left: true}) {
    const build = (amp, step, outset) => {
      const o = outset;
      const edges = [
        sides.top ? tornEdge(seed + 1, [-o, -o], [width + o, -o], {amp, step}) : [[-o, -o], [width + o, -o]],
        sides.right ? tornEdge(seed + 2, [width + o, -o], [width + o, height + o], {amp, step}) : [[width + o, -o], [width + o, height + o]],
        sides.bottom ? tornEdge(seed + 3, [width + o, height + o], [-o, height + o], {amp, step}) : [[width + o, height + o], [-o, height + o]],
        sides.left ? tornEdge(seed + 4, [-o, height + o], [-o, -o], {amp, step}) : [[-o, height + o], [-o, -o]],
      ];
      const pts = edges.flatMap((e, idx) => idx ? e.slice(1) : e);
      return pts.map(([x, y]) => `${fmt(x)},${fmt(y)}`).join(' ');
    };
    return {
      paper: build(6, 7, 0),
      fiber: build(7.5, 3.5, 2.5),
    };
  }

  function tornCard(opts, pose) {
    if (!pose) return '';
    const {id = 'torn', xx, yy, width, height, rotation = 0, seed = 101, stock = 'a', contents = '', sides} = opts;
    const polys = tornPolygons(width, height, seed, sides);
    const pad = 16;
    const vb = `${-pad} ${-pad} ${width + pad * 2} ${height + pad * 2}`;
    return `<div id="${id}" class="tag torn-card" data-k="${pose.k ?? 0}" style="left:${xx}px;top:${yy}px;width:${width}px;height:${height}px;transform:translate(${fmt(pose.dx ?? 0)}px,${fmt(pose.dy ?? 0)}px) rotate(${fmt(rotation + (pose.rotation ?? 0))}deg) scale(${fmt(pose.scale ?? 1)});filter:${pose.blur ? `blur(${pose.blur}px) ` : ''}${shadow(pose.height ?? 0)}">` +
      `<svg style="position:absolute;left:${-pad}px;top:${-pad}px;width:${width + pad * 2}px;height:${height + pad * 2}px;overflow:visible" viewBox="${vb}">` +
      `<defs><pattern id="tp-${id}" patternUnits="userSpaceOnUse" width="${width}" height="${height}"><image href="assets/paper/piece_${stock}.jpg" width="${width}" height="${height}" preserveAspectRatio="xMidYMid slice"/></pattern></defs>` +
      `<polygon points="${polys.fiber}" fill="var(--fiber)"/>` +
      `<polygon points="${polys.paper}" fill="url(#tp-${id})"/>` +
      `</svg><div style="position:relative;width:100%;height:100%">${contents}</div></div>`;
  }

  const grainFile = tile => `grain/g${String(tile).padStart(2, '0')}.png`;
  const grain = frame => ({tile: Math.floor(hash(frame, 7) * 24), xx: hash(frame, 11) * 1024, yy: hash(frame, 13) * 1024});

  function grainMarkup(frame) {
    const g = grain(frame);
    return `<div class="grain screen" style="background-image:url(assets/${grainFile(g.tile)});background-position:${fmt(g.xx)}px ${fmt(g.yy)}px"></div>`;
  }

  function flipShadow(frame, cutFrame) {
    const d = frame - cutFrame;
    if (d !== -2 && d !== -1) return '';
    const left = d === -2 ? 1280 : 620;
    return `<div class="screen printed" style="left:${left}px;width:140px;background:linear-gradient(90deg,rgba(var(--shadow-rgb),0),rgba(var(--shadow-rgb),.18),rgba(var(--shadow-rgb),0))"></div>`;
  }

  function clippingTag(placement, pose) {
    if (!pose) return '';
    const {id, xx, yy, width, height, rotation = 0, seed = 1, contents = '', stock = 'a'} = placement;
    return `<div id="${id}" class="tag" data-k="${pose.k}" style="left:${xx}px;top:${yy}px;width:${width}px;height:${height}px;transform:translate(${fmt(pose.dx)}px,${fmt(pose.dy)}px) rotate(${rotation + pose.rotation}deg) scale(${pose.scale});filter:${pose.blur ? `blur(${pose.blur}px) ` : ''}${shadow(pose.height)}"><div class="tag-paper" style="clip-path:${scissor(width, height, seed)};background-image:url(assets/paper/piece_${stock}.jpg)"></div>${contents}</div>`;
  }

  Object.assign(VOX, {shadow, scissor, tornEdge, tornPolygons, tornCard, grain, grainFile, grainMarkup, flipShadow, clippingTag});
})();
