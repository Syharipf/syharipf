import { spawn } from 'node:child_process';
import { once } from 'node:events';
import { readFile, unlink } from 'node:fs/promises';
import { join } from 'node:path';
import { chromium } from 'playwright';

const [directory, duration = '48'] = process.argv.slice(2);
const fps = 30;
const totalFrames = Math.round(Number(duration) * fps);
const blendFrames = Math.min(24, Math.floor(totalFrames / 4));
if (!Number.isSafeInteger(totalFrames) || totalFrames < 4) {
  throw new Error('Duration must contain at least four frames');
}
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
    '-c:v', 'png', '-i', '-', '-an', '-c:v', 'libwebp_anim', '-quality', '75',
    '-loop', '0', join(directory, 'contributions.webp'),
  ], { stdio: ['pipe', 'ignore', 'inherit'] });
  const encoded = once(encoder, 'exit');
  // Observe early failures while frames are still being produced.
  encoded.catch(() => {});
  encoder.stdin.on('error', () => {});

  try {
    for (let frame = 0; frame < totalFrames; frame++) {
      const png = await page.evaluate(({ time, restart, blend }) => {
        const source = document.querySelector('canvas');
        const output = document.createElement('canvas');
        output.width = source.width;
        output.height = source.height;
        const context = output.getContext('2d');
        window.renderFrame(time);
        context.drawImage(source, 0, 0, output.width, output.height);
        if (blend > 0) {
          window.renderFrame(restart);
          context.globalAlpha = blend;
          context.drawImage(source, 0, 0, output.width, output.height);
        }
        return output.toDataURL().split(',')[1];
      }, {
        time: (frame + blendFrames) / fps,
        restart: (frame - (totalFrames - blendFrames)) / fps,
        // Blend into the lead-in that immediately precedes the first frame.
        blend: Math.max(0, (frame - (totalFrames - blendFrames) + 1) / blendFrames),
      });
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
