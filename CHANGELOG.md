# Changelog

## 2.2.0

Fixes for layout, generality and consistency across agents.

### Fixed
- **Content cropped in the wrong places.** Pages no longer hide overflow. A block taller than a page (long list, table or code) is split at rows, items or lines, a table keeps its header on the next page, and anything that still does not fit is reported instead of silently cut. The poster measures its sections and cuts them into three columns so the tallest column is as short as possible.
- **One-pager printing on more than one page.** The page height is now measured in millimetres, set before the first paint and again after fonts load, written into `page.html` by `render.mjs`, and `html`/`body` are forced to auto height in print. It is one PDF page, 210 mm wide, as tall as its content.
- **Different layouts on different machines.** The body font named in the CSS was missing from the package, so every computer fell back to a different font. Body, maths and code fonts are now bundled as subsets (`tools/make_fonts.py`), with no system-font fallbacks.
- Layout is recomputed on load, on fonts ready and before printing, so exporting too early no longer gives a half-laid-out page.

### Changed
- **No forced metrics.** Comparisons take any `metrics` and any `basis_label` (pre-training, training data, hardware, ...), flat or grouped. The old `top1`, `top5`, `pretrain`, `ours_pretrain` keys still work.
- **Optional parts.** Method, data, comparisons, lineage and maths are included only when the paper has them; sections can be reordered or renamed in `onepager.json`. The poster follows. Count limits were relaxed (terms 3-10, modules from 2, primer results may be a table or left out).
- Skill instructions teach reading as a researcher (paper type, claims against evidence, the paper's own evaluation) and explaining to fit the paper.
- `render.mjs` works without Playwright, using any installed Chrome, Chromium, Edge or Brave, and gives the same PDF.
- `tools/build.py --render` exports the example pages in CI and fails on any layout problem.

### Notes
- The Gemini app package has no fonts (upload limits), so pages there use the viewer's fonts.
- Page sizes of existing one-pagers can change slightly because the font changed.

## 2.1.0
Added the paper-map skill for reviews and surveys.
