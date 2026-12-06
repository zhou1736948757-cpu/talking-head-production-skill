(() => {
  const find = selector => document.querySelector(selector);
  const selection = find('#sketch'), filename = find('#filename'), paper = find('#paper'), canvas = find('#canvas'), download = find('#download');
  const brush = canvas.getContext('2d');
  const boxes = {
    circle_flat: [313, 96],
    circle_big: [360, 240],
    arrow: [280, 120],
    underline: [360, 60],
    word: [240, 110],
    dimension: [60, 620],
  };
  let strokes = [], live = null, pointer = null, origin = null;

  function fit() {
    const [width, height] = boxes[selection.value];
    const scale = Math.min((paper.clientWidth - 20) / width, (paper.clientHeight - 20) / height, 4);
    if (!(scale > 0)) return;
    canvas.style.width = `${width * scale}px`;
    canvas.style.height = `${height * scale}px`;
    canvas.width = Math.ceil(width * scale * devicePixelRatio);
    canvas.height = Math.ceil(height * scale * devicePixelRatio);
    brush.setTransform(canvas.width / width, 0, 0, canvas.height / height, 0, 0);
    brush.clearRect(0, 0, width, height);
    for (const stroke of strokes) for (let index = 1; index < stroke.length; index++) draw(stroke[index - 1], stroke[index]);
  }
  function draw(from, to) {
    brush.beginPath();
    brush.strokeStyle = '#C23A2B';
    brush.lineCap = 'round';
    brush.lineWidth = (selection.value === 'word' ? 9 : 4.5) * (.55 + .6 * to[3]);
    brush.moveTo(from[0], from[1]);
    brush.lineTo(to[0], to[1]);
    brush.stroke();
  }
  function point(event) {
    const rect = canvas.getBoundingClientRect();
    const [width, height] = boxes[selection.value];
    const clamp = (value, limit) => Math.max(0, Math.min(limit, value));
    return [clamp((event.clientX - rect.left) / rect.width * width, width), clamp((event.clientY - rect.top) / rect.height * height, height),
      Math.max(0, event.timeStamp - origin), event.pressure || .35];
  }
  canvas.addEventListener('pointerdown', event => {
    if (pointer !== null || event.button !== 0) return;
    origin ??= event.timeStamp;
    pointer = event.pointerId;
    canvas.setPointerCapture(pointer);
    live = [point(event)];
    strokes.push(live);
  });
  canvas.addEventListener('pointermove', event => {
    if (event.pointerId !== pointer) return;
    const batch = event.getCoalescedEvents?.();
    for (const sample of batch?.length ? batch : [event]) {
      const next = point(sample), previous = live.at(-1);
      if (next[2] <= previous[2]) continue;
      live.push(next);
      draw(previous, next);
    }
  });
  function finish(event) {
    if (event.pointerId !== pointer) return;
    if (live.length < 2) strokes.pop();
    live = pointer = null;
    download.disabled = !strokes.length;
  }
  canvas.addEventListener('pointerup', finish);
  canvas.addEventListener('pointercancel', finish);
  function clear() {
    strokes = [];
    live = pointer = origin = null;
    download.disabled = true;
    fit();
  }
  selection.addEventListener('change', () => { filename.value = selection.value; clear(); });
  find('#clear').addEventListener('click', clear);
  download.addEventListener('click', () => {
    const name = (filename.value || selection.value).replace(/[^a-zA-Z0-9_-]/g, '_') || 'stroke';
    const link = document.createElement('a');
    link.href = URL.createObjectURL(new Blob([JSON.stringify({box: boxes[selection.value], strokes})], {type: 'application/json'}));
    link.download = `${name}.json`;
    link.click();
    setTimeout(() => URL.revokeObjectURL(link.href), 1000);
  });
  addEventListener('resize', fit);
  fit();
})();
