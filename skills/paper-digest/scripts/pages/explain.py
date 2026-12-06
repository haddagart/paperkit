"""Plain-words guide on A4 pages, from explain.json (which points into kb.json)."""
import json
from html import escape
import lib

REQUIRED = ("gist", "story", "analogy", "basics", "steps", "calcs", "confusions", "limits", "quiz", "words", "next")  # results is optional: some papers have nothing to chart
COUNTS = (("basics", 2, 8), ("steps", 3, 8), ("calcs", 1, 7), ("confusions", 2, 7), ("limits", 1, 6), ("quiz", 3, 8), ("words", 3, 16), ("next", 1, 6))

def data(folder):
    kb, own = lib.layer(folder, "kb"), lib.layer(folder, "explain")
    meta = kb["meta"]
    words = [{"word": w.get("word") or w.get("term"), "plain": w.get("plain") or w.get("meaning")} for w in own.get("words", kb.get("terms", []))]
    p = {**meta, "limits": kb.get("limits"), **own, "words": words,
         "title": own.get("title") or f'{meta.get("short", meta["title"])}, explained from zero',
         "byline": f'{meta["title"]} · {meta["byline"]}'}
    return p, lib.merged_facts(kb, own)

def validate(p, facts, has_math=True):
    err = []
    lib.need(err, p, REQUIRED, "explain.json")
    if err: lib.fail(err)
    lib.need(err, p["story"], ("title", "paragraphs"), "story")
    lib.need(err, p["analogy"], ("title", "story", "maps", "breaks"), "analogy")
    if len(p["analogy"].get("maps", [])) < 3: err.append("analogy: map at least 3 parts of the picture to the paper")
    for name, lo, hi in COUNTS:
        if not lo <= len(p[name]) <= hi: err.append(f"{name}: needs {lo} to {hi} entries, has {len(p[name])}")
    for b in p["basics"]:
        lib.need(err, b, ("name", "plain", "analogy", "numbers", "in_paper"), f"basic {b.get('name', '?')}")
        if not any(c.isdigit() for c in b.get("numbers", "")) and "{{" not in b.get("numbers", ""): err.append(f"basic {b.get('name', '?')}: numbers needs a numerical example")
    for s in p["steps"]: lib.need(err, s, ("title", "plain"), "step")
    if sum(bool(s.get("figure")) for s in p["steps"]) < 3: err.append("steps: at least 3 steps need a drawing")
    if not any(c.get("kind") == "toy" for c in p["calcs"]): err.append("calcs: include a toy example with small made-up numbers")
    if has_math and not any(c.get("mathml") for c in p["calcs"]): err.append("calcs: decode at least one equation from the paper (or the paper has no equations: leave kb.math empty)")
    r = p.get("results")
    if r:
        lib.need(err, r, ("intro", "where", "takeaway"), "results")
        if bool(r.get("series")) == bool(r.get("table")): err.append("results: give either series + rows (bar chart of numbers) or table (any other kind of result), not both")
        if r.get("series"):
            lib.need(err, r, ("unit", "series", "rows"), "results")
            if err: lib.fail(err)
            for row in r["rows"]:
                if len(row.get("values", [])) != len(r["series"]): err.append(f"results row {row.get('label')}: one value per series")
                err += [f"results: {v!r} is not a fact id" for v in row.get("values", []) if v not in facts]
            if sum(bool(s.get("ours")) for s in r["series"]) > 1: err.append("results: mark at most one series as the paper's (ours)")
        elif r.get("table") and not (r["table"].get("head") and r["table"].get("rows")): err.append("results.table needs head and rows")
    for q in p["quiz"]: lib.need(err, q, ("q", "a"), "quiz")
    for c in p["confusions"]: lib.need(err, c, ("myth", "truth"), "confusions")
    if err: lib.fail(err)

class Blocks:
    """Whole blocks are packed onto A4 sheets by page.js; a block is never split."""
    def __init__(self, t): self.t, self.out, self.n = t, [], 0
    def add(self, section, html): self.out.append(f'<div class="block" data-section="{section}">{html}</div>')
    def section(self, name, title, items, lead=""):
        self.n += 1
        head = f'<div class="head"><span class="num">{self.n:02d}</span><h2>{escape(title)}</h2></div>' + (f'<p class="lead">{self.t(lead)}</p>' if lead else "")
        for i, html in enumerate(items): self.add(name, (head if i == 0 else "") + html)
    def html(self): return f'<main id="flow">{"".join(self.out)}</main>'

def analogy_table(a, t):
    maps = "".join(f"<tr><td>{t(x)}</td><td>{t(y)}</td></tr>" for x, y in a["maps"])
    return (f'<table class="map"><tr><th>In the picture</th><th>In the paper</th></tr>{maps}</table>'
            f'<div class="warn"><b>Where the picture breaks</b><ul>{"".join(f"<li>{t(x)}</li>" for x in a["breaks"])}</ul></div>')

def chart(r, t):
    top = float(r["max"]) if r.get("max") else max(float(t.facts[v]["value"].replace(",", "").rstrip("%× ")) for row in r["rows"] for v in row["values"]) or 1.0
    legend = "".join(f'<span class="key k{i}{" ours" if s.get("ours") else ""}">{t(s["name"])}</span>' for i, s in enumerate(r["series"]))
    groups = []
    for row in r["rows"]:
        bars = []
        for i, (s, v) in enumerate(zip(r["series"], row["values"])):
            n = float(t.facts[v]["value"].replace(",", "").rstrip("%× "))
            if not 0 <= n <= top: lib.fail(f"results: {n} is outside 0 to {top}; for negative or unbounded measures use results.table")
            bars.append(f'<div class="bar{" ours" if s.get("ours") else ""}"><span class="who">{t(s["name"])}</span><span class="track"><i class="k{i}" style="width:{100 * n / top:.2f}%"></i></span><span class="val">{t("{{" + v + "}}")}</span></div>')
        groups.append(f'<div class="group"><h4>{t(row["label"])}</h4>{"".join(bars)}</div>')
    return (f'<p>{t(r["intro"])}</p><p class="src">{escape(r["unit"])}{" · lower is better" if r.get("lower_is_better") else ""} · bars run from 0 to {top:g} · {escape(r["where"])}</p>'
            f'<div class="legend">{legend}</div><div class="chart">{"".join(groups)}</div>')

def result_table(r, t):
    tb = r["table"]
    head = "<tr>" + "".join(f"<th>{t(h)}</th>" for h in tb["head"]) + "</tr>"
    rows = "".join("<tr>" + "".join(f"<td>{t(c)}</td>" for c in row) + "</tr>" for row in tb["rows"])
    return f'<p>{t(r["intro"])}</p><p class="src">{escape(r["where"])}</p><table class="data">{head}{rows}</table>'

def basic(b, folder, t):
    fig = lib.figure(folder, b["figure"], b.get("caption"), t) if b.get("figure") else ""
    return (f'<div class="basic"><h3>{t(b["name"])}</h3><p>{t(b["plain"])}</p><div class="two"><div class="like"><span class="eyebrow">Think of it as</span>{t(b["analogy"])}</div>'
            f'<div class="nums"><span class="eyebrow">With numbers</span>{t(b["numbers"])}</div></div><p class="src"><b>In this paper:</b> {t(b["in_paper"])}</p>{fig}</div>')

def myth(c, t):
    return f'<div class="myth"><p><span class="eyebrow">You might think</span>{t(c["myth"])}</p><p><span class="eyebrow">Actually</span>{t(c["truth"])}</p></div>'

def bullets(xs, t, tag="ul", cls=""):
    return f'<{tag} class="{cls}">' + "".join(f"<li>{t(x)}</li>" for x in xs) + f"</{tag}>"

def build(folder):
    p, facts = data(folder)
    validate(p, facts, bool(lib.layer(folder, "kb").get("math")))
    t = lib.Text(facts)
    fig = lambda x: lib.figure(folder, x["figure"], x.get("caption"), t) if x.get("figure") else ""
    b = Blocks(t)
    b.add("gist", lib.header(p["title"], p["byline"], "Plain-words guide", t) + f'<div class="gist"><span class="eyebrow">If you remember one thing</span>{t(p["gist"])}</div><div class="zigzag"></div>')
    s = p["story"]
    b.section("story", "The problem, as a story", [f'<h3>{t(s["title"])}</h3>' + "".join(f"<p>{t(x)}</p>" for x in s["paragraphs"]) + fig(s)])
    a = p["analogy"]
    b.section("analogy", "One picture to hold on to", [f'<div class="analogy"><h3>{t(a["title"])}</h3>' + "".join(f"<p>{t(x)}</p>" for x in a["story"]) + "</div>", analogy_table(a, t)])
    b.section("basics", "Before we start: the basics", [basic(x, folder, t) for x in p["basics"]], "Only what you need for this paper. Skip any you already know.")
    b.section("steps", "How it works, one step at a time", [
        f'<div class="step"><h3><span class="dot">{i}</span>{t(x["title"])}</h3><p>{t(x["plain"])}</p>{fig(x)}' + (f'<p class="src"><b>Why bother:</b> {t(x["why"])}</p>' if x.get("why") else "") + "</div>"
        for i, x in enumerate(p["steps"], 1)])
    calc = lib.Calculator(t)
    b.section("calcs", "Do the numbers yourself", [calc.card(c) for c in p["calcs"]], "Every line below was recomputed by the program that built this page.")
    r = p.get("results")
    if r: b.section("results", "What the results say", [chart(r, t) if r.get("series") else result_table(r, t), f'<div class="so"><b>In everyday terms.</b> {t(r["takeaway"])}</div>'])
    b.section("confusions", "Easy things to get wrong", [myth(c, t) for c in p["confusions"]])
    b.section("limits", "Handle with care", [bullets(p["limits"], t)])
    b.section("quiz", "Check yourself", [bullets([q["q"] for q in p["quiz"]], t, "ol", "quiz")], "Answer before looking at the answers.")
    b.section("words", "Words, in plain words", ['<dl class="words">' + "".join(f"<div><dt>{t(w['word'])}</dt><dd>{t(w['plain'])}</dd></div>" for w in p["words"]) + "</dl>"])
    b.section("next", "When you open the paper", [bullets(p["next"], t)])
    b.add("answers", '<div class="answers"><h3>Answers</h3>' + bullets([q["a"] for q in p["quiz"]], t, "ol") + "</div>")
    b.add("sources", f'<div class="sources"><h3>Where the paper’s numbers come from</h3><dl>{t.sources()}</dl></div>')
    b.add("close", lib.footer(p, "Analogies and toy numbers are teaching aids, not claims from the paper."))
    out = lib.write_page(folder, "explain", p["title"], b.html(), ("a4",), maxwords=3200, minpt=8.4, maxpages=10)
    (out.parent / "calcs.json").write_text(json.dumps(calc.log, indent=1, ensure_ascii=False), encoding="utf-8")
    return out
