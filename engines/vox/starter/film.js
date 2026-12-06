// Vox Editorial Paper MG starter — 1920x1080 coplanar desk, 12fps craft + 30fps rostrum camera.
// Render with: node <skill>/engines/wallstreet/scripts/render.mjs --dir <this_dir> --stills 0.5,2.5,5.0
// Production 2x supersample: --video --h 2160 then ffmpeg Lanczos downscale to 1920x1080.
(() => {
  const {F30, grainFile, grainMarkup, camKeys, cameraMarkup, slap, tornCard, highlight, boilPath, stamp, pip, guideMarkup} = VOX;
  const assets = [
    'paper/desk_4k.jpg', 'paper/piece_a.jpg', 'paper/piece_b.jpg', 'paper/piece_c.jpg', 'paper/yellow_relief.jpg',
    ...Array.from({length: 24}, (_, tile) => grainFile(tile)),
  ];
  const fonts = ['900 60px "Noto Serif SC"', '900 180px "Source Serif 4"', '500 24px MiSans', '400 18px "Cascadia Mono"'];
  const params = new URLSearchParams(location.search);
  const pipMode = params.get('pip') || window.PIP_MODE || 'preview';
  const showGuides = params.get('guides') === '1' || window.GUIDES === 1;

  // Hand-drawn ellipse control points for 12fps Boiling Line example
  const circlePts = Array.from({length: 22}, (_, i) => {
    const a = (i / 21) * Math.PI * 2;
    return [1310 + Math.cos(a) * 235, 550 + Math.sin(a) * 105];
  });

  async function setup() {
    const loadAsset = async asset => {
      const image = new Image();
      image.src = `assets/${asset}`;
      await image.decode().catch(() => { throw Error(`Missing or corrupt assets/${asset}`); });
    };
    const [film] = await Promise.all([FB.init({timeline: 'timeline.json', fonts, sub: false}), ...assets.map(loadAsset)]);
    const {cue, B, BE} = film;

    const tStart = 0;
    const tSlap = cue('v01', '纸面');
    const tHl = cue('v02', '重点');
    const tPush = cue('v02', '记住');
    const tEnd = film.T.duration;

    const keyframes = [
      {at: tPush, cx: 1080, cy: 500, s: 1.18, dur: .8, ease: 'push'},
    ];

    film.shot(tStart, tEnd, t => {
      const frame = F30(t);
      const cardPose = slap(frame, F30(tSlap) - 2, 42);
      const shake = cardPose ? cardPose.shake : 0;
      const cam = camKeys(t, keyframes, shake);

      const hlMarkup = highlight(t, tHl - 1 / 30, {x: 416, y: 266, w: 380, h: 64});
      const ring = t >= tPush + .25 ? boilPath(circlePts, 77, t, 1.3) : null;

      const world =
        `<div class="desk"></div>` +
        `<svg class="world-ink screen" viewBox="0 0 1920 1080">` +
        `<text class="copy graphite" x="388" y="102" font-size="24">VOX 编辑部样镜 · 网格 A</text>` +
        `${hlMarkup}` +
        `${stamp(frame, 0, 388, 172, '<text class="headline ink" x="388" y="172" font-size="64">纸就是舞台，镜头去找内容</text>')}` +
        `<text class="headline ink" x="424" y="316" font-size="52">荧光笔只刷此刻重点</text>` +
        `<text class="source graphite" x="1824" y="1018" font-size="18" text-anchor="end">示例模板 · 替换为真实核验出处</text>` +
        `</svg>` +
        `${tornCard({
          id: 'evidence-01', xx: 1020, yy: 360, width: 690, height: 390, rotation: -1.4, seed: 108, stock: 'a',
          contents: `<svg viewBox="0 0 690 390" style="width:100%;height:100%"><g class="printed">` +
            `<text class="copy graphite" x="44" y="66" font-size="22">拍桌落定 · 提前 2 帧对齐字音</text>` +
            `<text class="number red" x="44" y="236" font-size="168">12+30</text>` +
            `<text class="mono graphite" x="44" y="310" font-size="24">12fps 手作定格 / 30fps 翻拍台推镜</text>` +
            `</g></svg>`,
        }, cardPose)}` +
        (ring ? `<svg class="world-ink screen" viewBox="0 0 1920 1080"><path class="red-pen-stroke" stroke-width="6" d="${ring.d}"/></svg>` : '');

      return cameraMarkup(cam, world) +
        `<div class="lamp screen"></div>` +
        pip(frame, pipMode, {time: t, signature: '口播主讲 · 专栏圆窗'}) +
        grainMarkup(frame) +
        (showGuides ? guideMarkup : '');
    });

    await film.go({defs: ''});
  }
  window.ready = setup();
})();
