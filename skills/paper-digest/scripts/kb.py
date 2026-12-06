#!/usr/bin/env python3
"""Work with the shared knowledge file without loading all of it.
  kb.py check <folder>                 validate kb.json and say which outputs it can already make
  kb.py keys <folder>                  list what is in it, with sizes
  kb.py get <folder> <ref> [ref...]    print only those parts, compactly, e.g. kb.math kb.terms[0:3]
  kb.py new <folder> <explain|math|code|map>   write a skeleton to fill in (never overwrites)"""
import json, sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
import lib

CORE = ("meta", "facts", "bottomline", "problem", "contributions", "terms", "limits")
SHEET = ("figure_caption", "reopen")  # the one-page summary and poster need only these on top of the core; every other part is optional
OPTIONAL = ("method", "math", "data", "side", "comparisons", "lineage")
S = "TODO"
TABLE = {"title": S, "head": [S], "rows": [[S]], "mark": [], "note": S}
QA = {"q": S, "a": S}
CALC = {"title": S, "kind": "toy", "question": S, "lines": [{"id": S, "label": S, "expr": "1+1", "dp": 0}], "so_what": S}
SKELETON = {
 "explain": {"gist": S, "story": {"title": S, "paragraphs": [S]}, "analogy": {"title": S, "story": [S], "maps": [[S, S]], "breaks": [S]},
   "basics": [{"name": S, "plain": S, "analogy": S, "numbers": S, "in_paper": S}], "steps": [{"title": S, "plain": S, "why": S, "figure": "step1.svg", "caption": S}],
   "calcs": [CALC, {**CALC, "kind": "toy", "mathml": "$kb.math[0].mathml", "symbols": "$kb.math[0].symbols", "source": "$kb.math[0].source"}],
   "results": {"intro": S, "unit": S, "max": "100", "where": S, "series": [{"name": S}, {"name": S, "ours": True}], "rows": [{"label": S, "values": ["factid", "factid"]}], "takeaway": S},
   "confusions": [{"myth": S, "truth": S}], "limits": "$kb.limits", "quiz": [{"q": S, "a": S}], "words": ["...$kb.terms", {"word": S, "plain": S}], "next": [S]},
 "math": {"question": S, "plan": [S], "notation": [[S, S, S]],
   "sections": [{"title": S, "need": S, "mathml": "$kb.math[0].mathml", "status": "paper", "source": "$kb.math[0].source", "symbols": [[S, S]], "words": S,
     "steps": [{"mathml": "<math><mi>x</mi></math>", "why": S}], "example": {"setup": S, "calc": CALC, "tables": [TABLE]}, "trap": S, "try": QA}],
   "walkthrough": {"title": S, "setup": S, "parts": [{"title": S, "setup": S, "calc": CALC, "tables": [TABLE]}]}, "assumptions": [S]},
 "map": {"question": S, "scope": {"in": [[S, S]], "out": [[S, S]]}, "pages": [
   {"type": "cards", "eyebrow": S, "title": S, "lead": S, "cards": [{"name": S, "group": S, "pros": [S], "cons": [S], "source": S}]},
   {"type": "tree", "eyebrow": S, "title": S, "lead": S, "source": S, "root": {"name": S, "children": [{"name": S, "blank": True}, {"name": S}]}},
   {"type": "grid", "eyebrow": S, "title": S, "lead": S, "columns": [S], "rows": [{"name": S, "source": S, "cells": {S: S}}]},
   {"type": "links", "eyebrow": S, "title": S, "lead": S, "source": S, "graphs": [{"title": S, "nodes": [{"name": "A", "x": 90, "y": 60}, {"name": "B", "x": 380, "y": 200}], "links": [{"from": "A", "to": "B", "label": S, "source": S}]}]},
   {"type": "combos", "eyebrow": S, "title": S, "lead": S, "columns": [S], "rows": [{"on": [S], "note": S, "source": S}]},
   {"type": "sets", "eyebrow": S, "title": S, "lead": S, "source": S, "data": "items.json", "noun": S, "venn": {"keys": [S, S, S], "names": [S, S, S]}, "short": {}},
   {"type": "trend", "eyebrow": S, "title": S, "lead": S, "source": S, "takeaway": S, "scores": {"data": "scores.json", "title": S, "unit": "%", "groups": [S]}, "counts": {"data": "items.json", "title": S}},
   {"type": "frontier", "eyebrow": S, "title": S, "lead": S, "source": S, "directions": [{"name": S, "gap": S, "next": S, "source": S}], "routes": [{"goal": S, "steps": [S]}]},
   {"type": "recall", "eyebrow": S, "title": S, "lead": S}]},
 "code": {"overview": S, "shapes": {**CALC, "kind": "ours"},
   "modules": [{"id": "M1", "name": S, "shape": S, "purpose": S, "basis": S, "depends_on": [], "inputs": S, "outputs": S, "how": [S], "lang": "python", "sketch": "x = 0  # TODO",
     "example": {"setup": S, "calc": CALC, "tables": [TABLE]}, "watch_out": S, "try": QA}],
   "training": {"intro": S, "tables": [TABLE], "calc": CALC, "lang": "python", "sketch": "x = 0  # TODO"},
   "libraries": [{"name": S, "why": S}], "datasets": [{"name": S, "size": S, "access": S}], "compute": {**CALC, "kind": "ours"}, "gaps": [{"what": S, "choice": S, "basis": S}], "order": [S]}}

def main(a):
    if len(a) < 2: sys.exit(__doc__)
    cmd, folder = a[0], Path(a[1]).resolve()
    if cmd == "new":
        if len(a) != 3 or a[2] not in SKELETON: sys.exit(__doc__)
        path = folder / f"{a[2]}.json"
        if path.exists(): lib.fail(f"{path.name} already exists")
        folder.mkdir(parents=True, exist_ok=True)
        path.write_text(json.dumps(SKELETON[a[2]], indent=1), encoding="utf-8")
        print(f"wrote {path.name}: replace every TODO, repeat list items as needed" + (", delete page types you do not need" if a[2] == "map" else ""))
    elif cmd == "get":
        for ref in a[2:]: print(json.dumps(lib.resolve("$" + ref.lstrip("$"), folder), ensure_ascii=False, separators=(",", ":")))
    elif cmd == "keys":
        for k, v in lib.layer(folder, "kb").items(): print(f"kb.{k}: {len(v) if isinstance(v, (list, dict)) else 'text'}, {len(json.dumps(v))} characters")
    elif cmd == "check":
        kb = lib.layer(folder, "kb")
        err = []
        lib.need(err, kb, CORE, "kb.json")
        lib.need(err, kb.get("meta", {}), ("title", "short", "byline", "date", "source"), "meta")
        if err: lib.fail(err)
        lib.merged_facts(kb, {})
        if "TODO" in json.dumps(kb): lib.fail("kb.json still contains TODO")
        missing = [k for k in SHEET if not kb.get(k)]
        idea = (folder / "figures" / "idea.svg").exists()
        print("kb.json ok. Ready for: explain, math, code, map" + (", onepager, poster" if not missing and idea else ""))
        if missing or not idea: print("for onepager and poster also add:", ", ".join(missing + ([] if idea else ["figures/idea.svg"])))
        extra = [k for k in OPTIONAL if not kb.get(k)]
        if extra: print("optional parts the summary and poster will leave out (add only those the paper has):", ", ".join(extra))
    else: sys.exit(__doc__)

if __name__ == "__main__": main(sys.argv[1:])
