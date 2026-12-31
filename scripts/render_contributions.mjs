import { spawn } from 'node:child_process';
import { once } from 'node:events';
import { readFile, unlink } from 'node:fs/promises';
import { join } from 'node:path';
import { chromium } from 'playwright';

const [directory, duration = '48'] = process.argv.slice(2);
const fps = 30;
const dataPath = join(directory, 'contributions.json');
const calendar = JSON.parse(await readFile(dataPath, 'utf8'));
const browser = await chromium.launch({ executablePath: process.env.CHROMIUM_PATH });

try {
  const page = await browser.newPage();
  const errors = [];
  page.on('pageerror', error => errors.push(error));
  await page.goto(new URL('./contributions.html', import.meta.url).href);
  await page.evaluate(data => window.setCalendar(data), calendar);

  const encoder = spawn('ffmpeg', [
    '-y', '-loglevel', 'error', '-f', 'image2pipe', '-framerate', String(fps),
    '-c:v', 'png', '-i', '-', '-an', '-c:v', 'libwebp_anim', '-quality', '65',
    '-loop', '0', join(directory, 'contributions.webp'),
  ], { stdio: ['pipe', 'ignore', 'inherit'] });
  const encoded = once(encoder, 'exit');
  // Observe early failures while frames are still being produced.
  encoded.catch(() => {});
  encoder.stdin.on('error', () => {});

  try {
    for (let frame = 0; frame < Number(duration) * fps; frame++) {
      const png = await page.evaluate(time => {
        window.renderFrame(time);
        return document.querySelector('canvas').toDataURL().split(',')[1];
      }, frame / fps);
      if (errors.length) throw errors[0];
      await new Promise((resolve, reject) => {
        encoder.stdin.write(Buffer.from(png, 'base64'), error => error ? reject(error) : resolve());
      });
    }
    encoder.stdin.end();
    const [code] = await encoded;
    if (code !== 0) throw new Error(`ffmpeg exited with status ${code}`);
  } finally {
    if (encoder.exitCode === null && encoder.signalCode === null) encoder.kill();
    await encoded.catch(() => {});
  }
  await unlink(dataPath);
} finally {
  await browser.close();
}
