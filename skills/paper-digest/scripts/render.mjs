#!/usr/bin/env node
// render.mjs <paper folder> <mode> [--name "Author Year - Title.pdf"]   Optional: makes the PDF and previews with Playwright.
import { createRequire } from 'node:module';
import { execFileSync } from 'node:child_process';
import { existsSync, readdirSync, statSync, unlinkSync } from 'node:fs';
import path from 'node:path';
import { pathToFileURL } from 'node:url';

const [folder, mode, flag, name] = process.argv.slice(2);
const die = m => { console.error('FAIL ' + m); process.exit(1); };
if (!folder || !['onepager', 'explain', 'poster', 'math', 'code', 'map'].includes(mode) || (flag && (flag !== '--name' || !name))) die('usage: render.mjs <folder> <onepager|explain|poster|math|code|map> [--name file.pdf]');
const out = path.resolve(folder, 'out', mode), html = path.join(out, 'page.html');
if (!existsSync(html)) die('run build.py first');
let chromium;
try { chromium = createRequire(process.env.PLAYWRIGHT_FROM || import.meta.url)('playwright').chromium; }
catch {
  try { chromium = createRequire(path.resolve('package.json'))('playwright').chromium; } catch { die('Playwright not found. Open page.html in a browser and print it, or set PLAYWRIGHT_FROM to a package.json that can require it.'); }
}
for (const f of readdirSync(out)) if (/^preview.*\.png$/.test(f)) unlinkSync(path.join(out, f));
const browser = await chromium.launch();
const page = await browser.newPage({ viewport: mode === 'poster' ? { width: 3778, height: 3778 } : { width: 1280, height: 1100 } });
await page.emulateMedia({ media: 'print' });
const blocked = [];
await page.route(/^https?:/, r => { blocked.push(r.request().url()); r.abort(); });
await page.goto(pathToFileURL(html).href);
await page.waitForFunction(() => window.__result, null, { timeout: 30000 });
const { problems, info } = await page.evaluate(() => window.__result);
const pdf = path.join(out, path.basename(name || `${mode}.pdf`));
await page.pdf({ path: pdf, preferCSSPageSize: true, printBackground: true, tagged: true });
await browser.close();
for (const u of blocked) problems.push('remote resource blocked: ' + u);
try {
  const pages = +/Pages:\s+(\d+)/.exec(execFileSync('pdfinfo', [pdf]).toString())[1];
  if (info.pages && pages !== info.pages) problems.push(`PDF has ${pages} pages, expected ${info.pages}`);
  execFileSync('pdftoppm', [...(mode === 'poster' ? ['-scale-to', '2000'] : ['-r', '70']), '-png', pdf, path.join(out, 'preview')]);
} catch (e) { info.note = 'pdfinfo/pdftoppm unavailable; no page check or previews'; }
const mb = statSync(pdf).size / 1e6;
if (mb > 4) problems.push(`PDF is ${mb.toFixed(1)} MB; the limit is 4`);
console.log(pdf, JSON.stringify({ ...info, mb: +mb.toFixed(1) }), `${problems.length} problems`);
for (const p of problems) console.log(' -', p);
process.exit(problems.length ? 1 : 0);
