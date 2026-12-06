"""1 m x 1 m poster, built straight from kb.json and figures/idea.svg; poster.json may override any key.
Sections that the paper does not have are left out; the rest are spread over three columns by length."""
import re
from html import escape as e
import lib
from pages import explain, onepager

def build(folder):
    kb, p = onepager.data(folder)
    onepager.validate(p)
    t = lib.Text(lib.merged_facts(kb, {}))
    li = lambda xs: explain.bullets(xs, t)
    items = []
    def add(title, body, cls="", weight=0):
        items.append((f'<section class="{cls}"><h2>{e(title)}</h2>{body}</section>', weight or len(re.sub(r"<[^>]+>", "", body)) + 120))
    def table(head, rows, us=()):
        return "<table><tr>" + "".join(f"<th>{e(h)}</th>" for h in head) + "</tr>" + "".join(
            f'<tr class="{"us" if i in us else ""}">' + "".join(f"<td>{e(str(c))}</td>" for c in r) + "</tr>" for i, r in enumerate(rows)) + "</table>"

    add("The problem", f'<p>{e(p["problem"])}</p>')
    add("The idea", lib.figure_svg(folder, "idea.svg") + f'<p class="src">{e(p["figure_caption"])}</p>', "key", 900)
    add("What it adds", li(p["contributions"]))
    for k in ("data", "side"):
        if p.get(k): add(p[k].get("title") or "What it learns from", table(p[k]["head"], p[k]["rows"]) + f'<p class="src">{e(p[k].get("where", ""))}. {e(p[k].get("note", ""))}</p>')
    if p.get("method"):
        flows = "".join(f'<div><h3>{e(r["title"])}</h3><ol class="steps">' + "".join(f'<li class="{"hot" if len(x) > 2 and x[2] else ""}"><b>{e(x[0])}</b> {e(x[1])}</li>' for x in r["steps"]) + "</ol></div>" for r in p["method"]["rows"])
        add("How it learns", f'<div class="flows" style="grid-template-columns:repeat({len(p["method"]["rows"])},1fr)">{flows}</div>')
    if p.get("math"):
        add("The math that matters", "".join(f'<div class="eq"><h3>{e(m["name"])}</h3>{m["mathml"]}<p>{e(m["reads"])}</p></div>' for m in p["math"][:p.get("poster_math", 3)]))
    add("Words to know", '<dl>' + "".join(f'<div><dt>{e(x["term"])}</dt><dd>{e(x["meaning"])}</dd></div>' for x in p["terms"][:p.get("poster_terms", 4)]) + "</dl>")
    if p.get("comparisons"):
        c = onepager.comparison(p["comparisons"][0])
        grouped = bool(c["ours_basis"])
        rows = c["matched"] + c.get("other", [])[:2] if grouped else c["rows"][:8]
        head = ("Method",) + ((c["basis_label"],) if grouped else ()) + tuple(c["metrics"])
        body = table(head, [(r["method"],) + ((r["basis"],) if grouped else ()) + tuple(r["values"]) for r in rows], {i for i, r in enumerate(rows) if r.get("ours")})
        add("How it compares", body + f'<p class="src">{e(c["title"])} · {e(c["where"])}. {e(p.get("comparison_note", ""))}</p>')
    if p.get("built_on"): add("It builds on", li([f'{x["name"]}: {x["gave"]}' for x in p["built_on"]]))
    if p.get("related"): add("Closest follow-ups", li([f'{x["name"]}: {x["relation"]}' for x in p["related"]]))
    add("Handle with care", li(p["limits"][:3]))

    total, done, cols = sum(w for _, w in items), 0, [[], [], []]
    for html, w in items:
        cols[min(2, int((done + w / 2) / (total / 3)))].append(html)
        done += w
    columns = "".join("<div class=col>" + "".join(c) + "</div>" for c in cols)
    page = (f'<div class="poster"><header><div class="signature"><span class="mark"></span><span>Paper poster</span></div><h1>{e(p["title"])}</h1><p class="meta">{e(p["byline"])}</p>'
            f'<p class="message">{e(p.get("message") or p["bottomline"])}</p><div class="clay sphere"></div></header>'
            f'<main>{columns}</main>'
            f'<footer><span class="mark"></span><b>{e(lib.identity()[0])}</b><span>Unofficial summary, not made or endorsed by the authors. {lib.DISCLAIMER} Source: {e(p["footer_source"])} · {e(p["date"])}</span><span class="clay pyramid"></span></footer></div>')
    return lib.write_page(folder, "poster", "Poster: " + p["title"], page, ("poster",), minpt=23.5)
