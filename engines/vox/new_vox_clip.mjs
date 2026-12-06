#!/usr/bin/env node
// One-command scaffolder for Vox editorial paper MG films or standalone 5-15s B-roll clips.
// Usage:
//   node engines/vox/new_vox_clip.mjs <project_dir> [--pip preview|live|off] [--fast-paper] [--sync]
import fs from 'node:fs';
import path from 'node:path';
import {spawnSync} from 'node:child_process';
import {fileURLToPath} from 'node:url';

const HERE = path.dirname(fileURLToPath(import.meta.url));
const SKILL_ROOT = path.resolve(HERE, '..', '..');
const WS_SCRIPTS = path.join(SKILL_ROOT, 'engines', 'wallstreet', 'scripts');

const args = process.argv.slice(2);
const dst = args.find(a => !a.startsWith('--'));
const SYNC = args.includes('--sync');
const FAST = args.includes('--fast-paper');
const NO_ASSETS = args.includes('--no-assets');
const pipIdx = args.indexOf('--pip');
const PIP_MODE = pipIdx >= 0 ? args[pipIdx + 1] : null;

if (!dst) {
  console.log('用法: node engines/vox/new_vox_clip.mjs <目标工程目录> [--pip preview|live|off] [--fast-paper] [--sync]');
  process.exit(1);
}

const D = path.resolve(dst);
const cp = (a, b) => { fs.mkdirSync(path.dirname(b), {recursive: true}); fs.copyFileSync(a, b); };

let local = {};
for (const p of [path.join(WS_SCRIPTS, 'local.json'), path.join(SKILL_ROOT, 'local.json')]) {
  try { Object.assign(local, JSON.parse(fs.readFileSync(p, 'utf8'))); } catch {}
}

function copyLibs() {
  const fbSrc = path.join(WS_SCRIPTS, 'film_base.js');
  if (!fs.existsSync(fbSrc)) throw Error(`找不到共享底座 ${fbSrc}，请先确保 engines/wallstreet 已就绪`);
  cp(fbSrc, path.join(D, 'lib', 'film_base.js'));
  for (const f of ['det.js', 'paper.js', 'slap.js', 'ink.js', 'cam.js', 'pip.js']) {
    cp(path.join(HERE, 'lib', f), path.join(D, 'lib', 'vox', f));
  }
}

function linkFonts() {
  const to = path.join(D, 'fonts');
  if (fs.existsSync(to)) return;
  const candidate = [local.vox_fonts_dir, local.fonts_dir, path.join(SKILL_ROOT, 'fonts')].find(p => p && fs.existsSync(p));
  if (!candidate) {
    console.warn('提醒：未在 local.json 找到 vox_fonts_dir，请手动放 NotoSerifSC-VF.ttf / SourceSerif4-VF.ttf / MiSans-*.ttf / CascadiaMono.ttf 到 fonts/');
    return;
  }
  try {
    fs.symlinkSync(path.resolve(candidate), to, 'junction');
  } catch {
    fs.mkdirSync(to, {recursive: true});
    for (const f of fs.readdirSync(candidate)) {
      if (/\.(ttf|otf|woff2?)$/i.test(f)) fs.copyFileSync(path.join(candidate, f), path.join(to, f));
    }
  }
}

if (SYNC) {
  if (!fs.existsSync(path.join(D, 'index.html'))) {
    console.error(`${D} 不是 Vox 工程目录（缺少 index.html）`);
    process.exit(1);
  }
  copyLibs();
  linkFonts();
  console.log(`已同步最新 lib/vox 与 lib/film_base.js 到 ${D}`);
  process.exit(0);
}

if (fs.existsSync(D) && fs.readdirSync(D).length) {
  console.error(`目标目录已存在且非空: ${D}`);
  process.exit(1);
}

fs.mkdirSync(D, {recursive: true});
for (const f of ['index.html', 'vox.css', 'film.js', 'script.json']) {
  cp(path.join(HERE, 'starter', f), path.join(D, f));
}
if (PIP_MODE && ['off', 'preview', 'live'].includes(PIP_MODE)) {
  const fjs = path.join(D, 'film.js');
  fs.writeFileSync(fjs, fs.readFileSync(fjs, 'utf8').replace("|| 'preview'", `|| '${PIP_MODE}'`), 'utf8');
}
for (const sub of ['assets/paper', 'assets/grain', 'assets/logo', 'assets/docs', 'assets/pen', 'assets/clips', 'out']) {
  fs.mkdirSync(path.join(D, sub), {recursive: true});
}
fs.writeFileSync(path.join(D, 'assets/clips/counts.json'), '{}\n');
copyLibs();
linkFonts();

// Generate estimated starter timeline using shared timeline_stub.mjs
const stubScript = path.join(WS_SCRIPTS, 'timeline_stub.mjs');
if (fs.existsSync(stubScript)) {
  const r = spawnSync(process.execPath, [stubScript, path.join(D, 'script.json')], {stdio: 'inherit'});
  if (r.status !== 0) process.exit(r.status ?? 1);
}

if (!NO_ASSETS) {
  const py = local.python || 'python';
  const paperArgs = [path.join(HERE, 'tools', 'paper_prep.py'), '--out', path.join(D, 'assets', 'paper')];
  if (FAST) paperArgs.push('--fast');
  const r1 = spawnSync(py, paperArgs, {stdio: 'inherit'});
  if (r1.status !== 0) console.warn('paper_prep.py 执行失败，请检查 Python/PIL/numpy 后重跑');
  const r2 = spawnSync(py, [path.join(HERE, 'tools', 'grain.py'), '--out', path.join(D, 'assets', 'grain')], {stdio: 'inherit'});
  if (r2.status !== 0) console.warn('grain.py 执行失败，请检查 Python/PIL/numpy 后重跑');
}

const renderScript = path.join(WS_SCRIPTS, 'render.mjs');
const checkScript = path.join(HERE, 'tools', 'check_vox.mjs');
console.log(`\nVox 纸媒工程已建好: ${D}`);
console.log('下一步:');
console.log(`  1. 红线自检: node "${checkScript}" --dir "${D}"`);
console.log(`  2. 静帧看图: node "${renderScript}" --dir "${D}" --stills 0.5,2.5,4.8`);
console.log(`  3. 4K超采成片: node "${renderScript}" --dir "${D}" --video --h 2160`);
console.log('  注意: 若需删除此工程目录，请先移除 fonts 目录联接，避免误删共享字体。');
