"""Mathematics companion: a multi-page A4 PDF from math.json."""
import json
from html import escape
import lib
from pages import explain, parts

NOTE = "Worked values use checked arithmetic. Equations and logic are not machine-checked; compare them with the paper."

def status(s, label):
    kind = s.get("status")
    if kind == "paper" and s.get("source"): return f"From the paper · {escape(s['source'])}"
    if kind == "ours" and s.get("rule"): return f"Our step · {escape(s['rule'])}"
    if kind == "background" and str(s.get("url", "")).startswith("http"): return f"Background · {escape(s['url'])}"
    lib.fail(f"{label}: an equation needs status paper (+source), ours (+rule) or background (+url)")

def validate(p):
    err = []
    lib.need(err, p, ("question", "plan", "notation", "sections", "walkthrough", "assumptions"), "math.json")
    if err: lib.fail(err)
    if len(p["notation"]) < 4 or any(len(r) != 3 for r in p["notation"]): err.append("notation: at least 4 rows of [symbol, meaning, shape or example value]")
    for s in p["sections"]:
        i = f"section {s.get('title', '?')}"
        lib.need(err, s, ("title", "need", "words", "example", "trap", "try"), i)
        if s.get("example") and not (s["example"].get("calc") or s["example"].get("tables")): err.append(f"{i}: the example needs a calc or a table with values")
        if s.get("try"): lib.need(err, s["try"], ("q", "a"), i + " try")
        if s.get("mathml") and not s.get("symbols"): err.append(f"{i}: an equation needs symbols")
    if len(p["sections"]) < 3: err.append("at least 3 sections")
    if sum(bool(s.get("mathml")) for s in p["sections"]) < 2: err.append("at least 2 sections must carry an equation")
    lib.need(err, p["walkthrough"], ("title", "setup", "parts"), "walkthrough")
    if len(p["walkthrough"].get("parts", [])) < 3: err.append("walkthrough: at least 3 parts, from input to final value")
    if err: lib.fail(err)

def build(folder):
    kb, p = lib.layer(folder, "kb"), lib.layer(folder, "math")
    validate(p)
    meta, t = kb["meta"], lib.Text(lib.merged_facts(kb, p))
    calc, ans, b = lib.Calculator(t), [], explain.Blocks(t)
    title = p.get("title") or f'{meta.get("short", meta["title"])}: the mathematics, worked'
    b.add("top", lib.header(title, f'{meta["title"]} · {meta["byline"]}', "Mathematics companion", t)
          + f'<div class="gist"><span class="eyebrow">The question</span>{t(p["question"])}</div>' + explain.bullets(p["plan"], t, "ol", "plan"))
    b.section("notation", "Notation, once", [parts.table({"head": ["Symbol", "Meaning", "Shape or example"], "rows": p["notation"]}, calc, t, "notation")])
    for n, s in enumerate(p["sections"], 1):
        first = f'<p><b>Why we need it.</b> {t(s["need"])}</p>'
        if s.get("mathml"):
            first += f'<div class="eq">{lib.mathml(s["mathml"], s["title"])}</div><p class="tag">{status(s, s["title"])}</p>{lib.symbols(s["symbols"], t)}'
        first += f'<div class="so"><b>In words.</b> {t(s["words"])}</div>'
        items = [first]
        if s.get("steps"):
            rows = []
            for k, x in enumerate(s["steps"], 1):
                if not (x.get("mathml") and x.get("why")): lib.fail(f"{s['title']}: every derivation step needs mathml and why")
                rows.append(f'<li><div class="eq">{lib.mathml(x["mathml"], s["title"])}</div><p>{t(x["why"])}</p></li>')
            items.append(f'<h3>Step by step (our derivation)</h3><ol class="derive">{"".join(rows)}</ol>')
        items += parts.example(s["example"], calc, t, folder, s["title"])
        items.append(f'<div class="warn"><b>Common slip.</b> {t(s["trap"])}</div>' + parts.attempt(s["try"], t, ans, f"Q{n}"))
        b.section(f"s{n}", s["title"], items)
    w = p["walkthrough"]
    items = [f'<p>{t(w["setup"])}</p>']
    for x in w["parts"]: items += parts.example(x, calc, t, folder, "walkthrough")
    b.section("walk", w["title"], items)
    b.section("assume", "What the mathematics assumes", [explain.bullets(p["assumptions"], t)])
    parts.answers(b, ans)
    parts.close(b, t, meta, NOTE)
    out = lib.write_page(folder, "math", title, b.html(), ("a4",), maxpages=14, minpt=8.4)
    (out.parent / "calcs.json").write_text(json.dumps(calc.log, indent=1, ensure_ascii=False), encoding="utf-8")
    return out
