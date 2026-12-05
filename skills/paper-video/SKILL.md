---
name: paper-video
description: Makes a narrated, animated explanation video of a paper by handing paperkit's knowledge, explanation style and branding to PaperFrame, which renders it. Use for a video, animation or watchable explanation of a paper. Part of paperkit; needs PaperFrame installed to render.
---

# Paper video (through PaperFrame)

paperkit prepares; PaperFrame (github.com/Marcelfedz/paperframe, separate project) produces.

## Needs
`../paper-digest` (shared scripts). If that folder is missing, ask the user to install the whole of paperkit, and stop.

- `<folder>/kb.json`. Missing: run paper-digest step A.
- Strongly recommended: `explain.json` (paper-primer). It gives the analogy, steps and checked numbers. If absent, say so and offer it first. `math.json` and `code.json` are used when present.
- PaperFrame installed. Check first: `python3 <this folder>/scripts/paperframe.py check`. If missing, run `paperframe.py install` (shows the plan only), show it and ask whether to install. Add `--yes` only after a clear yes. If declined, still do step 1 and stop there.

## Steps
1. `python3 <this folder>/scripts/handover.py <folder>` (lite; add `--full` only if asked).
2. Tell the user the cost before anything runs: a full video was measured by PaperFrame at about 2.3M tokens; lite is unmeasured and expected well under half. Wait for a yes.
3. Check: `<paperframe>/bin/paperframe doctor`. Then `bin/paperframe new <slug> <pdf url or local PDF path>`.
4. `python3 <this folder>/scripts/handover.py <folder> --install <paperframe>`.
5. The user opens Claude Code in the PaperFrame folder and sends (types or pastes; its command is user-invoked only) the text of `out/video/handover/request.md` (fill in the paper URL; for a local PDF give its path). In another agent: follow PaperFrame's `docs/playbook.md` with that same request.
6. Review the stills before rendering: brand background, no texture, signature present, text readable, one recurring object, facts match the paper. Send precise fixes.

## Always
- Do not read PaperFrame's engine or this script. Never edit PaperFrame's `engine/`.
- PaperFrame decides page rights from the licence; keep real pages off public videos unless allowed. Paywalled PDF: treat as not allowed.
- Never upload or publish.
- Labels stay in PaperFrame's TeX type; the brand covers colours, background, signature, voice of explanation.
