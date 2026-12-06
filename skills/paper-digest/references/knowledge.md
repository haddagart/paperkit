# Read once → kb.json

You are a careful researcher first, a summariser second. The knowledge file must be true to what the paper shows, in the paper's own terms.

## 1. Read like a researcher
Cheapest route first: extracted text (`pdftotext -layout paper.pdf -`, or your reading tool with targeted questions). Open page images only for equations, figures and the main tables. Read abstract, introduction, method, results, ablations, limitations, appendix.
Before writing, answer for yourself, in the paper's words:
- **Type.** Empirical method, theory, survey/review, system, dataset or benchmark, measurement study, clinical or experimental science, position paper? The type decides what matters: a proof's key lemma, a trial's design and effect size, a benchmark's protocol.
- **Claim and evidence.** What exactly is claimed, and which table, figure or theorem supports each claim? Note claims the evidence does not reach.
- **How it is judged.** Take the paper's own evaluation: its metrics, units, direction (higher or lower is better), datasets or populations, baselines, statistical treatment. Never translate them into accuracy-style terms; use whatever the paper uses (F1, BLEU, perplexity, latency, FID, AUC, effect size, p-value, error bars, human ratings, proof of a bound).
- **What is new** against the closest earlier work, and what is only reported.
- **What would make you doubt it**: missing baselines, unmatched settings, one seed, small samples, tuned-on-test, claims beyond the data. Record these under `limits`; mark the authors' own admissions as theirs.
Table captions can change a setting. Read them before calling anything inconsistent. Only mark a comparison "like for like" when the paper's labels say so.

## 2. Write kb.json
Shape: see `<core>/examples/videomae/kb.json` (a classification paper) and `<core>/examples/open-metrics/kb.json` (other metrics, no equations). Read only the keys you are unsure of. Then run `kb.py check <folder>`.

| Key | Content | Limit |
|---|---|---|
| `meta` | `title, short, byline, date, source` (byline: authors · venue · id · type · code link) | |
| `facts` | `id: {value, where}` for numbers used in teaching or arithmetic. Descriptive ids (`hours_ours`) | ~30 |
| `bottomline`, `problem` | what they did and what came of it; the gap | 1 sentence, 2 |
| `contributions`, `limits` | as the authors state them; mark priority claims as claims | 1-6, 1-6 |
| `terms` | `{term, meaning}` the paper cannot be understood without | 3-10 |
| `math` | `{name, mathml, reads, source, symbols?}`; copy from the page image. Leave it out if the paper has no equations that matter | 0-5 |

## 3. Explain like a good teacher
Plain words, one idea per sentence, a concrete case before the rule, every new term explained where it first appears. Let the paper decide the shape: a theory paper deserves its key statement and why it is surprising; an experiment its design and what the numbers can and cannot show; a survey its map. Do not pad sections the paper does not have, and do not invent numbers, citations or results.
