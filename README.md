# paperkit

Read a research paper once. Then summarise it, explain it from zero, work through its mathematics and implementation, make a poster, or turn it into a video.

## Install

| Way | Command |
|---|---|
| Any agent, standard `skills` CLI | `npx skills add haddagart/paperkit --skill '*'` (add `-g` for global, `-a <agent>` to pick) |
| paperkit installer (asks about PaperFrame) | `npx github:haddagart/paperkit` |
| Claude Code plugin | `/plugin marketplace add haddagart/paperkit` then `/plugin install paperkit@haddag-paperkit` (or `claude plugin install paperkit@haddag-paperkit --scope user\|project\|local`) |
| Gemini CLI extension | `gemini extensions install https://github.com/haddagart/paperkit` |
| From a download | `node bin/paperkit.mjs` |

Install **all** the skills: they share the scripts in `paper-digest`.

### Where it goes
```sh
npx github:haddagart/paperkit -g -a claude,codex        # global
npx github:haddagart/paperkit --project -a claude       # current project
npx github:haddagart/paperkit --dir ~/my-agent/skills   # any folder
npx github:haddagart/paperkit -g -a claude --uninstall
```

### PaperFrame (video only)
The paperkit installer checks for it and asks before installing. The other install ways cannot ask during installation, so run **paper-setup** once afterwards (the video skill also checks). It is third-party code with a large download; macOS or Linux, git, Node 20+, Python 3.10+, ffmpeg, poppler. Its video command runs in Claude Code; other agents follow its `docs/playbook.md`.

### Your signature
`--name "Your Name" --mark logo.svg`, or run paper-setup. Without it, pages read "Made with paperkit by Abdelkader Haddag".

## Skills
| Skill | Role | Needs | Gives |
|---|---|---|---|
| paper-digest | foundation: read once, one-page summary | the paper | kb.json, summary PDF |
| paper-poster | 1 m × 1 m poster | digest (A+B) | poster PDF |
| paper-primer | explain from zero | digest | explanation PDF |
| paper-math | mathematics, worked | digest (primer optional) | maths PDF |
| paper-code | implementation, zero-shot | digest (math optional) | code PDF |
| paper-video | animated video via PaperFrame | digest (primer advised) | video (made by PaperFrame) |

```mermaid
flowchart TD
  P[Paper PDF or link] --> D[paper-digest]
  D --> PO[paper-poster]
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

`paper-setup` checks the install, PaperFrame and your signature.

## Examples
```sh
npx skills add haddagart/paperkit --skill '*' -g -a claude-code
```

## Calling a skill
- Claude Code plugin: `/paperkit:paper-digest`. Installed as plain skills: `/paper-digest`.
- Codex: `$paper-digest`.
- Other agents: name the skill in your request. Plain chats: see CHAT.md.

## Needs
Python 3. Optional: Node with Playwright for direct PDF export (otherwise print the HTML page).

## Rights
No license is granted yet; see NOTICE.md.
