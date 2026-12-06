(() => {
  // Bottom-left locked Ø248 editorial author circular PIP with warm paper collar, KO guides & paper-dip transition.
  const {shadow, stamp, fmt, clamp} = VOX;
  const KO = {left: 0, top: 708, right: 388, bottom: 1080};
  const grid = Array.from({length: 12}, (_, index) => 96 + index * 146).flatMap(left => [left, left + 122]);
  const guideMarkup = `<svg class="guides screen" viewBox="0 0 1920 1080" aria-hidden="true"><g class="grid-lines">${grid.map(xx => `<path d="M${xx} 54V1026"/>`).join('')}</g><rect class="ko" x=".5" y="708.5" width="387" height="371"/></svg>`;

  function _dipOpacity(time, dipTimes = []) {
    let op = 1;
    for (const dt of dipTimes) {
      const d = Math.abs(time - dt);
      if (d < .2) op = Math.min(op, clamp(d / .2));
    }
    return op;
  }

  // opts: {mode:'off'|'preview'|'live', frame, time, signature, signatureFrames=75, hostSrc, dipTimes, zoom=1.15, offsetY=0}
  function pip(frame, mode = 'preview', opts = {}) {
    if (mode === 'off') return '';
    const sigText = opts.signature ?? '';
    const sigFrames = opts.signatureFrames ?? 75;
    let signature = '';
    if (sigText && frame < sigFrames) {
      const name = `<text class="copy graphite printed" x="84" y="735" font-size="18">${sigText}</text><path class="pencil printed" d="M84 741.5h120"/>`;
      signature = `<svg class="signature screen" viewBox="0 0 1920 1080" aria-label="${sigText}">${frame === sigFrames - 1 ? stamp(frame, sigFrames - 1, 84, 735, name, true) : stamp(frame, 0, 84, 735, name)}</svg>`;
    }

    let inner;
    if (mode === 'live' && opts.hostSrc) {
      const op = _dipOpacity(opts.time ?? frame / 30, opts.dipTimes);
      const z = opts.zoom ?? 1.15;
      const w = 248 * z, h = 248 * z;
      const x = 134 - w / 2, y = 134 - h / 2 + (opts.offsetY ?? 0);
      inner = `<circle cx="134" cy="134" r="124" fill="var(--paper-hi)"/>` +
        `<image href="${opts.hostSrc}" x="${fmt(x)}" y="${fmt(y)}" width="${fmt(w)}" height="${fmt(h)}" preserveAspectRatio="xMidYMid slice" opacity="${fmt(op)}" style="filter:contrast(.94) saturate(.9) sepia(.06)"/>`;
    } else {
      inner = `<circle cx="134" cy="134" r="124" fill="#CFC6B6"/>` +
        `<circle cx="134" cy="134" r="124" fill="url(#portrait-light)"/>` +
        `<path d="M29 234C32 192 67 164 115 157L117 133H151L153 157C200 164 234 192 239 234Z" fill="url(#portrait-ink)"/>` +
        `<circle cx="134" cy="112" r="46" fill="url(#portrait-ink)"/>` +
        `<text class="copy pencil-fill printed" x="134" y="245" font-size="14" text-anchor="middle" letter-spacing=".09em">HOST · Ø248</text>`;
    }

    return `<div class="pip" data-pip="${mode}" style="filter:${shadow(.15)}">` +
      `<svg viewBox="0 0 268 268" role="img" aria-label="专栏作者圆窗">` +
      `<defs><pattern id="collar-paper" patternUnits="userSpaceOnUse" width="384" height="384"><image href="assets/paper/piece_c.jpg" width="384" height="384"/></pattern>` +
      `<clipPath id="portrait-circle"><circle cx="134" cy="134" r="124"/></clipPath>` +
      `<radialGradient id="portrait-light" cx=".28" cy=".19" r=".87"><stop stop-color="#E3D9C6" stop-opacity=".78"/><stop offset="1" stop-color="#B9AE9B" stop-opacity=".37"/></radialGradient>` +
      `<linearGradient id="portrait-ink" x1=".22" y1="0" x2=".8" y2="1"><stop stop-color="#B9AE9B"/><stop offset="1" stop-color="#8A8377" stop-opacity=".82"/></linearGradient></defs>` +
      `<circle cx="134" cy="134" r="134" fill="url(#collar-paper)"/>` +
      `<g clip-path="url(#portrait-circle)">${inner}</g>` +
      `<circle class="pip-rule" cx="134" cy="134" r="123.5"/></svg></div>${signature}`;
  }

  Object.assign(VOX, {KO, pip, guideMarkup});
})();
