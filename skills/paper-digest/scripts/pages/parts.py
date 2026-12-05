"""Blocks shared by the mathematics and code companions."""
from html import escape
import lib

def table(spec, calc, t, label):
    """Cells: text, {{factid}}, or "=id" to print a checked calculation result."""
    if not spec.get("rows"): lib.fail(f"{label}: a table needs rows")
    def cell(v):
        v = str(v)
        if v.startswith("="):
            if v[1:] not in calc.shown: lib.fail(f"{label}: {v} is not a calculation line or numeric fact shown earlier")
            return escape(calc.shown[v[1:]])
        return t(v)
    marks = set(spec.get("mark", []))
    head = "<tr>" + "".join(f"<th>{t(h)}</th>" for h in spec["head"]) + "</tr>" if spec.get("head") else ""
    rows = "".join("<tr>" + "".join(f'<td{" class=hit" if f"{r},{c}" in marks else ""}>{cell(v)}</td>' for c, v in enumerate(row)) + "</tr>" for r, row in enumerate(spec["rows"]))
    cap = f"<h4>{t(spec['title'])}</h4>" if spec.get("title") else ""
    note = f'<p class="src">{t(spec["note"])}</p>' if spec.get("note") else ""
    return f'<div class="tbl">{cap}<table class="{"grid" if spec.get("grid") else "data"}">{head}{rows}</table>{note}</div>'

def example(spec, calc, t, folder, label):
    """One practical example as a list of unsplittable blocks: set-up, calculation, tables, drawing."""
    out = []
    head = (f"<h3>{t(spec['title'])}</h3>" if spec.get("title") else "") + (f"<p>{t(spec['setup'])}</p>" if spec.get("setup") else "")
    if spec.get("calc"): out.append(calc.card(spec["calc"]))
    out += [table(x, calc, t, label) for x in spec.get("tables", [])]
    if spec.get("figure"): out.append(lib.figure(folder, spec["figure"], spec.get("caption"), t))
    if head: out[:1] = [head + (out[0] if out else "")]  # a heading never ends a page on its own
    return out

def attempt(x, t, answers, tag):
    answers.append(f"<b>{escape(tag)}.</b> {t(x['a'])}")
    return f'<div class="try"><span class="eyebrow">Try it · {escape(tag)}</span>{t(x["q"])}</div>'

def answers(b, items):
    if items: b.add("answers", '<div class="answers"><h3>Answers</h3><ul>' + "".join(f"<li>{x}</li>" for x in items) + "</ul></div>")

def close(b, t, meta, note):
    src = f'<div class="sources"><h3>Where the paper’s numbers come from</h3><dl>{t.sources()}</dl></div>' if t.used else ""
    b.add("close", src + lib.footer(meta, note))
