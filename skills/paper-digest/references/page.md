# One-page summary

The summary comes straight from `kb.json` (with the extra keys below) plus one drawing, `figures/idea.svg`: the new idea against the old, viewBox about 330 × 92, text at least 10.5 units, brand colours only.

Brand colours: #101010 text, #593c1d, #7a5429 strong marks, #b18558, #d8b99c quiet marks, #ebd3be, #f5e0cf, #fbf3ea.

`build.py <folder> onepager` (≤ 750 words, 210 mm wide) needs no other writing. To trim or override a key without touching kb, put it in `onepager.json` (a `takeaway` in the reader's own words and `notes_link` go there too).
If it overflows, shorten the content. Never shrink type.

## Extra keys to add to kb.json
`figure_caption`, `method` (`rows:[{title, steps:[[label, detail, highlight?]]}], note`), `data` and `side` (`title?, head, rows, where, note`), `comparisons` (`title, where, ours_pretrain, matched[], other[], no_match_reason?`; rows `method, pretrain, top1, top5, ours, where?`), `comparison_note`, `lineage` (`built_on:[{name, gave}]`, `most_cited:{source, date, items:[{name, count}]}`, `related:[{name, relation, evidence, count?}]`), `reopen`.

- Comparisons: `matched` holds only rows with exactly the paper's pre-training or extra-data label, including baselines that win. Never guess a label ("n/r").
- Table captions may use settings that differ from the default recipe; read them before calling anything inconsistent.
- Lineage: most cited from OpenAlex (`works?filter=cites:<id>&sort=cited_by_count:desc`), exactly 3 with date. Follow-ups: exactly 3, each opened and confirmed, URL in `evidence`. If you have no web access, say so and skip summary/poster rather than fill from memory.
- Metrics other than top-1/top-5: the two score columns are fixed, so say so and use paper-primer instead.
