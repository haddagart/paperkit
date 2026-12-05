# Read once → kb.json

Cheapest route first: extracted text (`pdftotext -layout paper.pdf -`, or your reading tool with targeted questions). Open page images only for equations and the main tables. Read abstract, introduction, method, main tables, ablations, limitations.

Shape: see `<core>/examples/videomae/kb.json` (read only the keys you are unsure of). Then run `kb.py check <folder>`.

| Key | Content | Limit |
|---|---|---|
| `meta` | `title, short, byline, date, source` (byline: authors · venue · id · type · code link) | |
| `facts` | `id: {value, where}` for numbers used in teaching or arithmetic. Descriptive ids (`hours_ours`) | ~30 |
| `bottomline`, `problem` | what they did and what came of it; the gap | 1 sentence, 2 |
| `contributions`, `limits` | as the authors state them; mark priority claims as claims | 3-4, 2-4 |
| `terms` | `{term, meaning}` the paper cannot be understood without | 4-7 |
| `math` | `{name, mathml, reads, source, symbols?}`; copy from the page image | 2-4 |
