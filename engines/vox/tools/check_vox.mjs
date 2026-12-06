#!/usr/bin/env node
// Generalized zero-browser static & asset redline checker for Vox editorial MG projects.
// Usage: node check_vox.mjs --dir <vox_project_dir>
import assert from 'node:assert/strict';
import {createHash} from 'node:crypto';
import fs from 'node:fs';
import path from 'node:path';

const idx = process.argv.indexOf('--dir');
const root = path.resolve(idx >= 0 ? process.argv[idx + 1] : process.cwd());
const rel = p => path.join(root, p);
const exists = p => fs.existsSync(rel(p));
const text = p => fs.readFileSync(rel(p), 'utf8');
const bytes = p => fs.readFileSync(rel(p));
const digest = b => createHash('sha256').update(b).digest('hex');

const errors = [];
const warns = [];

function walk(dir, out = []) {
  for (const entry of fs.readdirSync(dir, {withFileTypes: true})) {
    if (entry.name === 'node_modules' || entry.name === 'out' || entry.name.startsWith('.')) continue;
    const full = path.join(dir, entry.name);
    if (entry.isDirectory()) walk(full, out);
    else out.push(path.relative(root, full).replaceAll('\\', '/'));
  }
  return out;
}

// 1. Forbidden non-deterministic / web-UI patterns (skip film_base.js & checker scripts)
const forbidden = [
  ['NON_DETERMINISTIC_API', /\b(?:Math\.random|Date\.now|performance\.now)\b/],
  ['CSS_KEYFRAMES', /@(?:-webkit-)?keyframes\b/],
  ['CSS_TRANSITION_OR_BOXSHADOW', /(?:^|[;{\s])(?:box-shadow|transition(?:-[\w-]+)?|animation(?:-[\w-]+)?)\s*:/m],
  ['PURE_BLACK_OR_WHITE', /#(?:000(?:000)?|fff(?:fff)?)(?![\da-f])/i],
];

for (const file of walk(root)) {
  if (!/\.(?:js|mjs|css|html|svg)$/.test(file)) continue;
  if (file.endsWith('film_base.js') || file.endsWith('check_vox.mjs') || file.endsWith('pen_capture.js') || file.endsWith('pen_capture.html')) continue;
  const content = text(file);
  for (const [code, rx] of forbidden) {
    if (rx.test(content)) errors.push(`[${code}] ${file} 命中禁用写法 ${rx}`);
  }
  for (const m of content.matchAll(/border-radius\s*:\s*([^;}"']+)/g)) {
    if (!/^[012](?:px)?$/.test(m[1].trim())) errors.push(`[BORDER_RADIUS] ${file} 使用了圆角 ${m[1].trim()}（Vox 红线 ≤2px）`);
  }
}

// 2. Verify vox.css multiply / grain / font declarations
if (exists('vox.css')) {
  const css = text('vox.css');
  if (!/mix-blend-mode\s*:\s*multiply/.test(css)) errors.push('[MISSING_MULTIPLY] vox.css 缺少油墨 multiply 混合模式');
  if (!/mix-blend-mode\s*:\s*overlay/.test(css)) warns.push('[MISSING_GRAIN_OVERLAY] vox.css 缺少胶片颗粒 overlay 声明');
  for (const m of css.matchAll(/url\((fonts\/[^)]+)\)/g)) {
    if (!exists(m[1]) || fs.statSync(rel(m[1])).size < 1024) warns.push(`[MISSING_FONT] 缺少字体文件 ${m[1]}（将退化为系统字体）`);
  }
} else {
  errors.push('[MISSING_CSS] 工程缺少 vox.css');
}

// 3. Verify 4K paper stock & 24 unique film grain tiles
function jpegSize(buffer) {
  assert.equal(buffer.readUInt16BE(0), 0xffd8);
  for (let offset = 2; offset < buffer.length;) {
    assert.equal(buffer[offset], 255);
    const marker = buffer[offset + 1];
    if ([0xc0, 0xc1, 0xc2].includes(marker)) return [buffer.readUInt16BE(offset + 7), buffer.readUInt16BE(offset + 5)];
    offset += 2 + buffer.readUInt16BE(offset + 2);
  }
  throw Error('JPEG dimensions unavailable');
}

if (exists('assets/paper/desk_4k.jpg')) {
  const [w, h] = jpegSize(bytes('assets/paper/desk_4k.jpg'));
  if (w < 3840 || h < 2160) errors.push(`[PAPER_SIZE] desk_4k.jpg 尺寸 ${w}x${h}，需 ≥3840x2160`);
  const stocks = ['desk_4k', 'piece_a', 'piece_b', 'piece_c', 'yellow_relief'].filter(n => exists(`assets/paper/${n}.jpg`));
  if (new Set(stocks.map(n => digest(bytes(`assets/paper/${n}.jpg`)))).size !== stocks.length) {
    errors.push('[DUPLICATE_PAPER] 剪报纸片与底纸纹理完全相同，请重跑 paper_prep.py');
  }
} else {
  errors.push('[MISSING_PAPER] 缺少 assets/paper/desk_4k.jpg，请运行 paper_prep.py');
}

const grainHashes = new Set();
let grainCount = 0;
for (let i = 0; i < 24; i++) {
  const f = `assets/grain/g${String(i).padStart(2, '0')}.png`;
  if (exists(f)) { grainCount++; grainHashes.add(digest(bytes(f))); }
}
if (grainCount < 24 || grainHashes.size < 24) {
  errors.push(`[MISSING_GRAIN] 仅找到 ${grainCount}/24 张独立胶片颗粒（唯一 ${grainHashes.size}），请运行 grain.py`);
}

// 4. Verify timeline.json consistency
if (exists('timeline.json')) {
  const tl = JSON.parse(text('timeline.json'));
  if (!Array.isArray(tl.beats) || !tl.beats.length) errors.push('[EMPTY_TIMELINE] timeline.json 缺少 beats');
} else {
  errors.push('[MISSING_TIMELINE] 缺少 timeline.json');
}

console.log(`=== Vox 红线扫描: ${root} ===`);
for (const w of warns) console.log(`  ! ${w}`);
for (const e of errors) console.log(`  ✗ ${e}`);
if (!errors.length && !warns.length) console.log('✓ 全部 Vox 静态红线与资产检查通过。');
else if (!errors.length) console.log(`✓ 无硬错误（有 ${warns.length} 条提醒）。`);
process.exit(errors.length ? 2 : 0);
