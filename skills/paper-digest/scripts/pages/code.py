"""Code companion: a multi-page A4 PDF from code.json. Zero-shot: written from the paper; no repository, nothing run."""
import ast, json
from html import escape
import lib
from pages import explain, parts

NEVER = "Written from the paper’s description alone. No repository was opened or downloaded, and nothing was installed or run."

def sketch(m, label):
    code, lang = m.get("sketch", ""), m.get("lang", "python")
    if lang not in ("python", "pseudo"): lib.fail(f"{label}: lang must be python or pseudo")
    if code.count("\n") > 29: lib.fail(f"{label}: sketch over 30 lines; split the module")
    if lang == "python":
        try: ast.parse(code)  # parsed only, never executed
        except SyntaxError as x: lib.fail(f"{label}: sketch is not valid Python, line {x.lineno}: {x.msg}")
    tag = "Illustrative Python · syntax checked only, never run" if lang == "python" else "Pseudo-code · never run"
    return f'<p class="tag">{tag} · not the authors’ code</p><pre>{escape(code)}</pre>'

def validate(p):
    err = []
    lib.need(err, p, ("overview", "shapes", "modules", "training", "libraries", "datasets", "compute", "gaps"), "code.json")
    if err: lib.fail(err)
    for k in ("approach", "repo"):
        if k in p: err.append(f"{k}: code mode is always zero-shot; remove this key")
    seen = set()
    for m in p["modules"]:
        i = f"module {m.get('id', '?')}"
        lib.need(err, m, ("id", "name", "purpose", "basis", "inputs", "outputs", "shape", "how", "sketch", "example", "watch_out", "try"), i)
        if m.get("id") in seen: err.append(f"{i}: id used twice")
        err += [f"{i}: depends on {d}, which must come earlier" for d in m.get("depends_on", []) if d not in seen]
        seen.add(m.get("id"))
        if m.get("file") or m.get("show_lines"): err.append(f"{i}: do not point at repository files")
        if m.get("example") and not (m["example"].get("calc") or m["example"].get("tables")): err.append(f"{i}: the example needs a calc or a table with values")
        if m.get("try"): lib.need(err, m["try"], ("q", "a"), i + " try")
    if len(p["modules"]) < 4: err.append("at least 4 modules")
    lib.need(err, p["training"], ("intro", "tables"), "training")
    if len(p["gaps"]) < 2: err.append("gaps: at least 2 things the paper leaves to the implementer")
    for d in p["datasets"]: lib.need(err, d, ("name", "size", "access"), "dataset")
    for g in p["gaps"]: lib.need(err, g, ("what", "choice", "basis"), "gap")
    if err: lib.fail(err)

def build(folder):
    kb, p = lib.layer(folder, "kb"), lib.layer(folder, "code")
    validate(p)
    meta, t = kb["meta"], lib.Text(lib.merged_facts(kb, p))
    calc, ans, b = lib.Calculator(t), [], explain.Blocks(t)
    title = p.get("title") or f'{meta.get("short", meta["title"])}: the code, explained'
    byline = f'{meta["title"]} · {meta["byline"]}'
    b.add("top", lib.header(title, byline, "Code companion", t) + f'<div class="gist">{t(p["overview"])}</div><p class="never">{NEVER}</p>')
    flow = "".join(f'<li><b>{escape(m["id"])} · {t(m["name"])}</b><span>{t(m["shape"])}</span></li>' for m in p["modules"])
    b.section("map", "The whole pipeline at a glance", [f'<ol class="flow">{flow}</ol>'])
    b.section("shapes", "Follow the shapes", [calc.card(p["shapes"])])
    for n, m in enumerate(p["modules"], 1):
        after = f' · after {escape(", ".join(m["depends_on"]))}' if m.get("depends_on") else ""
        head = (f'<p>{t(m["purpose"])}</p><p class="src">Basis: {t(m["basis"])}{after}</p><div class="two"><div class="nums"><span class="eyebrow">Goes in</span>{t(m["inputs"])}</div>'
                f'<div class="like"><span class="eyebrow">Comes out</span>{t(m["outputs"])}</div></div>{explain.bullets(m["how"], t, "ol")}')
        items = [head, sketch(m, m["id"])]
        ex = {"title": "Worked example", **m["example"]}
        items += parts.example(ex, calc, t, folder, m["id"])
        items.append(f'<div class="warn"><b>Watch out.</b> {t(m["watch_out"])}</div>' + parts.attempt(m["try"], t, ans, m["id"]))
        b.section(m["id"], f'{m["id"]} · {m["name"]}', items)
    tr = p["training"]
    items = [f'<p>{t(tr["intro"])}</p>'] + parts.example({k: v for k, v in tr.items() if k in ("calc", "tables")}, calc, t, folder, "training")
    if tr.get("sketch"): items.append(sketch(tr, "training"))
    b.section("train", "Training and testing recipe", items)
    def rows(items, keys, head): return parts.table({"head": head, "rows": [[x.get(k, "") for k in keys] for x in items]}, calc, t, "resources")
    comp = p["compute"]
    b.section("res", "Libraries, data and compute", [rows(p["libraries"], ("name", "why"), ["Library", "Why"]),
              rows(p["datasets"], ("name", "size", "access"), ["Data", "Size", "Access"]), calc.card(comp)])
    b.section("gaps", "What you would still have to decide", [rows(p["gaps"], ("what", "choice", "basis"), ["Left open", "A reasonable choice", "Why"])])
    if p.get("order"): b.section("order", "If you ever build it, in this order", [explain.bullets(p["order"], t, "ol")])
    parts.answers(b, ans)
    parts.close(b, t, meta, NEVER)
    out = lib.write_page(folder, "code", title, b.html(), ("a4",), maxpages=18, minpt=8.4)
    (out.parent / "calcs.json").write_text(json.dumps(calc.log, indent=1, ensure_ascii=False), encoding="utf-8")
    return out
