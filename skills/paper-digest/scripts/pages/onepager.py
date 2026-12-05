"""One tall page, built straight from kb.json and figures/idea.svg; onepager.json may override any key."""
import json, re
from html import escape as e
import lib

def data(folder):
    kb = lib.layer(folder, "kb")
    meta, lineage = kb.get("meta", {}), kb.get("lineage", {})
    p = {**kb, **lineage, **meta, "footer_source": meta.get("source"), **lib.layer(folder, "onepager", required=False)}
    return kb, p

def validate(p):
    err = []
    for k in ("title", "byline", "date", "footer_source", "bottomline", "contributions", "problem", "figure_caption",
              "method", "terms", "math", "data", "side", "comparisons", "built_on", "most_cited", "related", "limits", "reopen"):
        if not p.get(k): err.append(f"paper.json: missing {k}")
    if err: lib.fail(err)
    for c in p["comparisons"]:
        t = c.get("title", "?")
        key, matched, other = c.get("ours_pretrain"), c.get("matched", []), c.get("other", [])
        if not key or key == "n/r": err.append(f"{t}: ours_pretrain must name the pre-training")
        if not any(r.get("ours") for r in matched): err.append(f"{t}: matched block needs the paper's model")
        for r in matched:
            if r.get("pretrain") != key: err.append(f"{t}: matched row {r.get('method')} has pre-training {r.get('pretrain')!r}, not {key!r}")
        if not any(not r.get("ours") for r in matched) and not c.get("no_match_reason"):
            err.append(f"{t}: no matched baseline; add one or give no_match_reason")
        for r in other:
            if r.get("pretrain") == key: err.append(f"{t}: {r.get('method')} has matching pre-training, move it to matched")
        for r in matched + other:
            for k in ("method", "pretrain", "top1", "top5"):
                if not r.get(k): err.append(f"{t}: row {r.get('method', '?')} missing {k}")
            if not (r.get("where") or c.get("where")): err.append(f"{t}: row without source")
    if not 4 <= len(p["terms"]) <= 7: err.append("terms needs 4 to 7 entries")
    for t in p["terms"]:
        if not (t.get("term") and t.get("meaning")): err.append(f"term {t.get('term', '?')}: needs term and meaning")
    if not 2 <= len(p["math"]) <= 4: err.append("math needs 2 to 4 entries")
    for m in p["math"]:
        for k in ("name", "mathml", "reads", "source"):
            if not m.get(k): err.append(f"math {m.get('name', '?')}: missing {k}")
        x = m.get("mathml", "")
        if x and (not x.startswith("<math") or not x.endswith("</math>") or re.search(r"<script|<img|\son\w+=|href=", x, re.I)):
            err.append(f"math {m.get('name', '?')}: mathml must be one plain <math> element")
    if len(p["built_on"]) < 3: err.append("built_on needs at least 3 works")
    mc = p["most_cited"]
    if not (mc.get("source") and mc.get("date")) or len(mc.get("items", [])) != 3: err.append("most_cited needs source, date and exactly 3 items")
    else:
        n = [int(i["count"].replace(",", "")) for i in mc["items"]]
        if n != sorted(n, reverse=True): err.append("most_cited must be in descending order")
    if len(p["related"]) != 3: err.append("related needs exactly 3 items")
    for r in p["related"]:
        for k in ("name", "relation", "evidence"):
            if not r.get(k): err.append(f"related {r.get('name', '?')}: missing {k}")
    if err: lib.fail(err)

def build(folder):
    kb, p = data(folder)
    validate(p)
    figure = lib.figure_svg(folder, "idea.svg")
    t = lib.Text(lib.merged_facts(kb, {}))
    facts = []
    def fact(value, where):
        if not any(ch.isdigit() for ch in value): return e(value)
        i = f"f{len(facts)}"
        facts.append({"id": i, "value": value, "where": where})
        return f'<span data-fact="{i}">{e(value)}</span>'

    def table(t):
        left = set(t.get("left", []))
        cls = lambda i: ' class="l"' if i in left else ""
        h = "".join(f"<th{cls(i)}>{e(c)}</th>" for i, c in enumerate(t["head"]))
        body = "".join("<tr>" + "".join(f"<td{cls(i)}>{e(c) if i == 0 or i in left else fact(c, t['where'])}</td>" for i, c in enumerate(r)) + "</tr>" for r in t["rows"])
        return f"<table><tr>{h}</tr>{body}</table>"

    def comparison(c):
        def rows(rs):
            return "".join(f'<tr{" class=us" if r.get("ours") else ""}><td>{e(r["method"])}</td><td class="l">{e(r["pretrain"])}</td>'
                           f'<td>{fact(r["top1"], r.get("where") or c["where"])}</td><td>{fact(r["top5"], r.get("where") or c["where"])}</td></tr>' for r in rs)
        band = lambda s: f'<tr class="band"><td colspan="4" class="l">{e(s)}</td></tr>'
        out = f'<section><h2>{e(c["title"])}</h2><table><tr><th>Method</th><th class="l">Pre-training</th><th>Top-1</th><th>Top-5</th></tr>'
        out += band(f'1. Matching pre-training: {c["ours_pretrain"]}') + rows(c["matched"])
        if c.get("no_match_reason"): out += f'<tr><td colspan="4" class="l src">{e(c["no_match_reason"])}</td></tr>'
        if c.get("other"): out += band("2. Different pre-training (not like for like)") + rows(c["other"])
        return out + "</table></section>"

    def method(m):
        cols = []
        for row in m["rows"]:
            arrows = row.get("arrows", True)
            steps = "".join(f'<li class="{"hot" if len(x) > 2 and x[2] else ""}"><b>{e(x[0])}</b><span>{e(x[1])}</span></li>' for x in row["steps"])
            cols.append(f'<div><h3>{e(row["title"])}</h3><ul class="steps {"flow" if arrows else "options"}">{steps}</ul></div>')
        return f'<div class="flows">{"".join(cols)}</div>'

    def card(name, line, cls=""):
        return f'<div class="item {cls}"><b>{e(name)}</b><br>{line}</div>'
    mc = p["most_cited"]
    built = "".join(card(b["name"], e(b["gave"])) for b in p["built_on"])
    cited = "".join(card(i["name"], "citations: " + fact(i["count"], f'{mc["source"]}, {mc["date"]}')) for i in mc["items"])
    related = "".join(card(r["name"], e(r["relation"]) + (" · cited " + fact(r["count"], f'{mc["source"]}, {mc["date"]}') if r.get("count") else ""), "rel") for r in p["related"])
    li = lambda xs: "".join(f"<li>{e(x)}</li>" for x in xs)
    note = lambda t: f'<div class="src">{e(t)}</div>' if t else ""
    comps = "".join(comparison(c) for c in p["comparisons"])
    terms = "".join(f'<div class="card"><b>{e(t["term"])}</b><p>{e(t["meaning"])}</p></div>' for t in p["terms"])
    maths = "".join(f'<div class="eq"><div class="eqrow"><div><b>{e(m["name"])}</b></div>{m["mathml"]}</div><p>{e(m["reads"])} <span class="src">[{e(m["source"])}]</span></p></div>' for m in p["math"])
    sections = []
    def sec(title, body, key=""):
        n = len(sections) + 1
        attr = f' data-section="{key}"' if key else ""
        sections.append(f'<section class="s"{attr}><div class="rail"><span class="num">{n:02d}</span><h2>{e(title)}</h2></div><div class="body">{body}</div></section>')
    sec("The idea", f'<p class="lead" data-section="problem">{e(p["problem"])}</p><div class="figure">{figure}</div>{note(p["figure_caption"])}', "idea")
    sec("What it adds", f'<ol>{li(p["contributions"])}</ol>', "contributions")
    sec("Words to know", f'<div class="cards">{terms}</div>', "terms")
    sec("The math that matters", maths, "math")
    sec("How it learns", method(p["method"]) + note(p["method"].get("note")), "method")
    sec("What it learns from", f'<div class="pair"><div><h3>Data and measures</h3>{table(p["data"])}{note(p["data"].get("note"))}</div><div><h3>{e(p["side"]["title"])}</h3>{table(p["side"])}{note(p["side"].get("note"))}</div></div>', "data")
    sec("How it compares", comps + note(p.get("comparison_note")), "comparison")
    sec("Roots and branches", f'<div class="three"><div><h3>It builds on</h3>{built}</div><div data-section="cited"><h3>Most cited since</h3>{cited}</div><div data-section="related"><h3>Closest follow-ups</h3>{related}</div></div>' + note(f'Citations: {mc["source"]}, {mc["date"]}; popularity, not relevance. Follow-ups: chosen for direct method links, by judgement from a limited search.'), "lineage")
    sec("Handle with care", f'<ul class="plain">{li(p["limits"])}</ul>', "limits")
    if p.get("takeaway"):
        link = p.get("notes_link", "")
        if link and not link.startswith(("https://", "http://")): lib.fail("notes_link must be an http(s) URL")
        a = f' <a href="{e(link)}">Full notes</a>' if link else ""
        sec("My takeaway", f'<p class="lead">{e(p["takeaway"])}{a}</p>')
    sec("Back to the paper for", f'<p>{e(p["reopen"])}</p>', "reopen")
    page = (f'<div class="page">{lib.header(p["title"], p["byline"], "Reading note", t)}'
            f'<div class="bottom" data-section="bottomline"><span class="eyebrow">The short of it</span>{e(p["bottomline"])}</div><div class="zigzag"></div>'
            f'{"".join(sections)}{lib.footer({"source": p["footer_source"], "date": p["date"]})}</div>')
    out = lib.write_page(folder, "onepager", "Reading note: " + p["title"], page, ("onepager",), maxwords=750, minpt=8.4)
    (out.parent / "evidence.json").write_text(json.dumps([{k: r[k] for k in ("name", "evidence")} for r in p["related"]], indent=1), encoding="utf-8")
    return out
