#!/usr/bin/env node
// Renders a Mermaid change diagram to PNG with the shared style and a color legend.
// Usage: node render-diagram.mjs <input.mmd> <output.png> [--title "<title>"]
import { execFileSync } from 'node:child_process';
import { mkdtempSync, readFileSync, writeFileSync } from 'node:fs';
import os from 'node:os';
import path from 'node:path';
import { fileURLToPath, pathToFileURL } from 'node:url';

const here = path.dirname(fileURLToPath(import.meta.url));
const args = process.argv.slice(2);
const titleIndex = args.indexOf('--title');
const title = titleIndex >= 0 ? args.splice(titleIndex, 2)[1] : '';
const [input, output] = args;
if (!input || !output) {
  console.error('Usage: node render-diagram.mjs <input.mmd> <output.png> [--title "<title>"]');
  process.exit(2);
}

const work = mkdtempSync(path.join(os.tmpdir(), 'change-diagram-'));
const svgPath = path.join(work, 'diagram.svg');
execFileSync('npx', ['-y', '@mermaid-js/mermaid-cli@12', '-i', path.resolve(input), '-o', svgPath,
  '-c', path.join(here, 'mermaid-config.json'), '-b', 'transparent'], { stdio: ['ignore', 'ignore', 'inherit'] });

const svg = readFileSync(svgPath, 'utf8');
const viewBox = svg.match(/viewBox="[-\d.]+ [-\d.]+ ([\d.]+) ([\d.]+)"/);
if (!viewBox) throw new Error('Mermaid did not return a sized SVG');
const [width, height] = [Math.ceil(Number(viewBox[1])), Math.ceil(Number(viewBox[2]))];

const legend = [
  ['Sin cambios', '#ffffff', '#cbd5e1', 'solid', '#0f172a'],
  ['Cambia', '#fef3c7', '#d97706', 'solid', '#78350f'],
  ['Nuevo', '#dcfce7', '#16a34a', 'dashed', '#14532d'],
  ['Sale', '#fee2e2', '#dc2626', 'dashed', '#7f1d1d'],
].map(([label, fill, stroke, line, color]) =>
  `<span class="chip" style="background:${fill};border:2px ${line} ${stroke};color:${color}">${label}</span>`).join('');

const padding = 32;
const pageWidth = Math.max(width, 480) + padding * 2;
const pageHeight = height + padding * 2 + (title ? 44 : 0) + 72;
const html = `<!doctype html><meta charset="utf-8"><style>
  body{margin:0;background:#fff;font-family:Inter,Helvetica,Arial,sans-serif;color:#0f172a}
  .card{box-sizing:border-box;width:${pageWidth}px;height:${pageHeight}px;padding:${padding}px}
  h1{margin:0 0 16px;font-size:18px;font-weight:600;color:#0f172a}
  .diagram svg{display:block;margin:0 auto;width:${width}px;height:${height}px;max-width:none}
  .legend{display:flex;gap:12px;justify-content:center;align-items:center;margin-top:24px;
    padding-top:16px;border-top:1px solid #e2e8f0;font-size:13px;color:#475569}
  .chip{padding:4px 12px;border-radius:8px;font-weight:500}
</style><div class="card">${title ? `<h1>${title.replace(/</g, '&lt;')}</h1>` : ''}
<div class="diagram">${svg}</div><div class="legend"><span>Leyenda</span>${legend}</div></div>`;
const htmlPath = path.join(work, 'diagram.html');
writeFileSync(htmlPath, html);

const chrome = process.env.CHROME_BIN || 'google-chrome';
execFileSync(chrome, ['--headless=new', '--no-sandbox', '--disable-gpu', '--hide-scrollbars',
  '--force-device-scale-factor=2', `--window-size=${pageWidth},${pageHeight}`,
  `--screenshot=${path.resolve(output)}`, pathToFileURL(htmlPath).href], { stdio: ['ignore', 'ignore', 'ignore'] });
console.log(JSON.stringify({ output: path.resolve(output), width: pageWidth, height: pageHeight }));
