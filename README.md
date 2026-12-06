# PaperKit

Read a research paper once. Then summarise it, explain it from zero, work through its mathematics and implementation, make a poster, or turn it into a video. For reviews and surveys, draw a map of the field.

> **Note:** PaperKit is vibe-coded, so errors, problems and rough edges may occur. If you notice a bug or have an improvement to suggest, please head to the [issues section](https://github.com/haddagart/paperkit/issues).

## Contents
[Skills](#skills-required-and-optional) · [Survey maps](#survey-maps) · [Packages](#ready-made-packages) · [Requirements](#requirements) · [Install](#install) · [PDF export](#optional-direct-pdf-export) · [PaperFrame](#optional-paperframe-for-video) · [Signature](#set-your-signature) · [Check](#check-your-installation) · [Update and uninstall](#update-and-uninstall) · [Troubleshooting](#troubleshooting) · [Usage](#calling-a-skill)

## Skills: required and optional

| Skill | Required? | What it does | Needs | Gives |
|---|---|---|---|---|
| `paper-digest` | **Required** | Foundation: reads the paper once, makes the one-page summary. Holds the shared scripts and look | the paper | `kb.json`, summary PDF |
| `paper-setup` | Recommended | Checks the install, offers PaperFrame, sets your signature | `paper-video` for the PaperFrame check | a checked setup |
| `paper-primer` | Optional | Explains from zero | `paper-digest` | explanation PDF |
| `paper-math` | Optional | Works through the mathematics | `paper-digest` (primer helps) | maths PDF |
| `paper-code` | Optional | Explains the implementation from the paper alone | `paper-digest` (math helps) | code PDF |
| `paper-map` | Optional | Maps a review or survey paper | `paper-digest` (knowledge step) | landscape map PDF |
| `paper-poster` | Optional | 1 m × 1 m poster | `paper-digest`, including its summary step | poster PDF |
| `paper-video` | Optional | Prepares an animated video | `paper-digest` (primer advised) and PaperFrame to render | video, made by PaperFrame |

If in doubt, install all eight. A skill without `paper-digest` beside it does not work.

```mermaid
flowchart TD
  P[Paper PDF or link] --> D[paper-digest]
  D --> PO[paper-poster]
  D --> MP[paper-map]
  D --> PR[paper-primer]
  D --> M[paper-math]
  D --> C[paper-code]
  D --> V[paper-video] --> PF[PaperFrame]
  PR -.-> M
  M -.-> C
  PR -.-> V
  M -.-> V
  C -.-> V
```

## Survey maps

`paper-map` turns a review or survey paper into a landscape PDF that shows the scope of a field at a glance. Ask for it by name, for example: "Use paper-map on https://arxiv.org/abs/2012.11866".

The cover gives the survey's question and what is in or out of scope. The other pages are chosen from these types, depending on what the survey supports:

| Page type | What you see |
|---|---|
| `cards` | the things being compared, with strengths and weaknesses |
| `tree` | the authors' taxonomy |
| `grid` | which combinations the survey covers, and which it does not describe |
| `links` | directed connections, such as what is derived from what |
| `combos` | which things are used together, as a dot matrix |
| `sets` | a Venn diagram and an UpSet plot, counted by script from a table |
| `trend` | results and counts by year |
| `frontier` | open problems and reading routes |
| `recall` | the taxonomy with blanks, to fill from memory |

Every item and link carries a source from the paper. The script checks that a source is there, not that it supports the claim, so verify before citing. A blank cell means the survey does not describe it, not that the work does not exist, and a map covers one survey, not later work.

## Ready-made packages

A GitHub Actions workflow (`.github/workflows/build-plugins.yml`) builds installable packages on every change. Download them from the [latest build of main](https://github.com/haddagart/paperkit/releases/tag/latest-build) or from a [numbered release](https://github.com/haddagart/paperkit/releases).

| File | For | How to install |
|---|---|---|
| `paperkit-claude.plugin` | Claude (web, desktop) | Customize → Plugins → upload the file |
| `paperkit-chatgpt-plugin.zip` | ChatGPT, plugin upload | Plugins → upload a plugin archive (supported accounts) |
| `paperkit-skill.zip` | Claude or ChatGPT, as one skill | Skills → upload a skill |
| `paperkit-gemini-app.zip` | Gemini web app | Skills → upload |
| `darwin.paperkit.tar.gz`, `linux.paperkit.tar.gz`, `win32.paperkit.zip` | Gemini CLI | picked automatically from a numbered release by `gemini extensions install` |

Menu names can change, and availability depends on your plan and region. The packages are built and checked automatically, but uploading them to each app has not been tested. Video rendering still needs PaperFrame on your own computer. The Gemini app package leaves out the bundled fonts and the direct PDF export script, so pages there use the viewer's fonts and may wrap differently.

To build them yourself: `python3 tools/build.py --check` (output in `dist/`).

To publish a numbered release: set the same version in `package.json`, `gemini-extension.json` and `.claude-plugin/plugin.json`, add a section to `CHANGELOG.md`, run `python3 tools/build.py --check --render`, merge to `main`, then push a matching tag, for example `git tag v2.2.0 && git push origin v2.2.0`. The workflow checks that the tag equals the version, builds the packages and attaches them to a GitHub release.

## Same result in every agent

Layout is decided by the page itself, never by the agent: fonts (body, maths and code) are bundled, paper size is set by the page (one-pager: 210 mm wide, as tall as its content), long lists, tables and code are split across pages instead of cut, and nothing is hidden by `overflow`. `render.mjs` uses Playwright if it can find it and otherwise any installed Chrome, Chromium, Edge or Brave; both routes produce the same PDF and the same list of problems. Content is generic: the summary, poster and primer take whatever metrics the paper uses, and parts the paper does not have (equations, benchmarks, citation lineage) are left out. See `CHANGELOG.md`.

## Requirements

| Tool | Needed for | Required? |
|---|---|---|
| An AI agent that supports Agent Skills (Claude Code, Codex, Gemini CLI and others) | running the skills | **Required** |
| Python 3.8 or later | building every page | **Required** |
| Git | installing from GitHub | Required for most install routes |
| Node.js 18 or later | the PaperKit installer | Only for that route |
| Node.js 22.20 or later | the `skills` CLI (`npx skills`) | Only for that route |
| Playwright with Chromium | exporting PDFs from the command line | Optional |
| Poppler (`pdfinfo`, `pdftoppm`) | page checks and previews during PDF export | Optional |
| PaperFrame and its tools | rendering videos | Optional |

Check what you have:
```sh
python3 --version
node --version
git --version
```

## Install

Pick **one** route. Mixing routes in the same place gives you duplicate skills.

| Route | Best for | Scopes | Choose individual skills? |
|---|---|---|---|
| [A. PaperKit installer](#a-paperkit-installer) | most people; asks about PaperFrame | global, project, any folder | no, installs all |
| [B. `skills` CLI](#b-skills-cli) | many different agents | global, project | yes |
| [C. Claude Code plugin](#c-claude-code-plugin) | Claude Code users | user, project, local | no |
| [D. Gemini CLI extension](#d-gemini-cli-extension) | Gemini CLI users | user | no |
| [E. Manual copy](#e-manual-copy) | anything else | wherever you copy | yes |

Routes B and D follow those tools' documentation and have not yet been tested end to end with PaperKit. Windows is untested.

### A. PaperKit installer

Interactive: it asks where to install, for which agent, your signature, and whether to install PaperFrame (the default answer is no).
```sh
npx github:haddagart/paperkit
```

Or say everything on the command line:
```sh
# global: available in every project
npx github:haddagart/paperkit -g -a claude

# global, several agents
npx github:haddagart/paperkit -g -a claude,codex,gemini

# this project only (run inside the project folder)
npx github:haddagart/paperkit --project -a claude

# any folder you name
npx github:haddagart/paperkit --dir ~/my-agent/skills
```

Where the skills land:

| `-a` value | Global (`-g`) | Project (`--project`) |
|---|---|---|
| `claude` | `~/.claude/skills` | `.claude/skills` |
| `codex` | `~/.agents/skills` | `.agents/skills` |
| `gemini` | `~/.gemini/skills` | `.gemini/skills` |
| `agents` | `~/.agents/skills` | `.agents/skills` |
| `all` | all of the above | all of the above |

All options:

| Option | Effect |
|---|---|
| `-g`, `--global` / `--project` / `--dir <folder>` | where to install |
| `-a`, `--agent <list>` | `claude`, `codex`, `gemini`, `agents` or `all` |
| `--name "Your Name"` / `--mark logo.svg` | your signature and logo |
| `--with-paperframe` | also install PaperFrame, without asking |
| `--no-paperframe` | skip the PaperFrame question |
| `--force` | replace same-named skill folders this installer did not create |
| `--uninstall` | remove what this installer put in the chosen place |
| `-y`, `--yes` | no confirmation questions; never installs PaperFrame by itself |
| `-h`, `--help` | show help |

From a downloaded or cloned copy:
```sh
git clone https://github.com/haddagart/paperkit.git
cd paperkit
node bin/paperkit.mjs -g -a claude
```
For a `--project` install from a clone, run the command from your project folder using the full path to `bin/paperkit.mjs`.

### B. `skills` CLI

```sh
# everything, into the current project (you are asked which agents)
npx skills add haddagart/paperkit --skill '*'

# everything, global, for Claude Code
npx skills add haddagart/paperkit --skill '*' -g -a claude-code

# only the required skill plus the ones you want
npx skills add haddagart/paperkit --skill paper-digest paper-primer paper-map

# see what is available without installing
npx skills add haddagart/paperkit --list
```
Always include `paper-digest`. This route does not ask about PaperFrame: run `paper-setup` afterwards.

### C. Claude Code plugin

Inside Claude Code:
```
/plugin marketplace add haddagart/paperkit
/plugin install paperkit@haddag-paperkit
```
Or from your shell, choosing a scope:
```sh
claude plugin marketplace add haddagart/paperkit
claude plugin install paperkit@haddag-paperkit --scope user      # all your projects
claude plugin install paperkit@haddag-paperkit --scope project   # shared with this project
claude plugin install paperkit@haddag-paperkit --scope local     # only you, only this project
```
Then run `/reload-plugins` or start a new session, and run `/paperkit:paper-setup`.

### D. Gemini CLI extension

```sh
gemini extensions install https://github.com/haddagart/paperkit
```
Start a new session, then ask for `paper-setup`.

### E. Manual copy

```sh
git clone https://github.com/haddagart/paperkit.git
mkdir -p ~/.claude/skills            # or your agent's skills folder

# everything
cp -R paperkit/skills/paper-* ~/.claude/skills/

# or the required skill plus your picks
cp -R paperkit/skills/paper-digest paperkit/skills/paper-map ~/.claude/skills/
```
Keep the folders side by side and keep their names. If your agent does not discover skills, keep the clone and tell the agent: "Read `skills/<name>/SKILL.md` and follow it for this paper." For plain chats, see [CHAT.md](CHAT.md).

## Optional: direct PDF export

Without this step, each build produces a `page.html` that you open in a browser and print to PDF.

To export PDFs from the command line, put Playwright in a small tools folder:
```sh
mkdir -p ~/.paperkit-tools
cd ~/.paperkit-tools
npm init -y
npm i -D playwright
npx playwright install chromium     # on Linux: npx playwright install --with-deps chromium
```
Tell PaperKit where it is (add the line to `~/.zshrc` or `~/.bashrc` to keep it):
```sh
export PLAYWRIGHT_FROM="$HOME/.paperkit-tools/package.json"
```
For page checks and previews, also install Poppler:
```sh
brew install poppler                # macOS
sudo apt install poppler-utils      # Debian, Ubuntu
```

## Optional: PaperFrame (for video)

[PaperFrame](https://github.com/Marcelfedz/paperframe) is a separate MIT project by its own author. PaperKit prepares the material; PaperFrame renders the video. Every other skill works without it.

**Needs:** macOS or Linux, Git, Node.js 20 or later, Python 3.10 or later, FFmpeg, Poppler and curl. Its installer downloads packages, a Chromium browser and a voice model of about 350 MB.

1. Install the system tools.
```sh
brew install git node python ffmpeg poppler                      # macOS
sudo apt install git nodejs npm python3 python3-venv ffmpeg poppler-utils curl   # Debian, Ubuntu
```
   Distribution packages of Node.js can be older than 20; check with `node --version`.

2. Install PaperFrame in one of these ways:
   - during route A: answer `y` to the question, or add `--with-paperframe`;
   - after any route: ask your agent to run `paper-setup`, which shows the plan and asks first;
   - by hand, after reading its [install script](https://github.com/Marcelfedz/paperframe/blob/main/install.sh):
```sh
git clone https://github.com/Marcelfedz/paperframe.git ~/paperframe
cd ~/paperframe
./install.sh
```

3. Check it:
```sh
~/paperframe/bin/paperframe doctor
```

PaperKit looks in `~/paperframe`. If you installed it elsewhere, set `PAPERFRAME_HOME` to that folder. PaperFrame's video command runs in Claude Code; with other agents, follow its `docs/playbook.md`.

**Cost:** PaperFrame measured a full video at about 2.3M tokens. Start with its lite mode, which is expected to cost much less but has not been measured.

## Set your signature

Without a signature, pages read "Made with PaperKit by Abdelkader Haddag". To use your own, either pass `--name "Your Name" --mark logo.svg` to the installer, ask your agent to run `paper-setup`, or create the file yourself:

```json
{ "name": "Your Name", "mark": "logo.svg" }
```
Save it as `~/.config/paperkit/brand.json` (all projects) or `.paperkit/brand.json` (one project). `mark` is optional and must be an `.svg` file, with its path relative to that JSON file. `PAPERKIT_BRAND` can point to a file elsewhere.

## Check your installation

1. Start a new agent session and run `paper-setup`.
2. Optionally build the bundled example without using any AI tokens (adjust the first path to your skills folder):
```sh
SKILLS=~/.claude/skills
cp -R "$SKILLS/paper-digest/examples/videomae" /tmp/paperkit-test
python3 "$SKILLS/paper-digest/scripts/build.py" /tmp/paperkit-test onepager
```
Open `/tmp/paperkit-test/out/onepager/page.html` in a browser. With PDF export set up:
```sh
node "$SKILLS/paper-digest/scripts/render.mjs" /tmp/paperkit-test onepager
```
The survey map has its own example, with invented content:
```sh
cp -R "$SKILLS/paper-digest/examples/survey-map" /tmp/paperkit-map-test
python3 "$SKILLS/paper-digest/scripts/build.py" /tmp/paperkit-map-test map
```

## Update and uninstall

| Route | Update | Uninstall |
|---|---|---|
| A | run the same install command again | the same command with `--uninstall`, e.g. `npx github:haddagart/paperkit -g -a claude --uninstall` |
| B | `npx skills update` (add `-g` for global) | `npx skills remove haddagart/paperkit` (add `-g` for global) |
| C | `claude plugin marketplace update haddag-paperkit`, then `claude plugin update paperkit@haddag-paperkit` | `claude plugin uninstall paperkit@haddag-paperkit` (with the `--scope` you used) |
| D | `gemini extensions update paperkit` | `gemini extensions uninstall paperkit` |
| E | `git pull`, then copy again | delete the `paper-*` folders you copied |

Uninstalling leaves your signature file and PaperFrame in place.

## Troubleshooting

| Problem | What to do |
|---|---|
| "these exist and were not installed by this installer" | You have same-named folders from another source. Check them, then rerun with `--force` to replace them |
| "say where" or "say which agent" | There is no interactive terminal: pass `-g`, `--project` or `--dir`, and `-a` |
| A skill says `paper-digest` is missing | Install `paper-digest` into the same skills folder |
| The agent does not list the skills | Start a new session; check the folder in the table under route A |
| "No Playwright and no Chrome ... found" | Install Chrome, Chromium, Edge or Brave, or set `PAPERKIT_CHROME` to its program, or set `PLAYWRIGHT_FROM` as above; or open `page.html` and print it |
| The one-pager prints on several pages | Export with `render.mjs` (it measures the page and bakes the paper size into `page.html`). When printing by hand, choose the paper size "from the page" and margins "None", and let the page finish loading first |
| PaperFrame reports missing tools | Run `~/paperframe/bin/paperframe doctor` and follow its fixes |

## Calling a skill
- Claude Code plugin: `/paperkit:paper-digest`. Installed as plain skills: `/paper-digest`.
- Codex: `$paper-digest`.
- Other agents: name the skill in your request. Plain chats: see [CHAT.md](CHAT.md).

A good first run: `paper-digest` on a paper, then `paper-primer`, `paper-math` or `paper-code` as you need them. For a review or survey, run `paper-map`. Outputs are AI-drafted and unofficial: verify before citing.

## Rights
No license is granted yet; see [NOTICE.md](NOTICE.md).
