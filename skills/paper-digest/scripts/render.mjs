#!/usr/bin/env node
// render.mjs <paper folder> <mode> [--name "Author Year - Title.pdf"]
// Makes the PDF from out/<mode>/page.html and reports the page's own checks. The page decides its size and layout (page.js),
// so every route below gives the same PDF: Playwright if it can be found, otherwise any installed Chrome, Chromium, Edge or Brave.
import { createRequire } from 'node:module';
import { execFileSync, spawnSync } from 'node:child_process';
import { existsSync, readdirSync, readFileSync, statSync, unlinkSync, writeFileSync } from 'node:fs';
import path from 'node:path';
import { pathToFileURL } from 'node:url';

const [folder, mode, flag, name] = process.argv.slice(2);
const die = m => { console.error('FAIL ' + m); process.exit(1); };
if (!folder || !['onepager', 'explain', 'poster', 'math', 'code', 'map'].includes(mode) || (flag && (flag !== '--name' || !name))) die('usage: render.mjs <folder> <onepager|explain|poster|math|code|map> [--name file.pdf]');
const out = path.resolve(folder, 'out', mode), html = path.join(out, 'page.html');
if (!existsSync(html)) die('run build.py first');
const pdf = path.join(out, path.basename(name || `${mode}.pdf`));
const url = pathToFileURL(html).href;
for (const f of readdirSync(out)) if (/^preview.*\.png$/.test(f)) unlinkSync(path.join(out, f));

// ---- find a browser: Playwright first, then a Chrome-family browser on this computer ----
let chromium;
for (const base of process.env.PAPERKIT_NO_PLAYWRIGHT ? [] : [process.env.PLAYWRIGHT_FROM, import.meta.url, path.resolve('package.json')].filter(Boolean)) {
  try { chromium = createRequire(base)('playwright').chromium; break; } catch { /* try the next place */ }
}
const exe = () => {
  const home = process.env.HOME || process.env.USERPROFILE || '';
  const names = ['google-chrome', 'google-chrome-stable', 'chromium', 'chromium-browser', 'chrome', 'microsoft-edge', 'microsoft-edge-stable', 'brave-browser'];
  const fixed = [process.env.PAPERKIT_CHROME, process.env.CHROME_PATH,
    '/Applications/Google Chrome.app/Contents/MacOS/Google Chrome', '/Applications/Chromium.app/Contents/MacOS/Chromium',
    '/Applications/Microsoft Edge.app/Contents/MacOS/Microsoft Edge', '/Applications/Brave Browser.app/Contents/MacOS/Brave Browser',
    ...['PROGRAMFILES', 'PROGRAMFILES(X86)', 'LOCALAPPDATA'].flatMap(v => process.env[v] ? [`${process.env[v]}\\Google\\Chrome\\Application\\chrome.exe`, `${process.env[v]}\\Microsoft\\Edge\\Application\\msedge.exe`] : []),
    `${home}/.cache/puppeteer/chrome`];
  for (const f of fixed) if (f && existsSync(f) && statSync(f).isFile()) return f;
  for (const dir of (process.env.PATH || '').split(path.delimiter)) for (const n of names) for (const ext of ['', '.exe']) { const f = path.join(dir, n + ext); if (existsSync(f) && statSync(f).isFile()) return f; }
  return null;
};

const decode = s => s.replace(/&quot;/g, '"').replace(/&#39;/g, "'").replace(/&lt;/g, '<').replace(/&gt;/g, '>').replace(/&amp;/g, '&');
let result, route;
if (chromium) {
  route = 'playwright';
  const browser = await chromium.launch();
  const page = await browser.newPage({ viewport: { width: 1280, height: 1100 } });
  await page.emulateMedia({ media: 'print' });
  const blocked = [];
  await page.route(/^https?:/, r => { blocked.push(r.request().url()); r.abort(); });
  await page.goto(url);
  await page.waitForFunction(() => document.body.dataset.pkReady === '1', null, { timeout: 30000 });
  result = await page.evaluate(() => JSON.parse(document.body.dataset.pkResult));
  await page.pdf({ path: pdf, preferCSSPageSize: true, printBackground: true, tagged: true });
  await browser.close();
  for (const u of blocked) result.problems.push('remote resource blocked: ' + u);
} else {
  const chrome = exe();
  if (!chrome) die('No Playwright and no Chrome, Chromium, Edge or Brave found. Open page.html in a browser and print it (paper size and margins: from the page), or set PAPERKIT_CHROME to a browser program.');
  route = 'chrome-cli';
  const common = ['--headless=new', '--disable-gpu', '--hide-scrollbars', '--no-first-run', '--allow-file-access-from-files', '--virtual-time-budget=20000', ...(process.getuid?.() === 0 ? ['--no-sandbox'] : [])];
  const dump = spawnSync(chrome, [...common, '--dump-dom', url], { encoding: 'utf8', maxBuffer: 1 << 29 });
  const m = /data-pk-result="([^"]*)"/.exec(dump.stdout || '');
  if (!m || !/data-pk-ready="1"/.test(dump.stdout)) die('the page did not finish its layout in ' + path.basename(chrome) + (dump.stderr ? ': ' + dump.stderr.split('\n').slice(0, 3).join(' | ') : ''));
  result = JSON.parse(decode(m[1]));
  const run = spawnSync(chrome, [...common, '--no-pdf-header-footer', `--print-to-pdf=${pdf}`, url], { encoding: 'utf8' });
  if (!existsSync(pdf)) die('the browser made no PDF' + (run.stderr ? ': ' + run.stderr.split('\n').slice(0, 3).join(' | ') : ''));
}
const { problems, info } = result;
info.route = route;

// ---- bake the measured page size into page.html, so a printer that skips scripts still gets the right paper ----
if (info.size) {
  const tag = `<style id="pk-size">@page{size:${info.size};margin:0}</style>`;
  let text = readFileSync(html, 'utf8');
  text = /<style id="pk-size">.*?<\/style>/.test(text) ? text.replace(/<style id="pk-size">.*?<\/style>/, tag) : text.replace('</head>', tag + '</head>');
  writeFileSync(html, text);
}

// ---- check the PDF itself ----
const countPages = () => {
  try { return +/Pages:\s+(\d+)/.exec(execFileSync('pdfinfo', [pdf]).toString())[1]; }
  catch { return (readFileSync(pdf).toString('latin1').match(/\/Type\s*\/Page[^s]/g) || []).length || null; }
};
const pages = countPages();
if (info.pages && pages && pages !== info.pages) problems.push(`PDF has ${pages} pages, expected ${info.pages}`);
try { execFileSync('pdftoppm', [...(mode === 'poster' ? ['-scale-to', '2000'] : ['-r', '70']), '-png', pdf, path.join(out, 'preview')]); }
catch { info.note = 'pdftoppm unavailable; no previews'; }
const mb = statSync(pdf).size / 1e6;
if (mb > 4) problems.push(`PDF is ${mb.toFixed(1)} MB; the limit is 4`);
console.log(pdf, JSON.stringify({ ...info, pdfpages: pages ?? undefined, mb: +mb.toFixed(1) }), `${problems.length} problems`);
for (const p of problems) console.log(' -', p);
process.exit(problems.length ? 1 : 0);
