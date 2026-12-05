"""1 m x 1 m poster, built straight from kb.json and figures/idea.svg; poster.json may override any key."""
from html import escape as e
import lib
from pages import explain, onepager

def build(folder):
    kb, p = onepager.data(folder)
    onepager.validate(p)
    t = lib.Text(lib.merged_facts(kb, {}))
    li = lambda xs: explain.bullets(xs, t)
    sec = lambda title, body, cls="": f'<section class="{cls}"><h2>{e(title)}</h2>{body}</section>'
    def table(head, rows, us=()):
        return "<table><tr>" + "".join(f"<th>{e(h)}</th>" for h in head) + "</tr>" + "".join(
            f'<tr class="{"us" if i in us else ""}">' + "".join(f"<td>{e(str(c))}</td>" for c in r) + "</tr>" for i, r in enumerate(rows)) + "</table>"
    flows = "".join(f'<div><h3>{e(r["title"])}</h3><ol class="steps">' + "".join(f'<li class="{"hot" if len(x) > 2 and x[2] else ""}"><b>{e(x[0])}</b> {e(x[1])}</li>' for x in r["steps"]) + "</ol></div>" for r in p["method"]["rows"])
    maths = "".join(f'<div class="eq"><h3>{e(m["name"])}</h3>{m["mathml"]}<p>{e(m["reads"])}</p></div>' for m in p["math"][:p.get("poster_math", 3)])
    terms = '<dl>' + "".join(f'<div><dt>{e(x["term"])}</dt><dd>{e(x["meaning"])}</dd></div>' for x in p["terms"][:p.get("poster_terms", 4)]) + "</dl>"
    c = p["comparisons"][0]
    rows = c["matched"] + c.get("other", [])[:2]
    comp = (table(("Method", "Pre-training", "Top-1", "Top-5"), [(r["method"], r["pretrain"], r["top1"], r["top5"]) for r in rows], {i for i, r in enumerate(rows) if r.get("ours")})
            + f'<p class="src">{e(c["title"])} · {e(c["where"])}. {e(p.get("comparison_note", ""))}</p>')
    side = table(p["side"]["head"], p["side"]["rows"]) + f'<p class="src">{e(p["side"]["where"])}. {e(p["side"].get("note", ""))}</p>'
    data = table(p["data"]["head"], p["data"]["rows"]) + f'<p class="src">{e(p["data"].get("note", ""))}</p>'
    follow = li([f'{x["name"]}: {x["relation"]}' for x in p["related"]])
    a = sec("The problem", f'<p>{e(p["problem"])}</p>') + sec("The idea", lib.figure_svg(folder, "idea.svg") + f'<p class="src">{e(p["figure_caption"])}</p>', "key") + sec("What it adds", li(p["contributions"])) + sec("What it learns from", data)
    b = sec("How it learns", f'<div class="flows">{flows}</div>') + sec("The math that matters", maths) + sec("Words to know", terms)
    right = sec(p["side"]["title"], side) + sec("How it compares", comp) + sec("It builds on", li([f'{x["name"]}: {x["gave"]}' for x in p["built_on"]])) + sec("Closest follow-ups", follow) + sec("Handle with care", li(p["limits"][:3]))
    page = (f'<div class="poster"><header><div class="signature"><span class="mark"></span><span>Paper poster</span></div><h1>{e(p["title"])}</h1><p class="meta">{e(p["byline"])}</p>'
            f'<p class="message">{e(p.get("message") or p["bottomline"])}</p><div class="clay sphere"></div></header>'
            f'<main><div class="col">{a}</div><div class="col">{b}</div><div class="col">{right}</div></main>'
            f'<footer><span class="mark"></span><b>{e(lib.identity()[0])}</b><span>Unofficial summary, not made or endorsed by the authors. {lib.DISCLAIMER} Source: {e(p["footer_source"])} · {e(p["date"])}</span><span class="clay pyramid"></span></footer></div>')
    return lib.write_page(folder, "poster", "Poster: " + p["title"], page, ("poster",), minpt=23.5)
