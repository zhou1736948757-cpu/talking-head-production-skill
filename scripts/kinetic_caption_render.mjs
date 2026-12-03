// Deterministic offline RGBA kinetic subtitle renderer (Playwright / Puppeteer + Chromium/Edge + FFmpeg).
// Renders transparent overlay videos (.mov ProRes 4444 / .webm VP9 alpha), direct composited MP4s, or inspection stills.
import fs from 'node:fs/promises';
import path from 'node:path';
import http from 'node:http';
import { fileURLToPath } from 'node:url';
import { createRequire } from 'node:module';
import { spawn } from 'node:child_process';
import { once } from 'node:events';
import { createHash } from 'node:crypto';

function parseArgs(argv) {
  const out = {};
  for (let i = 0; i < argv.length; i++) {
    const a = argv[i];
    if (a.startsWith('--')) {
      const key = a.slice(2);
      const next = argv[i + 1];
      if (!next || next.startsWith('--')) {
        out[key] = true;
      } else {
        out[key] = next;
        i++;
      }
    }
  }
  return out;
}

const args = parseArgs(process.argv.slice(2));
for (const req of ['spec', 'out', 'browser', 'driver-module', 'driver-kind']) {
  if (!args[req]) throw new Error(`Missing required argument --${req}`);
}

const __dirname = path.dirname(fileURLToPath(import.meta.url));
const templatePath = path.resolve(__dirname, '..', 'assets', 'kinetic-stage.html');
const templateHtml = await fs.readFile(templatePath, 'utf8');

const specPath = path.resolve(args.spec);
const spec = JSON.parse(await fs.readFile(specPath, 'utf8'));
const width = Number(spec.width);
const height = Number(spec.height);
const fps = Number(spec.fps || 30);
const duration = Number(spec.duration);

if (!Number.isInteger(width) || !Number.isInteger(height) || width < 64 || height < 64 || width % 2 !== 0 || height % 2 !== 0) {
  throw new Error(`Invalid canvas dimensions: ${width}x${height}`);
}
if (!Number.isFinite(fps) || fps < 1 || fps > 60) throw new Error(`Invalid fps: ${fps}`);
if (!Number.isFinite(duration) || duration <= 0 || duration > 3600) throw new Error(`Invalid duration: ${duration}`);

const fontMap = new Map();
const fontCss = [];
if (spec.font) {
  const fpath = path.resolve(spec.font);
  const ext = path.extname(fpath).toLowerCase();
  fontMap.set('/fonts/primary' + ext, fpath);
  fontCss.push(`@font-face { font-family: 'KineticPrimary'; src: url('/fonts/primary${ext}'); font-weight: 100 900; font-style: normal; font-display: block; }`);
}
if (spec.sub_font) {
  const fpath = path.resolve(spec.sub_font);
  const ext = path.extname(fpath).toLowerCase();
  fontMap.set('/fonts/secondary' + ext, fpath);
  fontCss.push(`@font-face { font-family: 'KineticSecondary'; src: url('/fonts/secondary${ext}'); font-weight: 100 900; font-style: normal; font-display: block; }`);
}

const renderedHtml = templateHtml
  .replace('/*__FONT_CSS__*/', fontCss.join('\n'))
  .replaceAll('/*__W__*/', String(width))
  .replaceAll('/*__H__*/', String(height));

let server, browser, encoder;
const errors = [];
const blocked = [];

async function main() {
  const mime = { '.ttf': 'font/ttf', '.otf': 'font/otf', '.woff': 'font/woff', '.woff2': 'font/woff2' };
  server = http.createServer(async (req, res) => {
    try {
      const pathname = new URL(req.url, 'http://127.0.0.1').pathname;
      if (pathname === '/' || pathname === '/index.html') {
        res.writeHead(200, { 'Content-Type': 'text/html; charset=utf-8', 'Cache-Control': 'no-store' });
        return res.end(renderedHtml);
      }
      if (fontMap.has(pathname)) {
        const bytes = await fs.readFile(fontMap.get(pathname));
        res.writeHead(200, { 'Content-Type': mime[path.extname(pathname).toLowerCase()] || 'application/octet-stream', 'Cache-Control': 'no-store' });
        return res.end(bytes);
      }
      res.writeHead(404);
      res.end();
    } catch {
      res.writeHead(500);
      res.end();
    }
  });

  await new Promise((resolve, reject) => {
    server.once('error', reject);
    server.listen(0, '127.0.0.1', resolve);
  });
  const origin = `http://127.0.0.1:${server.address().port}`;

  const require = createRequire(import.meta.url);
  const driverMod = require(path.resolve(args['driver-module']));
  let page;

  if (args['driver-kind'] === 'playwright') {
    browser = await driverMod.chromium.launch({ executablePath: path.resolve(args.browser), headless: true });
    const ctx = await browser.newContext({ viewport: { width, height }, deviceScaleFactor: 1 });
    page = await ctx.newPage();
    await page.route('**/*', (route) => {
      const u = route.request().url();
      if (u.startsWith(origin + '/')) route.continue();
      else { blocked.push(u.split('?')[0]); route.abort(); }
    });
    page.on('pageerror', (e) => errors.push(e.message));
    page.on('console', (m) => { if (m.type() === 'error') errors.push(m.text()); });
    await page.addInitScript((val) => { window.__KINETIC_SPEC__ = val; }, spec);
  } else {
    browser = await driverMod.launch({ executablePath: path.resolve(args.browser), headless: true });
    page = await browser.newPage();
    await page.setViewport({ width, height, deviceScaleFactor: 1 });
    await page.setRequestInterception(true);
    page.on('request', (req) => {
      const u = req.url();
      if (u.startsWith(origin + '/')) req.continue();
      else { blocked.push(u.split('?')[0]); req.abort(); }
    });
    page.on('pageerror', (e) => errors.push(e.message));
    page.on('console', (m) => { if (m.type() === 'error') errors.push(m.text()); });
    await page.evaluateOnNewDocument((val) => { window.__KINETIC_SPEC__ = val; }, spec);
  }

  await page.goto(origin + '/index.html', { waitUntil: 'networkidle', timeout: 30000 }).catch(async () => {
    await page.goto(origin + '/index.html', { waitUntil: 'load', timeout: 30000 });
  });
  await page.waitForFunction(() => window.__ready === true, { timeout: 30000 });

  const capturePng = async (t) => {
    await page.evaluate((timeVal) => { window.__renderFrame(timeVal); }, t);
    return await page.screenshot({ type: 'png', omitBackground: true });
  };

  if (args['stills-dir'] && args['still-times']) {
    const sdir = path.resolve(args['stills-dir']);
    await fs.mkdir(sdir, { recursive: true });
    const times = String(args['still-times']).split(',').map(Number).filter(Number.isFinite);
    for (const st of times) {
      const buf = await capturePng(st);
      await fs.writeFile(path.join(sdir, `frame_${st.toFixed(2)}s.png`), buf);
    }
  }

  const totalFrames = Math.max(1, Math.round(duration * fps));
  const firstCue = (spec.cues || [])[0];
  const sampleT = firstCue ? Math.min(duration - 0.05, firstCue.start + Math.min(0.35, (firstCue.end - firstCue.start) * 0.5)) : 0;
  const s1 = await capturePng(sampleT);
  await capturePng(0);
  const s2 = await capturePng(sampleT);
  if (Buffer.compare(s1, s2) !== 0) {
    throw new Error('Determinism check failed: repeated semantic timestamp rendered different pixels');
  }

  const outPath = path.resolve(args.out);
  await fs.mkdir(path.dirname(outPath), { recursive: true });
  const ext = path.extname(outPath).toLowerCase();

  let ffmpegArgs;
  if (args.composite) {
    const bg = path.resolve(args.composite);
    ffmpegArgs = [
      '-v', 'error', '-y',
      '-i', bg,
      '-f', 'image2pipe', '-framerate', String(fps), '-c:v', 'png', '-i', 'pipe:0',
      '-filter_complex', `[0:v]scale=${width}:${height}:force_original_aspect_ratio=decrease,pad=${width}:${height}:(ow-iw)/2:(oh-ih)/2[bg];[bg][1:v]overlay=0:0:shortest=1,format=yuv420p[outv]`,
      '-map', '[outv]', '-map', '0:a?',
      '-c:v', 'libx264', '-crf', '18', '-pix_fmt', 'yuv420p',
      '-c:a', 'copy', '-movflags', '+faststart',
      outPath
    ];
  } else if (ext === '.mov') {
    ffmpegArgs = [
      '-v', 'error', '-y',
      '-f', 'image2pipe', '-framerate', String(fps), '-c:v', 'png', '-i', 'pipe:0',
      '-c:v', 'prores_ks', '-profile:v', '4444', '-pix_fmt', 'yuva444p10le', '-an',
      outPath
    ];
  } else if (ext === '.webm') {
    ffmpegArgs = [
      '-v', 'error', '-y',
      '-f', 'image2pipe', '-framerate', String(fps), '-c:v', 'png', '-i', 'pipe:0',
      '-c:v', 'libvpx-vp9', '-pix_fmt', 'yuva420p', '-crf', '22', '-b:v', '0', '-auto-alt-ref', '0', '-an',
      outPath
    ];
  } else {
    ffmpegArgs = [
      '-v', 'error', '-y',
      '-f', 'lavfi', '-i', `color=c=#141923:s=${width}x${height}:r=${fps}:d=${duration.toFixed(3)}`,
      '-f', 'image2pipe', '-framerate', String(fps), '-c:v', 'png', '-i', 'pipe:0',
      '-filter_complex', '[0:v][1:v]overlay=0:0:shortest=1,format=yuv420p[outv]',
      '-map', '[outv]', '-c:v', 'libx264', '-crf', '18', '-pix_fmt', 'yuv420p', '-an', '-movflags', '+faststart',
      outPath
    ];
  }

  encoder = spawn('ffmpeg', ffmpegArgs, { stdio: ['pipe', 'ignore', 'pipe'] });
  let encErr = '';
  encoder.stderr.on('data', (d) => { encErr += d.toString(); });
  const done = once(encoder, 'close');

  const sampleIndices = new Set([0, Math.min(totalFrames - 1, Math.floor(totalFrames * 0.25)), Math.floor(totalFrames * 0.5), totalFrames - 1]);
  const frameSamples = [];
  const renderMs = [];
  for (let f = 0; f < totalFrames; f++) {
    const t0 = performance.now();
    const buf = await capturePng(f / fps);
    renderMs.push(performance.now() - t0);
    if (sampleIndices.has(f)) {
      frameSamples.push({ frame: f, sha256: createHash('sha256').update(buf).digest('hex') });
    }
    if (!encoder.stdin.write(buf)) await once(encoder.stdin, 'drain');
  }
  encoder.stdin.end();
  const [code] = await done;
  if (code !== 0) throw new Error(`FFmpeg failed (${code}): ${encErr}`);
  if (errors.length || blocked.length) {
    throw new Error(`Render QA violations: ${JSON.stringify({ errors, blocked })}`);
  }

  const facts = {
    format: 'koubo-kinetic-captions@1',
    output: outPath,
    composited: Boolean(args.composite),
    alpha_channel: !args.composite && (ext === '.mov' || ext === '.webm'),
    frames: totalFrames,
    fps,
    duration: Number((totalFrames / fps).toFixed(3)),
    dimensions: [width, height],
    presets_used: Array.from(new Set((spec.cues || []).map(c => c.preset || spec.default_preset || 'clean-base'))),
    deterministic_sample: true,
    frame_samples: frameSamples,
    mean_capture_ms: Number((renderMs.reduce((a, b) => a + b, 0) / renderMs.length).toFixed(2)),
    errors,
    external_requests: blocked.length
  };
  await fs.writeFile(outPath + '.qa.json', JSON.stringify(facts, null, 2) + '\n', 'utf8');
  console.log(JSON.stringify(facts));
}

try {
  await main();
} finally {
  if (encoder && encoder.exitCode === null) encoder.kill();
  if (browser) await browser.close();
  if (server) await new Promise((resolve) => server.close(resolve));
}
