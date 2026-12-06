# PaperKit for any agent
Skills are in `skills/`, one folder each, in the open Agent Skills layout. `paper-digest` is the foundation and holds the shared scripts and look, so install all folders side by side (never one alone). If your agent does not discover skills, say: "Read skills/<name>/SKILL.md and follow it for this paper."

Build and export identically in every agent: `python3 skills/paper-digest/scripts/build.py <folder> <mode>`, then `node skills/paper-digest/scripts/render.mjs <folder> <mode>` (Playwright or any installed Chrome-family browser). Never set paper size, fonts or CSS yourself.
