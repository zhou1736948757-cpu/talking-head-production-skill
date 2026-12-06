(() => {
  // Deterministic math, 12fps/30fps mixed-frame timing & editorial easing curves.
  const hash = (aa, bb = 0, cc = 0) => {
    let bits = Math.imul(aa ^ 0x9E3779B9, 0x85EBCA6B) ^ Math.imul((bb + 0x632BE5AB) | 0, 0xC2B2AE35) ^ Math.imul((cc + 0x27D4EB2F) | 0, 0x165667B1);
    bits ^= bits >>> 15;
    bits = Math.imul(bits, 0x2C1B3C6D);
    bits ^= bits >>> 12;
    bits = Math.imul(bits, 0x297A2D39);
    bits ^= bits >>> 15;
    return (bits >>> 0) / 4294967296;
  };
  const sgn = (...args) => 2 * hash(...args) - 1;
  const F = (time, fps = 30) => Math.floor(time * fps + 1e-6);
  const F30 = time => F(time, 30);
  const D12 = time => Math.floor(time * 12 + 1e-6);
  const hold12 = (time, start = 0) => start + D12(Math.max(0, time - start)) / 12;
  const clamp = value => Math.max(0, Math.min(1, value));
  const bez = (x1, y1, x2, y2) => {
    const curve = (p, first, second) => 3 * (1 - p) ** 2 * p * first + 3 * (1 - p) * p ** 2 * second + p ** 3;
    const slope = (p, first, second) => 3 * (1 - p) ** 2 * first + 6 * (1 - p) * p * (second - first) + 3 * p ** 2 * (1 - second);
    const solve = input => {
      const target = clamp(input);
      if (target === 0 || target === 1) return target;
      let p = target, lo = 0, hi = 1;
      for (let index = 0; index < 8; index++) {
        const error = curve(p, x1, x2) - target;
        if (Math.abs(error) < 1e-12) break;
        if (error > 0) hi = p;
        else lo = p;
        const next = p - error / slope(p, x1, x2);
        p = next > lo && next < hi ? next : (lo + hi) / 2;
      }
      return p;
    };
    return Object.assign(input => curve(solve(input), y1, y2), {
      slope(input) {
        const p = solve(input);
        return slope(p, y1, y2) / slope(p, x1, x2);
      },
    });
  };
  const E = {
    push: bez(.6, 0, .15, 1),
    pan: bez(.7, 0, .2, 1),
    hl: bez(.45, 0, .25, 1),
    grow: bez(.5, 0, .3, 1),
    out12: p => 1 - (1 - clamp(p)) ** 3,
  };
  window.VOX = {hash, sgn, F, F30, D12, hold12, E, bez, clamp, fmt: value => +value.toFixed(5)};
})();
