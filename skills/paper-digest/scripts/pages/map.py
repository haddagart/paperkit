"""Survey map: map.json lists pages of items, groups and links, each with a source; this script lays out every drawing."""
import json, math, re
from html import escape
from itertools import groupby
import lib

W = 1000  # SVG units across a landscape page
FILLS = ["#d8b99c", "#ebd3be", "#f5e0cf", "#fbf3ea"]

def esc(s): return escape(str(s), quote=False)

def require(item, keys, label):
    if not isinstance(item, dict): lib.fail(f"{label}: must be an object")
    missing = [k for k in keys if item.get(k) in (None, "", [], {})]
    if missing: lib.fail(f"{label}: missing {', '.join(missing)}")

def rows_of(page, key, keys, label, most):
    xs = page.get(key)
    if not isinstance(xs, list) or not 0 < len(xs) <= most: lib.fail(f"{label}: '{key}' needs 1 to {most} items")
    for i, x in enumerate(xs, 1): require(x, keys, f"{label} {key}[{i}]")
    return xs

def data_file(folder, name, keys, label):
    if not re.fullmatch(r"[\w-]+\.json", str(name)): lib.fail(f"{label}: data must be a plain .json file name")
    xs = lib.read_json(folder / name)
    if not isinstance(xs, list) or not xs: lib.fail(f"{name}: must be a non-empty list")
    for i, x in enumerate(xs, 1): require(x, keys, f"{name}[{i}]")
    return xs

def T(x, y, s, size=13, anchor="start", weight=400, color="#101010", fit=None):
    limit = f' data-w="{fit:.0f}"' if fit else ""
    return f'<text x="{x:.1f}" y="{y:.1f}" font-size="{size}" text-anchor="{anchor}" font-weight="{weight}" fill="{color}"{limit}>{esc(s)}</text>'

def box(x, y, w, h, fill="#fbf3ea", dash=True, r=8):
    dashed = ' stroke-dasharray="2 3"' if dash else ""
    return f'<rect x="{x:.1f}" y="{y:.1f}" width="{w:.1f}" height="{h:.1f}" rx="{r}" fill="{fill}" stroke="#b18558" stroke-width="1.2"{dashed}/>'

def svg(w, h, body, label):
    return f'<svg viewBox="0 0 {w} {h:.0f}" role="img" aria-label="{escape(label)}">{body}</svg>'

# ---------- taxonomy: left-to-right tree ----------
def tree(root, blank=False):
    def shape(n, d):
        require(n, ("name",), "tree node")
        if d > 3: lib.fail(f"tree: '{n['name']}' is deeper than 4 levels")
        kids = [shape(c, d + 1) for c in n.get("children", [])]
        return (sum(k[0] for k in kids) or 1, max([k[1] for k in kids], default=d))
    total, depth = shape(root, 0)
    if total > 18: lib.fail(f"tree: {total} leaves; merge to 18 or fewer")
    cols = {0: [(0, 400)], 1: [(0, 300), (390, 610)], 2: [(0, 200), (260, 280), (610, 390)], 3: [(0, 140), (180, 155), (380, 180), (610, 390)]}[depth]
    out, numbers, y = [], [], [6]
    def place(n, d):
        x, w = cols[d]
        if n.get("children"):
            ys = [place(c, d + 1) for c in n["children"]]
            cy = (ys[0] + ys[-1]) / 2
            for c in ys:
                x2 = cols[d + 1][0]
                out.append(f'<path d="M{x+w} {cy} C{x+w+25} {cy} {x2-25} {c} {x2} {c}" fill="none" stroke="#b18558" stroke-width="1.2"/>')
        else:
            cy = y[0] + 15.5
            y[0] += 31 + (8 if n.get("gap") else 0)
        label = n["name"]
        hidden = blank and n.get("blank")
        if hidden:
            numbers.append(label); label = f"({len(numbers)}) ........"
        out.append(box(x, cy - 11, w, 22, "#fffdfb" if hidden else FILLS[d], dash=d > 1 or hidden, r=6))
        out.append(T(x + 8, cy + 4.5, label, 13, weight=700 if d < 2 else 400, fit=w - 12))
        return cy
    place(root, 0)
    return svg(W, y[0] + 6, "".join(out), "Taxonomy tree"), numbers

# ---------- directed links ----------
def graph(g, ident):
    require(g, ("title", "nodes", "links"), "graph")
    h = g.get("height", 300)
    pos = {}
    for n in rows_of(g, "nodes", ("name",), g["title"], 10):
        x, y = n.get("x"), n.get("y")
        if not (isinstance(x, (int, float)) and isinstance(y, (int, float)) and 60 <= x <= 420 and 20 <= y <= h - 20):
            lib.fail(f"{g['title']}: node '{n['name']}' needs x from 60 to 420 and y from 20 to {h-20}")
        for other, (a, b) in pos.items():
            if abs(a - x) < 120 and abs(b - y) < 40: lib.fail(f"{g['title']}: nodes '{n['name']}' and '{other}' overlap")
        pos[n["name"]] = (x, y)
    links = rows_of(g, "links", ("from", "to", "label", "source"), g["title"], 9)
    out, marks = [], []
    for i, l in enumerate(links, 1):
        if l["from"] not in pos or l["to"] not in pos or l["from"] == l["to"]: lib.fail(f"{g['title']} link {i}: needs two different listed nodes")
        (x1, y1), (x2, y2) = pos[l["from"]], pos[l["to"]]
        dx, dy = x2 - x1, y2 - y1
        d = math.hypot(dx, dy)
        bend = l.get("bend", 0)
        mx, my = (x1 + x2) / 2 - dy / d * bend, (y1 + y2) / 2 + dx / d * bend
        def trim(ax, ay, bx, by):
            vx, vy = bx - ax, by - ay
            k = min(62 / abs(vx) if vx else 9, 20 / abs(vy) if vy else 9)
            return ax + vx * k, ay + vy * k
        sx, sy = trim(x1, y1, mx, my); ex, ey = trim(x2, y2, mx, my)
        out.append(f'<path d="M{sx:.1f} {sy:.1f} Q{mx:.1f} {my:.1f} {ex:.1f} {ey:.1f}" fill="none" stroke="#593c1d" stroke-width="1.4" marker-end="url(#{ident})"/>')
        tx, ty = .25 * sx + .5 * mx + .25 * ex, .25 * sy + .5 * my + .25 * ey
        marks.append(f'<circle cx="{tx:.1f}" cy="{ty:.1f}" r="10" fill="#fffdfb" stroke="#593c1d"/>' + T(tx, ty + 4.5, i, 12.5, "middle", 700))
    for name, (x, y) in pos.items():
        out.append(box(x - 58, y - 17, 116, 34, "#ebd3be", False, 17) + T(x, y + 5, name, 13.5, "middle", 700, fit=108))
    head = f'<defs><marker id="{ident}" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="8" markerHeight="8" orient="auto"><path d="M0 0L10 5L0 10z" fill="#593c1d"/></marker></defs>'
    legend = "".join(f'<li><b>{esc(l["from"])} → {esc(l["to"])}</b> {esc(l["label"])} <span class="src">[{esc(l["source"])}]</span></li>' for l in links)
    return f'<div><h3>{esc(g["title"])}</h3>{svg(480, h, head + "".join(out + marks), g["title"])}<ol class="legendlist">{legend}</ol></div>'

# ---------- dot matrix of combinations ----------
def combos(page, label):
    columns = rows_of({"c": [{"n": c} for c in page.get("columns", [])]}, "c", ("n",), label, 8) and page["columns"]
    rows = rows_of(page, "rows", ("on", "source"), label, 12)
    left, cw, hr = 345, (W - 345) / len(columns), min(40, 420 / len(rows))
    out = [T(left + cw * (i + .5), 16, c, 13, "middle", 700, "#593c1d", fit=cw - 4) for i, c in enumerate(columns)]
    for j, r in enumerate(rows):
        y = 28 + j * hr
        name = r.get("name") or " + ".join(r["on"])
        if j % 2 == 0: out.append(f'<rect x="0" y="{y}" width="{W}" height="{hr}" fill="#fbf3ea"/>')
        out.append(T(8, y + hr / 2 + 4.5, name, 13, weight=700))
        on = [i for i, c in enumerate(columns) if c in r["on"]]
        if len(on) != len(r["on"]): lib.fail(f"{label} '{name}': unknown column in {r['on']}")
        if len(on) > 1: out.append(f'<line x1="{left+cw*(on[0]+.5)}" y1="{y+hr/2}" x2="{left+cw*(on[-1]+.5)}" y2="{y+hr/2}" stroke="#593c1d" stroke-width="2"/>')
        for i in range(len(columns)):
            out.append(f'<circle cx="{left+cw*(i+.5)}" cy="{y+hr/2}" r="{8 if i in on else 3}" fill="{"#593c1d" if i in on else "#d8b99c"}"/>')
        if r.get("note"): out.append(T(left - 10, y + hr / 2 + 4.5, r["note"], 12, "end", color="#593c1d"))
    return svg(W, 28 + len(rows) * hr + 4, "".join(out), "Combinations")

def grid(page, label):
    require(page, ("columns", "rows"), label)
    cols = page["columns"]
    if len(cols) > 7: lib.fail(f"{label}: at most 7 columns")
    rows = rows_of(page, "rows", ("name", "source"), label, 11)
    head = "".join(f"<th>{esc(c)}</th>" for c in cols)
    body = ""
    for r in rows:
        cells = r.get("cells", {})
        bad = set(cells) - set(cols)
        if bad: lib.fail(f"{label} '{r['name']}': unknown column {', '.join(sorted(bad))}")
        tds = "".join(f'<td class="hit">{esc(cells[c])}</td>' if cells.get(c) else '<td class="none">·</td>' for c in cols)
        body += f'<tr><th>{esc(r["name"])}<small>{esc(r["source"])}</small></th>{tds}</tr>'
    return f'<table class="evidence"><thead><tr><th></th>{head}</tr></thead><tbody>{body}</tbody></table>'

# ---------- sets, counted from a data file ----------
def venn(items, spec, noun):
    keys, names = spec.get("keys", []), spec.get("names", [])
    if len(keys) != 3 or len(names) != 3: lib.fail("venn: needs exactly 3 keys and 3 names")
    count = {}
    for d in items:
        k = tuple(x in d["tags"] for x in keys)
        count[k] = count.get(k, 0) + 1
    out = [f'<circle cx="{x}" cy="{y}" r="118" fill="{f}" fill-opacity=".42" stroke="#593c1d" stroke-dasharray="2 3"/>'
           for (x, y), f in zip(((165, 150), (305, 150), (235, 270)), ("#d8b99c", "#b18558", "#ebd3be"))]
    for x, y, k in ((105, 135, (1,0,0)), (365, 135, (0,1,0)), (235, 335, (0,0,1)), (235, 118, (1,1,0)), (162, 240, (1,0,1)), (308, 240, (0,1,1)), (235, 192, (1,1,1))):
        out.append(T(x, y, count.get(tuple(map(bool, k)), 0), 26, "middle", 700))
    out += [T(80, 22, names[0], 15, "middle", 700, fit=150), T(390, 22, names[1], 15, "middle", 700, fit=150), T(235, 412, names[2], 15, "middle", 700, fit=200)]
    out.append(T(235, 436, f"{count.get((False,) * 3, 0)} {noun} in none of these three", 12.5, "middle", color="#593c1d"))
    return svg(470, 446, "".join(out), "Venn diagram")

def upset(items, order, short, noun, top=11):
    seen = {}
    for d in items:
        for t in d["tags"]: seen[t] = seen.get(t, 0) + 1
    order = order or sorted(seen, key=lambda t: -seen[t])
    unknown = set(seen) - set(order)
    if unknown: lib.fail(f"upset: 'order' lacks {', '.join(sorted(unknown))}")
    if len(order) > 13: lib.fail(f"upset: {len(order)} tags; merge to 13 or fewer")
    long = [t for t in order if len(short.get(t, t)) > 7]
    if long: lib.fail(f"upset: give a 'short' label of 7 characters or fewer for {', '.join(long)}")
    key = lambda d: tuple(m for m in order if m in d["tags"])
    groups = sorted(((k, len(list(g))) for k, g in groupby(sorted(items, key=key), key)), key=lambda x: -x[1])
    shown, rest = groups[:top], groups[top:]
    cx, step = 22, min(32, 400 / len(order))
    bx = cx + step * len(order) + 4
    out = [T(cx + step * i, 34 if i % 2 else 54, short.get(t, t), 12.5, "middle", 700, "#593c1d") for i, t in enumerate(order)]
    for j, (k, n) in enumerate(shown):
        y = 76 + j * 30
        if j % 2 == 0: out.append(f'<rect x="0" y="{y-14}" width="530" height="30" fill="#fbf3ea"/>')
        on = [i for i, t in enumerate(order) if t in k]
        if len(on) > 1: out.append(f'<line x1="{cx+step*on[0]}" y1="{y}" x2="{cx+step*on[-1]}" y2="{y}" stroke="#593c1d" stroke-width="2"/>')
        for i in range(len(order)): out.append(f'<circle cx="{cx+step*i}" cy="{y}" r="{7 if i in on else 3}" fill="{"#593c1d" if i in on else "#d8b99c"}"/>')
        w = (530 - bx - 34) * n / shown[0][1]
        out.append(f'<rect x="{bx}" y="{y-9}" width="{w:.1f}" height="18" rx="3" fill="#b18558"/>' + T(bx + w + 7, y + 5, n, 13.5, weight=700))
    y = 76 + len(shown) * 30
    if rest: out.append(T(8, y + 4, f"+ {sum(n for _, n in rest)} {noun} in {len(rest)} other combinations", 12.5, color="#593c1d"))
    return svg(530, y + 16, "".join(out), "UpSet plot")

def sets(folder, page, label):
    require(page, ("data", "noun", "source"), label)
    items = data_file(folder, page["data"], ("name", "tags"), label)
    parts = []
    if page.get("venn"):
        parts.append(f'<div><h3>{esc(page["venn"].get("title", " · ".join(page["venn"].get("names", []))))}</h3>{venn(items, page["venn"], page["noun"])}</div>')
    parts.append(f'<div><h3>All combinations (UpSet)</h3>{upset(items, page.get("order"), page.get("short", {}), page["noun"])}</div>')
    return f'<p class="count">Counted by script from {len(items)} {esc(page["noun"])}.</p><div class="two sets">{"".join(parts)}</div>'

# ---------- evolution ----------
def mark(f, x, y):
    s = 'stroke="#593c1d" stroke-width="1.4"'
    return [f'<circle cx="{x:.1f}" cy="{y:.1f}" r="4.6" fill="#fffdfb" {s}/>', f'<rect x="{x-4.2:.1f}" y="{y-4.2:.1f}" width="8.4" height="8.4" fill="#d8b99c" {s}/>',
            f'<path d="M{x:.1f} {y-5.8:.1f}l5.6 10h-11.2z" fill="#593c1d" {s}/>', f'<path d="M{x:.1f} {y-6:.1f}l6 6-6 6-6-6z" fill="#b18558" {s}/>'][f]

def year_labels(years, x0, step, y):
    every = max(1, math.ceil(15 / step))
    stagger = 16 if step < 28 else 0
    return [T(x0 + step * (i + .5), y + (i // every % 2) * stagger, f"’{yr % 100:02d}", 12, "middle") for i, yr in enumerate(years) if i % every == 0]

def scatter(folder, spec, label):
    require(spec, ("data", "title", "groups"), label)
    groups = spec["groups"]
    if len(groups) > 4: lib.fail(f"{label}: at most 4 groups")
    rows = data_file(folder, spec["data"], ("name", "group", "year"), label)
    bad = sorted({r["group"] for r in rows} - set(groups))
    if bad: lib.fail(f"{spec['data']}: groups not listed: {', '.join(bad)}")
    pts = [r for r in rows if isinstance(r.get("value"), (int, float))]
    if not pts: lib.fail(f"{spec['data']}: no numeric 'value'")
    low, high = min(r["value"] for r in pts), max(r["value"] for r in pts)
    span = (high - low) or abs(high) or 1
    base = 10 ** math.floor(math.log10(span / 4))
    step = next(base * m for m in (1, 2, 2.5, 5, 10) if base * m >= span / 4)
    lo, hi = math.floor(low / step) * step, math.ceil(high / step) * step
    if hi == lo: hi = lo + step
    years = list(range(min(r["year"] for r in pts), max(r["year"] for r in pts) + 1))
    if len(years) > 40: lib.fail(f"{spec['data']}: more than 40 years")
    sx = 450 / len(years)
    Y = lambda v: 20 + (hi - v) * 330 / (hi - lo)
    unit = spec.get("unit", "")
    out = []
    for i in range(round((hi - lo) / step) + 1):
        v = lo + i * step
        out.append(f'<line x1="62" x2="515" y1="{Y(v):.1f}" y2="{Y(v):.1f}" stroke="#d8b99c" stroke-dasharray="2 4"/>' + T(56, Y(v) + 4, f"{v:g}{unit}", 12, "end"))
    out += year_labels(years, 62, sx, 370)
    seen, width = {}, min(11, sx / 4.5)
    for r in pts:
        i = groups.index(r["group"])
        n = seen[(i, r["year"])] = seen.get((i, r["year"]), 0) + 1
        x = 62 + sx * (r["year"] - years[0] + .5) + (i - (len(groups) - 1) / 2) * width + (n % 3 - 1) * min(2.6, width / 4)
        out.append(mark(i, x, Y(r["value"])))
    for i, g in enumerate(groups): out.append(mark(i, 70 + i * 118, 404) + T(81 + i * 118, 408, g, 12.5, fit=100))
    return f'<div><h3>{esc(spec["title"])}</h3>{svg(530, 418, "".join(out), spec["title"])}<p class="src">{len(pts)} of {len(rows)} rows report this score.</p></div>'

def per_year(folder, spec, label):
    require(spec, ("data", "title"), label)
    items = data_file(folder, spec["data"], ("name", "year"), label)
    split = spec.get("highlight")  # {"min_tags": 2, "label": "...", "other": "..."}
    if split: require(split, ("min_tags", "label", "other"), f"{label} highlight")
    years = list(range(min(d["year"] for d in items), max(d["year"] for d in items) + 1))
    if len(years) > 40: lib.fail(f"{spec['data']}: more than 40 years")
    count = {y: sum(d["year"] == y for d in items) for y in years}
    marked = {y: sum(d["year"] == y and len(d.get("tags", [])) >= split["min_tags"] for d in items) for y in years} if split else {}
    step, unit = min(40, 440 / len(years)), 270 / max(count.values())
    out = []
    for i, y in enumerate(years):
        x, h = 20 + i * step, count[y] * unit
        out.append(f'<rect x="{x+1:.1f}" y="{330-h:.1f}" width="{step*.78:.1f}" height="{h:.1f}" fill="#ebd3be" stroke="#b18558"/>')
        if split: out.append(f'<rect x="{x+1:.1f}" y="{330-marked[y]*unit:.1f}" width="{step*.78:.1f}" height="{marked[y]*unit:.1f}" fill="#593c1d"/>')
        if count[y] and step >= 15: out.append(T(x + 1 + step * .39, 323 - h, count[y], 12.5, "middle", 700))
    out += year_labels(years, 20, step, 348)
    if split:
        out.append('<rect x="20" y="394" width="12" height="12" fill="#593c1d"/>' + T(38, 405, split["label"], 12.5, fit=190)
                   + '<rect x="240" y="394" width="12" height="12" fill="#ebd3be" stroke="#b18558"/>' + T(258, 405, split["other"], 12.5, fit=200))
    else: out.append(T(20, 405, f"most in one year: {max(count.values())}", 12.5))
    return f'<div><h3>{esc(spec["title"])}</h3>{svg(470, 418, "".join(out), spec["title"])}</div>'

def trend(folder, page, label):
    require(page, ("takeaway", "source"), label)
    parts = []
    if page.get("scores"): parts.append(scatter(folder, page["scores"], label + " scores"))
    if page.get("counts"): parts.append(per_year(folder, page["counts"], label + " counts"))
    if not parts: lib.fail(f"{label}: needs 'scores', 'counts' or both")
    return f'<div class="two sets{" one" if len(parts) == 1 else ""}">{"".join(parts)}</div><div class="so">{esc(page["takeaway"])}</div>'

# ---------- the other page types ----------
def cards(page, label):
    xs = rows_of(page, "cards", ("name", "source"), label, 10)
    def items(x, key, cls): return f'<ul class="{cls}">' + "".join(f"<li>{esc(v)}</li>" for v in x[key]) + "</ul>" if x.get(key) else ""
    body = ""
    for x in xs:
        if not (x.get("pros") or x.get("cons") or x.get("points")): lib.fail(f"{label} '{x['name']}': needs pros, cons or points")
        group = f'<span class="eyebrow">{esc(x["group"])}</span>' if x.get("group") else ""
        body += f'<div class="card mod">{group}<h3>{esc(x["name"])}</h3>{items(x, "points", "plain")}{items(x, "pros", "pro")}{items(x, "cons", "con")}</div>'
    cols = len(xs) if len(xs) <= 4 else 3 if len(xs) <= 6 else 4 if len(xs) <= 8 else 5
    return f'<div class="mods" style="grid-template-columns:repeat({cols},1fr)">{body}</div>'

def frontier(page, label):
    d = "".join(f'<div class="card"><h3>{esc(x["name"])}</h3><p><b>Gap.</b> {esc(x["gap"])}</p><p><b>Direction.</b> {esc(x["next"])}</p><span class="src">[{esc(x["source"])}]</span></div>'
                for x in rows_of(page, "directions", ("name", "gap", "next", "source"), label, 6))
    routes = ""
    if page.get("routes"):
        routes = '<table class="routes">' + "".join(f'<tr><th>{esc(r["goal"])}</th><td>' + " → ".join(f'<span class="pill">{esc(s)}</span>' for s in r["steps"]) + "</td></tr>"
                                                    for r in rows_of(page, "routes", ("goal", "steps"), label, 4)) + "</table>"
    return f'<div class="dirs">{d}</div>{routes}'

TYPES = ("cards", "tree", "grid", "links", "combos", "sets", "trend", "frontier", "recall")

def body_of(folder, page, label, roots):
    kind = page["type"]
    if kind == "cards": return cards(page, label), ""
    if kind == "tree":
        require(page, ("root", "source"), label)
        roots.append(page["root"])
        return f'<div class="treebox">{tree(page["root"])[0]}</div>', ""
    if kind == "grid": return grid(page, label), ""
    if kind == "links":
        gs = page.get("graphs", [])
        if not 0 < len(gs) <= 2: lib.fail(f"{label}: needs 1 or 2 graphs")
        require(page, ("source",), label)
        return f'<div class="two{" one" if len(gs) == 1 else ""}">' + "".join(graph(g, f"arr{len(roots)}{i}{label.split()[-1]}") for i, g in enumerate(gs)) + "</div>", ""
    if kind == "combos": return combos(page, label), ""
    if kind == "sets": return sets(folder, page, label), ""
    if kind == "trend": return trend(folder, page, label), ""
    if kind == "frontier": return frontier(page, label), ""
    if not roots: lib.fail(f"{label}: put a tree page before the recall page")
    drawing, answers = tree(roots[-1], blank=True)
    if not answers: lib.fail(f'{label}: mark some tree nodes with "blank": true')
    return f'<div class="treebox small">{drawing}</div>', '<p class="answers flip">' + esc(" · ".join(f"({i}) {a}" for i, a in enumerate(answers, 1))) + "</p>"

def build(folder):
    meta = lib.layer(folder, "kb")["meta"]
    p = lib.layer(folder, "map")
    if '"TODO"' in json.dumps(p): lib.fail("map.json still contains TODO")
    require(p, ("question", "scope", "pages"), "map.json")
    require(p["scope"], ("in", "out"), "map.json scope")
    for side in ("in", "out"):
        if len(p["scope"][side]) > 6 or any(not (isinstance(x, list) and len(x) == 2 and all(x)) for x in p["scope"][side]):
            lib.fail(f"scope.{side}: up to 6 pairs of [statement, source]")
    if not 0 < len(p["pages"]) <= 11: lib.fail("map.json: 1 to 11 pages")
    sheets, roots = [], []
    for i, page in enumerate(p["pages"], 2):
        require(page, ("type", "eyebrow", "title", "lead"), f"page {i}")
        if page["type"] not in TYPES: lib.fail(f"page {i}: type must be one of {', '.join(TYPES)}")
        body, tail = body_of(folder, page, f"page {i}", roots)
        note = page.get("note") or (page.get("source") if page["type"] != "recall" else "")
        if page.get("note") and page.get("source"): note = f'{page["note"]} Source: {page["source"]}'
        sheets.append(f'<div class="top"><span class="eyebrow">{i:02d} · {esc(page["eyebrow"])}</span><h1>{esc(page["title"])}</h1><p class="lead">{esc(page["lead"])}</p></div>{body}'
                      + (f'<p class="note">{esc(note)}</p>' if note else "") + tail)
    side = lambda xs: "<ul>" + "".join(f'<li>{esc(a)} <span class="src">[{esc(b)}]</span></li>' for a, b in xs) + "</ul>"
    contents = "".join(f'<li><b>{i}</b><span>{esc(x["eyebrow"])}</span></li>' for i, x in enumerate(p["pages"], 2))
    cover = (lib.header(meta["title"], meta["byline"], "Survey map", esc)
             + f'<div class="gist"><span class="eyebrow">The question this survey answers</span>{esc(p["question"])}</div>'
             + f'<div class="two"><div class="card in"><h3>Inside the map</h3>{side(p["scope"]["in"])}</div><div class="card"><h3>Outside or only at the edge</h3>{side(p["scope"]["out"])}</div></div>'
             + f'<ol class="route">{contents}</ol>')
    sheets.insert(0, cover)
    foot = lambda i: f'<span class="mark"></span><span>{esc(lib.identity()[0])} · {lib.DISCLAIMER} Source: {esc(meta["source"])} · {esc(meta["date"])}</span><span>{i} / {len(sheets)}</span>'
    html = "".join(f'<div class="sheet"><div class="content">{s}</div><div class="folio">{foot(i)}</div></div>' for i, s in enumerate(sheets, 1))
    return lib.write_page(folder, "map", "Survey map: " + meta["short"], html, ("map",), minpt=7.4, pages=len(sheets))
