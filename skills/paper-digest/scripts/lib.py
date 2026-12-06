"""Shared by every page builder: data layers, brand, figures, checked arithmetic, self-contained HTML."""
import ast, base64, json, math, operator, os, re, sys
from html import escape
from pathlib import Path

ASSETS = Path(__file__).resolve().parent.parent / "assets"
PALETTE = {"#101010", "#593c1d", "#7a5429", "#b18558", "#d8b99c", "#ebd3be", "#f5e0cf", "#fbf3ea", "#fff", "#ffffff"}
OWNER = "Abdelkader Haddag"

def identity():
    """Who signs the pages: $PAPERKIT_BRAND, ./.paperkit/brand.json or ~/.config/paperkit/brand.json, as {"name": ..., "mark": "file.svg"}.
    -> (signature, mark path or None). Unset: a tool credit, so nobody else's work looks signed by the maker."""
    places = [os.environ.get("PAPERKIT_BRAND"), Path.cwd() / ".paperkit" / "brand.json", Path.home() / ".config" / "paperkit" / "brand.json"]
    path = next((Path(p).expanduser() for p in places if p and Path(p).expanduser().is_file()), None)
    own = ASSETS / "brand" / "mark.svg"
    if not path: return f"Made with PaperKit by {OWNER}", own
    data = read_json(path)
    name = str(data.get("name", "")).strip()
    if not name: fail(f"{path}: needs a name")
    if data.get("mark"):
        mark = (path.parent / str(data["mark"])).expanduser()
        if mark.suffix.lower() != ".svg" or not mark.is_file(): fail(f"{path}: mark must be an existing .svg file")
        return name, mark
    return name, own if name == OWNER else None
DISCLAIMER = "Drafted with AI help; not by the paper’s authors. Please verify before citing."

def fail(errors):
    for x in [errors] if isinstance(errors, str) else errors: print("FAIL", x)
    sys.exit(1)

def need(errors, item, keys, label):
    for k in keys:
        if not item.get(k): errors.append(f"{label}: missing {k}")

# ---------- data layers: kb.json is read once; other files point into it ----------
def read_json(path):
    def unique(pairs):
        keys = [k for k, _ in pairs]
        twice = sorted({k for k in keys if keys.count(k) > 1})
        if twice: fail(f"{path.name}: key used twice: {', '.join(twice)}")
        return dict(pairs)
    if not path.exists(): fail(f"missing {path.name} in {path.parent}")
    try: return json.loads(path.read_text(encoding="utf-8"), object_pairs_hook=unique)
    except json.JSONDecodeError as x: fail(f"{path.name}: not valid JSON, line {x.lineno}: {x.msg}")

REF = re.compile(r"^\$([a-z]+)((?:\.\w+|\[-?\d*:?-?\d*\])*)$")

def resolve(value, folder, depth=0):
    """'$kb.terms[0:5]' becomes that value; inside a list, '...$kb.limits' is spliced in."""
    if depth > 12: fail("references go in a circle")
    if isinstance(value, dict): return {k: resolve(v, folder, depth) for k, v in value.items()}
    if isinstance(value, list):
        out = []
        for v in value:
            if isinstance(v, str) and v.startswith("...$"): out += resolve(v[3:], folder, depth)
            else: out.append(resolve(v, folder, depth))
        return out
    m = REF.match(value) if isinstance(value, str) else None
    if not m: return value
    node = read_json(folder / f"{m[1]}.json")
    for part in re.findall(r"\.\w+|\[[^\]]*\]", m[2]):
        try:
            if part[0] == ".": node = node[int(part[1:])] if isinstance(node, list) else node[part[1:]]
            elif ":" in part:
                a, b = part[1:-1].split(":")
                node = node[int(a) if a else None:int(b) if b else None]
            else: node = node[int(part[1:-1])]
        except (KeyError, IndexError, ValueError, TypeError): fail(f"reference {value} points to nothing")
    return resolve(node, folder, depth + 1)

def layer(folder, name, required=True):
    path = folder / f"{name}.json"
    if not path.exists() and not required: return {}
    return resolve(read_json(path), folder)

def merged_facts(kb, own):
    twice = set(kb.get("facts", {})) & set(own.get("facts", {}))
    if twice: fail(f"fact ids defined in two files: {', '.join(sorted(twice))}")
    facts = {**kb.get("facts", {}), **own.get("facts", {})}
    for i, f in facts.items():
        if not (f.get("value") and f.get("where")): fail(f"fact {i}: needs value and where")
    return facts

class Text:
    """Escape text; **bold**; {{id}} inserts a sourced number."""
    def __init__(self, facts): self.facts, self.used = facts, set()
    def __call__(self, s):
        s = escape(str(s), quote=False)
        s = re.sub(r"\*\*(.+?)\*\*", r"<b>\1</b>", s)
        def put(m):
            if m[1] not in self.facts: fail(f"unknown fact id {{{{{m[1]}}}}}")
            self.used.add(m[1])
            return f'<span data-fact="{m[1]}">{escape(self.facts[m[1]]["value"])}</span>'
        return re.sub(r"\{\{(\w+)\}\}", put, s)
    def sources(self):
        by = {}
        for i, f in self.facts.items():
            if i in self.used: by.setdefault(f["where"], []).append(escape(f["value"]))
        return "".join(f"<div><dt>{escape(w)}</dt><dd>{' · '.join(dict.fromkeys(v))}</dd></div>" for w, v in by.items())

def figure_svg(folder, name):
    if not re.fullmatch(r"[\w-]+\.svg", name): fail(f"figure name {name!r} must be a plain .svg file name")
    path = folder / "figures" / name
    if not path.exists(): fail(f"missing figures/{name}")
    svg = path.read_text(encoding="utf-8")
    off = sorted({c.lower() for c in re.findall(r"#[0-9a-fA-F]{3,8}\b", re.sub(r"url\(#[\w-]+\)", "", svg))} - PALETTE)
    if off: fail(f"{name}: colour outside the brand palette: {', '.join(off)}")
    if re.search(r"<script|<image|<foreignObject|\son\w+=|href=\s*[\"']https?:", svg, re.I): fail(f"{name}: plain drawing elements only")
    return svg

def figure(folder, name, caption, t):
    if not caption: fail(f"{name}: needs a caption")
    return f"<figure>{figure_svg(folder, name)}<figcaption>{t(caption)}</figcaption></figure>"

def mathml(x, label):
    if not x.startswith("<math") or not x.endswith("</math>") or re.search(r"<script|<img|\son\w+=|href=", x, re.I):
        fail(f"{label}: mathml must be one plain <math> element")
    return x

# ---------- checked arithmetic: only numbers, never arbitrary code ----------
OPS = {ast.Add: operator.add, ast.Sub: operator.sub, ast.Mult: operator.mul, ast.Div: operator.truediv, ast.Pow: operator.pow}

def evaluate(n, names):
    if isinstance(n, ast.Expression): return evaluate(n.body, names)
    if isinstance(n, ast.Constant) and type(n.value) in (int, float): return n.value
    if isinstance(n, ast.Name): return names[n.id]
    if isinstance(n, ast.UnaryOp) and isinstance(n.op, ast.USub): return -evaluate(n.operand, names)
    if isinstance(n, ast.BinOp) and type(n.op) in OPS:
        a, b = evaluate(n.left, names), evaluate(n.right, names)
        if isinstance(n.op, ast.Pow) and abs(b) > 20: raise ValueError("exponent too large")
        return OPS[type(n.op)](a, b)
    if isinstance(n, ast.Call) and isinstance(n.func, ast.Name) and n.func.id in ("sqrt", "round") and len(n.args) == 1:
        return {"sqrt": math.sqrt, "round": round}[n.func.id](evaluate(n.args[0], names))
    raise ValueError("only numbers, names, + - * / **, brackets, sqrt() and round() are allowed")

def show(expr, shown):
    """The printed arithmetic is generated from the checked expression, so the two cannot differ."""
    out, prev = [], ""
    for t in re.findall(r"\*\*|[A-Za-z_]\w*|\d+\.?\d*|\S", expr):
        if t in "*/+" and len(t) == 1: out.append({"*": " × ", "/": " ÷ ", "+": " + "}[t])
        elif t == "-": out.append(" − " if prev and (prev[-1].isalnum() or prev in (")", "_")) else "−")
        elif t == "**": out.append("^")
        elif t == "sqrt": out.append("√")
        elif t in shown: out.append(f"({shown[t]})" if shown[t].startswith("−") else shown[t])
        elif re.fullmatch(r"\d{4,}", t): out.append(f"{int(t):,}")
        else: out.append(t)
        prev = t
    return re.sub(r"\^(\d+)", lambda m: m[1].translate(str.maketrans("0123456789", "⁰¹²³⁴⁵⁶⁷⁸⁹")), "".join(out))

KINDS = {"paper": "From the paper", "ours": "Our arithmetic on the paper’s numbers", "toy": "Toy example, made-up numbers"}

class Calculator:
    def __init__(self, t):
        self.t, self.names, self.shown, self.log = t, {}, {}, []
        for i, f in t.facts.items():
            try: self.names[i], self.shown[i] = float(f["value"].replace(",", "").rstrip("%× ")), f["value"]
            except ValueError: pass
    def card(self, c):
        label = f"calc {c.get('title', '?')}"
        errors = []
        need(errors, c, ("title", "kind", "question", "lines", "so_what"), label)
        if errors: fail(errors)
        if c["kind"] not in KINDS: fail(f"{label}: kind must be paper, ours or toy")
        if c["kind"] == "paper" and not c.get("source"): fail(f"{label}: a paper calculation needs a source")
        lines = []
        for ln in c["lines"]:
            if not all(k in ln for k in ("id", "label", "expr", "dp")): fail(f"{label}: every line needs id, label, expr and dp")
            if ln["id"] in self.names: fail(f"calc line id {ln['id']!r} is already used")
            try:
                tree = ast.parse(ln["expr"], mode="eval")
                value = evaluate(tree, self.names)
            except KeyError as x: fail(f"calc {ln['id']}: unknown name {x}")
            except (ValueError, SyntaxError, ZeroDivisionError, OverflowError) as x: fail(f"calc {ln['id']}: {x}")
            result = f"{value:,.{ln['dp']}f}".replace("-", "−")
            if "expect" in ln and ln["expect"] != result: fail(f"calc {ln['id']}: expected {ln['expect']}, the arithmetic gives {result}")
            self.t.used |= {n.id for n in ast.walk(tree) if isinstance(n, ast.Name) and n.id in self.t.facts}
            expr = show(ln["expr"], self.shown)
            rel = "=" if abs(value - round(value, ln["dp"])) < 1e-9 else "≈"
            self.names[ln["id"]], self.shown[ln["id"]] = round(value, ln["dp"]), result  # later lines use the printed number
            unit = f' {escape(ln["unit"])}' if ln.get("unit") else ""
            lines.append(f'<li><span class="what">{self.t(ln["label"])}</span><span class="sum">{escape(expr)} {rel} <b>{result}{unit}</b></span></li>')
            self.log.append({"id": ln["id"], "expr": ln["expr"], "result": result})
        eq = ""
        if c.get("mathml"):
            if not (c.get("symbols") and c.get("source")): fail(f"{label}: an equation needs symbols and a source")
            eq = f'<div class="eq">{mathml(c["mathml"], label)}</div>' + symbols(c["symbols"], self.t)
        tag = "The paper’s equation, with made-up numbers" if c["kind"] == "toy" and c.get("mathml") else KINDS[c["kind"]]
        src = f' · {escape(c["source"])}' if c.get("source") else ""
        return (f'<div class="calc {c["kind"]}"><h3>{self.t(c["title"])}</h3><p class="tag">{tag}{src}</p><p>{self.t(c["question"])}</p>{eq}'
                f'<ol>{"".join(lines)}</ol><p class="so"><b>So what?</b> {self.t(c["so_what"])}</p></div>')

def symbols(pairs, t):
    return '<dl class="symbols">' + "".join(f"<dt>{t(k)}</dt><dd>{t(v)}</dd>" for k, v in pairs) + "</dl>"

# ---------- brand and output ----------
def css(*names):
    def inline(m):
        p = ASSETS / m[1]
        if not p.exists(): return 'url("data:,")'
        kind = {"woff2": "font/woff2", "woff": "font/woff", "ttf": "font/ttf", "png": "image/png", "svg": "image/svg+xml"}[p.suffix[1:]]
        return f'url("data:{kind};base64,{base64.b64encode(p.read_bytes()).decode()}")'
    text = "".join((ASSETS / f"{n}.css").read_text(encoding="utf-8") for n in ("brand",) + names)
    text = re.sub(r'url\("((?:fonts|brand)/[^"]+)"\)', inline, text)
    mark = identity()[1]
    if mark is None: text += ".mark{display:none!important}"
    elif mark != ASSETS / "brand" / "mark.svg":
        text += f'.mark{{background-image:url("data:image/svg+xml;base64,{base64.b64encode(mark.read_bytes()).decode()}")!important}}'
    return text

def header(title, byline, eyebrow, t):
    return (f'<header><div class="wings"></div><div class="clay sphere"></div><div class="signature"><span class="mark"></span><span>{eyebrow}</span></div>'
            f'<h1>{t(title)}</h1><p class="meta">{t(byline)}</p></header>')

def footer(meta, extra=""):
    return (f'<footer><div class="zigzag"></div><div class="clay pyramid"></div><div class="signature"><span class="mark"></span><span>{escape(identity()[0])}</span></div>'
            f'<p>{DISCLAIMER} {extra} Source: {escape(meta["source"])} · {escape(meta["date"])}</p></footer>')

def write_page(folder, mode, title, body, styles, filename="page.html", **data):
    attrs = "".join(f' data-{k}="{v}"' for k, v in data.items())
    js = (ASSETS / "page.js").read_text(encoding="utf-8")
    html = (f'<!doctype html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width"><title>{escape(title)}</title>'
            f'<style>{css(*styles)}</style></head><body data-mode="{mode}"{attrs}>{body}<script>{js}</script></body></html>')
    out = folder / "out" / mode
    out.mkdir(parents=True, exist_ok=True)
    (out / filename).write_text(html, encoding="utf-8")
    return out / filename
