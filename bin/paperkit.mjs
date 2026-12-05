#!/usr/bin/env node
// PaperKit installer. No dependencies.
import fs from 'node:fs';
import os from 'node:os';
import path from 'node:path';
import readline from 'node:readline/promises';
import { spawnSync } from 'node:child_process';
import { fileURLToPath } from 'node:url';

const ROOT = path.resolve(path.dirname(fileURLToPath(import.meta.url)), '..');
const SKILLS = fs.readdirSync(path.join(ROOT, 'skills')).filter((n) => fs.existsSync(path.join(ROOT, 'skills', n, 'SKILL.md'))).sort();
const MARKER = '.paperkit-install';
// [global folder under home, project folder]
const AGENTS = { claude: ['.claude/skills', '.claude/skills'], codex: ['.agents/skills', '.agents/skills'], gemini: ['.gemini/skills', '.gemini/skills'], agents: ['.agents/skills', '.agents/skills'] };

const HELP = `PaperKit installer

  paperkit                          asks where to install (in a terminal)
  paperkit -g -a claude,codex       global (your user account)
  paperkit --project -a claude      this project (current folder)
  paperkit --dir <folder>           any folder you name

  -a, --agent <list>   ${Object.keys(AGENTS).join(', ')} (agents = the shared .agents/skills folder), or all
  --name <text>        signature on your documents      --mark <file.svg>  your logo
  --with-paperframe    also install PaperFrame (third-party code, large download)
  --no-paperframe      do not ask about PaperFrame
  --force              replace same-named folders PaperKit did not create
  --uninstall          remove what PaperKit installed in the chosen place
  -y, --yes            no confirmation questions (never installs PaperFrame by itself)`;

const die = (m) => { console.error(`paperkit: ${m}`); process.exit(1); };
const o = {};
const argv = process.argv.slice(2);
while (argv.length) {
  const k = argv.shift();
  const val = () => { const v = argv.shift(); if (v === undefined || v.startsWith('-')) die(`${k} needs a value`); return v; };
  if (k === 'add' || k === 'install') continue;
  else if (k === '-h' || k === '--help') { console.log(HELP); process.exit(0); }
  else if (k === '-g' || k === '--global') o.scope = 'global';
  else if (k === '--project') o.scope = 'project';
  else if (k === '--dir') o.dir = val();
  else if (k === '-a' || k === '--agent') o.agents = val();
  else if (k === '--name') o.name = val();
  else if (k === '--mark') o.mark = val();
  else if (k === '--with-paperframe') o.pf = true;
  else if (k === '--no-paperframe') o.pf = false;
  else if (k === '--force') o.force = true;
  else if (k === '--uninstall' || k === 'uninstall') o.uninstall = true;
  else if (k === '-y' || k === '--yes') o.yes = true;
  else die(`unknown option ${k} (see --help)`);
}
if (o.dir && o.scope) die('use --dir or a scope, not both');

const tty = process.stdin.isTTY && process.stdout.isTTY && !o.yes;
const rl = tty ? readline.createInterface({ input: process.stdin, output: process.stdout }) : null;
const ask = async (q, d = '') => (rl ? (await rl.question(q)).trim() || d : d);

if (!o.dir && !o.scope) {
  if (!rl) die('say where: -g, --project or --dir <folder>');
  const c = await ask('Install where? 1) global  2) this project  3) a folder  [1]: ', '1');
  if (c === '1') o.scope = 'global'; else if (c === '2') o.scope = 'project';
  else if (c === '3') o.dir = (await ask('Folder: ')) || die('no folder given'); else die('choose 1, 2 or 3');
}
let targets;
if (o.dir) targets = [path.resolve(o.dir.replace(/^~(?=$|\/)/, os.homedir()))];
else {
  if (!o.agents) {
    if (!rl) die('say which agent: -a claude,codex,gemini,agents or all');
    o.agents = await ask(`Which agents? ${Object.keys(AGENTS).join(', ')} or all [claude]: `, 'claude');
  }
  const names = o.agents === 'all' ? Object.keys(AGENTS) : o.agents.split(',').map((s) => s.trim()).filter(Boolean);
  for (const n of names) if (!Object.hasOwn(AGENTS, n)) die(`unknown agent "${n}". For other agents use --dir, or: npx skills add`);
  const base = o.scope === 'global' ? os.homedir() : process.cwd();
  targets = [...new Set(names.map((n) => path.join(base, AGENTS[n][o.scope === 'global' ? 0 : 1])))];
}

const exists = (p) => { try { fs.lstatSync(p); return true; } catch { return false; } };
const ours = (p) => !fs.lstatSync(p).isSymbolicLink() && fs.existsSync(path.join(p, MARKER));

if (o.uninstall) {
  const found = targets.flatMap((t) => SKILLS.map((s) => path.join(t, s))).filter((p) => exists(p) && ours(p));
  if (!found.length) { console.log('nothing installed by PaperKit there'); process.exit(0); }
  console.log(found.join('\n'));
  if (rl && !/^y/i.test(await ask('Remove these folders? [y/N]: ', 'n'))) process.exit(0);
  for (const p of found) fs.rmSync(p, { recursive: true, force: true });
  console.log(`removed ${found.length} folders`); rl?.close(); process.exit(0);
}

const clashes = targets.flatMap((t) => SKILLS.map((s) => path.join(t, s))).filter((p) => exists(p) && !ours(p));
if (clashes.length && !o.force) die(`these exist and were not installed by this installer (use --force to replace):\n  ${clashes.join('\n  ')}`);
console.log(`\nSkills: ${SKILLS.join(', ')}\nInto:\n  ${targets.join('\n  ')}`);
if (rl && !/^y/i.test(await ask('Continue? [Y/n]: ', 'y'))) process.exit(0);

for (const t of targets) {
  for (const s of SKILLS) {
    const dest = path.join(t, s);
    fs.rmSync(dest, { recursive: true, force: true });
    fs.cpSync(path.join(ROOT, 'skills', s), dest, { recursive: true, filter: (f) => !['__pycache__', 'out'].includes(path.basename(f)) });
    fs.writeFileSync(path.join(dest, MARKER), 'paperkit\n');
  }
}
console.log('PaperKit installed.');

// signature
const cfgDir = o.scope === 'project' ? path.join(process.cwd(), '.paperkit') : path.join(os.homedir(), '.config', 'paperkit');
const cfg = path.join(cfgDir, 'brand.json');
let name = o.name;
if (!name && rl && !o.dir && !fs.existsSync(cfg)) name = await ask('\nName to sign your documents (Enter to skip): ');
if (o.mark && !name) die('--mark needs --name');
if (name) {
  fs.mkdirSync(cfgDir, { recursive: true });
  const data = { name };
  if (o.mark) {
    if (!o.mark.endsWith('.svg') || !fs.existsSync(o.mark)) die('--mark must be an existing .svg file');
    fs.copyFileSync(o.mark, path.join(cfgDir, 'mark.svg')); data.mark = 'mark.svg';
  }
  fs.writeFileSync(cfg, `${JSON.stringify(data, null, 2)}\n`);
  console.log(`signature saved: ${cfg}`);
}

// PaperFrame
const script = path.join(ROOT, 'skills', 'paper-video', 'scripts', 'paperframe.py');
const py = ['python3', 'python'].find((c) => spawnSync(c, ['-c', 'import sys; sys.exit(sys.version_info < (3, 8))']).status === 0);
const frame = (...a) => spawnSync(py, ['-B', script, ...a], { stdio: 'inherit' }).status;
if (!py) console.log('\nPython 3 was not found. PaperKit needs it; PaperFrame was not checked.');
else {
  console.log('');
  if (frame('check') !== 0) {
    let go = o.pf === true;
    if (o.pf === undefined && rl) { console.log('Only needed to render videos.\n'); frame('plan'); go = /^y(es)?$/i.test(await ask('\nInstall PaperFrame now? [y/N]: ', 'n')); }
    if (go) { rl?.pause(); if (frame('install', '--yes') !== 0) console.log('PaperFrame setup did not finish. PaperKit itself is installed.'); }
    else console.log('PaperFrame skipped. Later: ask your agent to run paper-setup, or rerun with --with-paperframe.');
  }
}
rl?.close();
console.log('\nStart a new agent session, then call paper-digest on a paper.');
