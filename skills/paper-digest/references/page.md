# One-page summary

The summary comes straight from `kb.json` plus one drawing, `figures/idea.svg`: the new idea against the old (or the main picture of the paper), viewBox about 330 × 92, text at least 10.5 units, brand colours only. Colours: #101010 text, #593c1d, #7a5429 strong marks, #b18558, #d8b99c quiet marks, #ebd3be, #f5e0cf, #fbf3ea.

`build.py <folder> onepager` needs no other writing. The page is one A4-wide sheet as tall as its content needs (open height, 210 mm wide, one PDF page). To trim or override a key without touching kb, use `onepager.json` (`takeaway` in the reader's own words, `notes_link`, `sections`, `section_titles`, `max_words`).
If it overflows or is too long, shorten the content. Never shrink type.

## Required and optional parts
Required on top of the core: `figure_caption`, `reopen`, `figures/idea.svg`. Everything else is optional: **include a part only when the paper has it**, and leave it out otherwise. The page numbers and orders its sections itself. To reorder or drop sections, set `sections` in `onepager.json` (keys: `idea contributions terms math method data comparison lineage limits takeaway reopen`) and rename with `section_titles`.

- `method`: `rows:[{title, steps:[[label, detail, highlight?]]}], note`. One column per row: use two for before/after or two phases, one for a single pipeline.
- `data`, `side`: `title?, head, rows, where, note?`. Any tables that explain what was studied or measured (datasets, cohorts, benchmarks, an extra comparison).
- `comparisons`: a list of `{title, where, metrics:[...], ...}`.
  - `metrics`: the paper's own measures with units, for example `["F1 (%)", "Latency (ms)"]`. Any number, any names. Say "lower is better" in the metric name when it matters.
  - Flat table: `rows:[{method, values:[...], ours?, where?}]`.
  - Grouped by what makes results comparable: `basis_label` (for example "Pre-training", "Training data", "Hardware", "Setting"), `ours_basis`, `matched[]` (rows with exactly that basis, including baselines that win), `other[]` (different basis, shown as not like for like), each row also `basis`. `no_match_reason` if nothing matches. Never guess a label: write `n/r`.
  - `comparison_note` under the table. Write `n/r` for values that are not reported.
  - Old keys `top1, top5, pretrain, ours_pretrain` still work.
- `lineage`: `built_on:[{name, gave}]`, `most_cited:{source, date, items:[{name, count}]}` (1-5, descending), `related:[{name, relation, evidence, count?}]` (0-5; each opened and confirmed, URL in `evidence`). Citation counts need web access (OpenAlex: `works?filter=cites:<id>&sort=cited_by_count:desc`); without it leave `most_cited` and `related` out and say so, never fill them from memory.
