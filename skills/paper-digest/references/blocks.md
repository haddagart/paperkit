# Calculations and tables (primer, math, code)

**Examples** are `{title?, setup?, calc?, tables?, figure?, caption?}` with at least a calc or a table.
- `calc`: `{title, kind: paper|ours|toy, question, lines: [{id, label, expr, dp, unit?, expect?}], so_what, source?}`. Expressions use numbers, fact ids, earlier line ids, `+ - * / **`, `sqrt()`, `round()`. Line ids are unique across the file.
- `tables`: `{title?, head?, rows, mark?: ["row,col"], grid?, note?}`. A cell `"=lineid"` prints that checked result: use it instead of retyping numbers.
- `kind: paper` needs `source`. Brand colours for drawings: #101010 text, #593c1d, #7a5429, #b18558, #d8b99c, #ebd3be, #f5e0cf, #fbf3ea. SVG viewBox width 480, text ≥ 10.5, a caption each; draw anew.
