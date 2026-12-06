"""One tall page, built straight from kb.json and figures/idea.svg; onepager.json may override any key."""
import json, re
from html import escape as e
import lib

def data(folder):
    kb = lib.layer(folder, "kb")
    meta, lineage = kb.get("meta", {}), kb.get("lineage", {})
    p = {**kb, **lineage, **meta, "footer_source": meta.get("source"), **lib.layer(folder, "onepager", required=False)}
    return kb, p

DEFAULT_SECTIONS = ("idea", "contributions", "terms", "math", "method", "data", "comparison", "lineage", "limits", "takeaway", "reopen")
TITLES = {"idea": "The idea", "contributions": "What it adds", "terms": "Words to know", "math": "The math that matters", "method": "How it learns",
          "data": "What it learns from", "comparison": "How it compares", "lineage": "Roots and branches", "limits": "Handle with care",
          "takeaway": "My takeaway", "reopen": "Back to the paper for"}
REQUIRED = ("title", "byline", "date", "footer_source", "bottomline", "contributions", "problem", "figure_caption", "terms", "limits", "reopen")

def comparison(c):
    """Any metrics, any basis of comparison. Returns a normalised copy; old keys (top1, top5, pretrain, ours_pretrain) still work."""
    c = dict(c)
    legacy = any("top1" in r for r in c.get("matched", []) + c.get("other", []) + c.get("rows", []))
    c["metrics"] = c.get("metrics") or (["Top-1", "Top-5"] if legacy else [])
    c["basis_label"] = c.get("basis_label") or ("Pre-training" if legacy or c.get("ours_pretrain") else "Setting")
    c["ours_basis"] = c.get("ours_basis") or c.get("ours_pretrain")
    def row(r):
        r = dict(r)
        r["basis"] = r.get("basis") if r.get("basis") is not None else r.get("pretrain")
        r["values"] = r.get("values") if r.get("values") is not None else [r.get("top1"), r.get("top5")][:len(c["metrics"])]
        return r
    for k in ("matched", "other", "rows"):
        if c.get(k): c[k] = [row(r) for r in c[k]]
    return c

def validate(p):
    err = []
    for k in REQUIRED:
        if not p.get(k): err.append(f"paper.json: missing {k}")
    if err: lib.fail(err)
    if not 1 <= len(p["contributions"]) <= 6: err.append("contributions needs 1 to 6 entries")
    if not 3 <= len(p["terms"]) <= 10: err.append("terms needs 3 to 10 entries")
    for t in p["terms"]:
        if not (t.get("term") and t.get("meaning")): err.append(f"term {t.get('term', '?')}: needs term and meaning")
    for c in p.get("comparisons", []):
        c = comparison(c)
        t = c.get("title", "?")
        if not c["metrics"] or len(set(c["metrics"])) != len(c["metrics"]): err.append(f"{t}: metrics needs the names of the measures, each once (for example [\"F1\", \"Latency (ms)\"])")
        grouped = bool(c["ours_basis"])
        rows = c.get("matched", []) + c.get("other", []) + c.get("rows", [])
        if not rows: err.append(f"{t}: needs rows (flat) or matched/other (grouped by what makes them comparable)")
        if grouped and c.get("rows"): err.append(f"{t}: use rows, or ours_basis with matched/other, not both")
        if grouped:
            matched, other = c.get("matched", []), c.get("other", [])
            if not any(r.get("ours") for r in matched): err.append(f"{t}: matched block needs the paper's own result")
            for r in matched:
                if r.get("basis") != c["ours_basis"]: err.append(f"{t}: matched row {r.get('method')} has {c['basis_label'].lower()} {r.get('basis')!r}, not {c['ours_basis']!r}")
            if not any(not r.get("ours") for r in matched) and not c.get("no_match_reason"): err.append(f"{t}: no matched baseline; add one or give no_match_reason")
            for r in other:
                if r.get("basis") == c["ours_basis"]: err.append(f"{t}: {r.get('method')} has the matching {c['basis_label'].lower()}, move it to matched")
        for r in rows:
            if not r.get("method"): err.append(f"{t}: a row has no method")
            if len(r["values"]) != len(c["metrics"]) or any(v in (None, "") for v in r["values"]): err.append(f"{t}: row {r.get('method', '?')} needs one value per metric ({len(c['metrics'])}); write n/r when not reported")
            if grouped and not r.get("basis"): err.append(f"{t}: row {r.get('method', '?')} missing {c['basis_label'].lower()}; never guess, write n/r")
            if not (r.get("where") or c.get("where")): err.append(f"{t}: row without source")
    for m in p.get("math", []):
        for k in ("name", "mathml", "reads", "source"):
            if not m.get(k): err.append(f"math {m.get('name', '?')}: missing {k}")
        x = m.get("mathml", "")
        if x and (not x.startswith("<math") or not x.endswith("</math>") or re.search(r"<script|<img|\son\w+=|href=", x, re.I)):
            err.append(f"math {m.get('name', '?')}: mathml must be one plain <math> element")
    if len(p.get("math", [])) > 5: err.append("math needs at most 5 entries")
    if "built_on" in p and not p["built_on"]: err.append("built_on is empty; leave it out instead")
    mc = p.get("most_cited")
    if mc:
        if not (mc.get("source") and mc.get("date")) or not 1 <= len(mc.get("items", [])) <= 5: err.append("most_cited needs source, date and 1 to 5 items")
        else:
            n = [int(str(i["count"]).replace(",", "")) for i in mc["items"]]
            if n != sorted(n, reverse=True): err.append("most_cited must be in descending order")
    if len(p.get("related", [])) > 5: err.append("related needs at most 5 items")
    for r in p.get("related", []):
        for k in ("name", "relation", "evidence"):
            if not r.get(k): err.append(f"related {r.get('name', '?')}: missing {k}")
    for k in ("data", "side"):
        if p.get(k) and not (p[k].get("head") and p[k].get("rows") and p[k].get("where")): err.append(f"{k}: needs head, rows and where")
    if p.get("method") and not p["method"].get("rows"): err.append("method: needs rows")
    for k in p.get("sections", []):
        if k not in DEFAULT_SECTIONS: err.append(f"sections: unknown {k!r}; use {', '.join(DEFAULT_SECTIONS)}")
    if err: lib.fail(err)

def build(folder):
    kb, p = data(folder)
    validate(p)
    figure = lib.figure_svg(folder, "idea.svg")
    t = lib.Text(lib.merged_facts(kb, {}))
    facts = []
    def fact(value, where):
        value = str(value)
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

    def compare(c):
        c = comparison(c)
        grouped, n = bool(c["ours_basis"]), len(c["metrics"])
        span = n + 1 + grouped
        def rows(rs):
            return "".join(f'<tr{" class=us" if r.get("ours") else ""}><td>{e(r["method"])}</td>' + (f'<td class="l">{e(r["basis"])}</td>' if grouped else "")
                           + "".join(f'<td>{fact(v, r.get("where") or c["where"])}</td>' for v in r["values"]) + "</tr>" for r in rs)
        band = lambda s: f'<tr class="band"><td colspan="{span}" class="l">{e(s)}</td></tr>'
        head = "<th>Method</th>" + (f'<th class="l">{e(c["basis_label"])}</th>' if grouped else "") + "".join(f"<th>{e(m)}</th>" for m in c["metrics"])
        out = f'<section><h2>{e(c["title"])}</h2><table><tr>{head}</tr>'
        if not grouped: return out + rows(c["rows"]) + "</table></section>"
        out += band(f'1. Matching {c["basis_label"].lower()}: {c["ours_basis"]}') + rows(c["matched"])
        if c.get("no_match_reason"): out += f'<tr><td colspan="{span}" class="l src">{e(c["no_match_reason"])}</td></tr>'
        if c.get("other"): out += band(f'2. Different {c["basis_label"].lower()} (not like for like)') + rows(c["other"])
        return out + "</table></section>"

    def method(m):
        cols = []
        for row in m["rows"]:
            arrows = row.get("arrows", True)
            steps = "".join(f'<li class="{"hot" if len(x) > 2 and x[2] else ""}"><b>{e(x[0])}</b><span>{e(x[1])}</span></li>' for x in row["steps"])
            cols.append(f'<div><h3>{e(row["title"])}</h3><ul class="steps {"flow" if arrows else "options"}">{steps}</ul></div>')
        return f'<div class="flows" style="grid-template-columns:repeat({len(cols)},1fr)">{"".join(cols)}</div>'

    def card(name, line, cls=""):
        return f'<div class="item {cls}"><b>{e(name)}</b><br>{line}</div>'
    li = lambda xs: "".join(f"<li>{e(x)}</li>" for x in xs)
    note = lambda t: f'<div class="src">{e(t)}</div>' if t else ""
    mc = p.get("most_cited")
    sections = []
    def sec(key, body):
        n = len(sections) + 1
        title = p.get("section_titles", {}).get(key) or TITLES[key]
        sections.append(f'<section class="s" data-section="{key}"><div class="rail"><span class="num">{n:02d}</span><h2>{e(title)}</h2></div><div class="body">{body}</div></section>')

    def idea(): return f'<p class="lead" data-section="problem">{e(p["problem"])}</p><div class="figure">{figure}</div>{note(p["figure_caption"])}'
    def contributions(): return f'<ol>{li(p["contributions"])}</ol>'
    def terms(): return '<div class="cards">' + "".join(f'<div class="card"><b>{e(x["term"])}</b><p>{e(x["meaning"])}</p></div>' for x in p["terms"]) + "</div>"
    def maths(): return "".join(f'<div class="eq"><div class="eqrow"><div><b>{e(m["name"])}</b></div>{m["mathml"]}</div><p>{e(m["reads"])} <span class="src">[{e(m["source"])}]</span></p></div>' for m in p["math"])
    def method_(): return method(p["method"]) + note(p["method"].get("note"))
    def data_():
        cols = [f'<div><h3>{e(p[k].get("title") or "Data and measures")}</h3>{table(p[k])}{note(p[k].get("note"))}</div>' for k in ("data", "side") if p.get(k)]
        return f'<div class="pair" style="grid-template-columns:repeat({len(cols)},1fr)">{"".join(cols)}</div>'
    def comparison_(): return "".join(compare(c) for c in p["comparisons"]) + note(p.get("comparison_note"))
    def lineage():
        cols = []
        if p.get("built_on"): cols.append("<div><h3>It builds on</h3>" + "".join(card(b["name"], e(b["gave"])) for b in p["built_on"]) + "</div>")
        if mc: cols.append('<div data-section="cited"><h3>Most cited since</h3>' + "".join(card(i["name"], "citations: " + fact(i["count"], f'{mc["source"]}, {mc["date"]}')) for i in mc["items"]) + "</div>")
        if p.get("related"):
            where = f'{mc["source"]}, {mc["date"]}' if mc else "citation source"
            cols.append('<div data-section="related"><h3>Closest follow-ups</h3>' + "".join(card(r["name"], e(r["relation"]) + (" · cited " + fact(r["count"], where) if r.get("count") else ""), "rel") for r in p["related"]) + "</div>")
        text = ""
        if mc: text += f'Citations: {mc["source"]}, {mc["date"]}; popularity, not relevance. '
        if p.get("related"): text += "Follow-ups: chosen for direct method links, by judgement from a limited search."
        return f'<div class="three" style="grid-template-columns:repeat({len(cols)},1fr)">{"".join(cols)}</div>' + note(text)
    def limits(): return f'<ul class="plain">{li(p["limits"])}</ul>'
    def takeaway():
        link = p.get("notes_link", "")
        if link and not link.startswith(("https://", "http://")): lib.fail("notes_link must be an http(s) URL")
        a = f' <a href="{e(link)}">Full notes</a>' if link else ""
        return f'<p class="lead">{e(p["takeaway"])}{a}</p>'
    def reopen(): return f'<p>{e(p["reopen"])}</p>'

    has = {"idea": True, "contributions": True, "terms": True, "math": p.get("math"), "method": p.get("method"), "data": p.get("data") or p.get("side"),
           "comparison": p.get("comparisons"), "lineage": p.get("built_on") or mc or p.get("related"), "limits": True, "takeaway": p.get("takeaway"), "reopen": True}
    make = {"idea": idea, "contributions": contributions, "terms": terms, "math": maths, "method": method_, "data": data_, "comparison": comparison_, "lineage": lineage,
            "limits": limits, "takeaway": takeaway, "reopen": reopen}
    for key in p.get("sections") or DEFAULT_SECTIONS:
        if has[key]: sec(key, make[key]())
        elif p.get("sections"): lib.fail(f"sections lists {key!r} but the paper has nothing for it")
    page = (f'<div class="page">{lib.header(p["title"], p["byline"], "Reading note", t)}'
            f'<div class="bottom" data-section="bottomline"><span class="eyebrow">The short of it</span>{e(p["bottomline"])}</div><div class="zigzag"></div>'
            f'{"".join(sections)}{lib.footer({"source": p["footer_source"], "date": p["date"]})}</div>')
    out = lib.write_page(folder, "onepager", "Reading note: " + p["title"], page, ("onepager",), maxwords=p.get("max_words", 750), minpt=8.4)
    (out.parent / "evidence.json").write_text(json.dumps([{k: r[k] for k in ("name", "evidence")} for r in p.get("related", [])], indent=1), encoding="utf-8")
    return out
