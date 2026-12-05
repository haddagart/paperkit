#!/usr/bin/env python3
"""handover.py <paper folder> [--full] [--slug name] [--install <paperframe folder>]
Turns what PaperKit already knows into a prepared PaperFrame briefing and brand files. Runs nothing from PaperFrame.
  without --install: writes <paper folder>/out/video/handover/
  with --install:    also copies them into <paperframe>/papers/<slug>/ (after `bin/paperframe new`); never overwrites"""
import json, re, shutil, sys
from pathlib import Path
HERE = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(HERE.parent / "paper-digest" / "scripts"))
import lib

def main(a):
    if not a or a[0].startswith("-"): sys.exit(__doc__)
    folder, full, slug, into = Path(a[0]).resolve(), False, None, None
    rest = a[1:]
    while rest:
        k = rest.pop(0)
        if k == "--full": full = True
        elif k in ("--slug", "--install") and rest:
            if k == "--slug": slug = rest.pop(0)
            else: into = Path(rest.pop(0)).expanduser().resolve()
        else: sys.exit(__doc__)
    kb = lib.layer(folder, "kb")
    ex, mt, cd = (lib.layer(folder, n, required=False) for n in ("explain", "math", "code"))
    facts = lib.merged_facts(kb, ex)
    meta = kb["meta"]
    slug = slug or re.sub(r"[^a-z0-9]+", "-", meta["short"].lower()).strip("-")
    if not re.fullmatch(r"[a-z0-9][a-z0-9-]*", slug): lib.fail("slug must be lowercase letters, digits and dashes")

    def plain(s):
        def put(m):
            if m[1] not in facts: lib.fail(f"unknown fact id {{{{{m[1]}}}}}")
            return facts[m[1]]["value"]
        return re.sub(r"\{\{(\w+)\}\}", put, str(s)).replace("**", "").replace("|", "/").replace("\n", " ")
    bl = lambda xs: "\n".join(f"- {plain(x)}" for x in xs)

    def worked(calcs):  # recompute so the video only ever receives checked numbers
        calc, out = lib.Calculator(lib.Text(facts)), []
        for c in calcs:
            calc.card(c)
            rows = "; ".join(f'{plain(l["label"])} = {calc.shown[l["id"]]}' for l in c["lines"])
            tag = {"toy": "illustrative, mark it on screen", "ours": "our arithmetic", "paper": "from the paper: " + c.get("source", "")}[c["kind"]]
            out.append(f'- **{plain(c["title"])}** ({tag}): {rows}. {plain(c["so_what"])}')
        return "\n".join(out)

    arc = ([("cover", "What is this, and why care?", kb["bottomline"]), ("gap", "What was missing, and what did they set out to show?", kb["problem"]),
            ("approach", "What is different?", " ".join(kb["contributions"][:2])), ("findings", "What held, and what are the limits?", None)] if not full else
           [("cover", "What is this, and why care?", kb["bottomline"]), ("context", "What was the world like?", ex.get("story", {}).get("title", "from the introduction")),
            ("gap", "What was missing?", kb["problem"]), ("hypothesis", "What did they set out to show?", "take the line from the paper"),
            ("approach", "What is different?", " ".join(kb["contributions"][:2])), ("findings", "What did they find?", None), ("limits", "What does it not show?", " ".join(kb["limits"][:2]))])
    found = ex.get("results", {}).get("takeaway") or kb["contributions"][-1]
    table = "\n".join(f"| `{s}` | {q} | {plain(found if v is None else v)} |" for s, q, v in arc)

    md = [f'# Briefing — {meta["title"]}',
          "Prepared by PaperKit. **Draft:** the producer completes it under PaperFrame's own rules and checks every fact against the page images.",
          f'## Paper\n- {meta["byline"]}\n- Source: {meta["source"]}\n- Contribution in one sentence: {plain(kb["bottomline"])}',
          "## Rights\nNot decided here. Check the licence at intake, set `PAGES` accordingly, and write it in this section.",
          f'## Story answers ({"full arc" if full else "lite: 4 segments, 2:30–3:30"})\n| segment | question | draft answer |\n|---|---|---|\n{table}',
          "## Facts to verify (add the page number to each)\n| id | value | where |\n|---|---|---|\n" + "\n".join(f'| {i} | {plain(f["value"])} | {plain(f["where"])} |' for i, f in facts.items()),
          "## Terms (explain at first use)\n" + bl(f'{t["term"]}: {t["meaning"]}' for t in kb["terms"]),
          "## Equations (show only in approach, one at a time)\n" + bl(f'{m["name"]}: {m["reads"]} ({m["source"]})' for m in kb.get("math", [])[:3]),
          "## Limits (say them plainly)\n" + bl(kb["limits"])]
    style = ["## Explanation style (required)",
             "Teach a curious newcomer: concrete case first, rule second. One idea at a time. Calm, plain, never talking down.",
             "## Memory cues (required)\n- Pick ONE recurring object for the whole video and keep it on the desk; change it as the idea develops.\n- Every key idea gets a motion that means it (hidden things lift away, kept things stay, a score fills up).\n- Before a reveal, ask the question and pause 2 s.\n- `approach` builds the mechanism step by step in motion; no static list of boxes.\n- End `findings` by replaying the recurring object in one 10 s recap."]
    if ex:
        an = ex.get("analogy", {})
        if an: style.append(f'## Analogy (use it as the recurring object)\n{plain(an["title"])}. {" ".join(map(plain, an["story"]))}\nMapping:\n' + bl(f"{x} → {y}" for x, y in an["maps"]) + "\nSay where it breaks:\n" + bl(an["breaks"]))
        style.append("## Steps of the mechanism (animate in this order)\n" + bl(f'{s["title"]}: {s["plain"]}' + (f' [visual idea: {s["caption"]}]' if s.get("caption") else "") for s in ex.get("steps", [])))
        if ex.get("confusions"): style.append("## Likely confusions (address one or two)\n" + bl(f'Not "{c["myth"]}" but: {c["truth"]}' for c in ex["confusions"][:3]))
        picks = [c for c in ex.get("calcs", []) if c.get("kind") != "paper"][:2]
        if picks: style.append("## Worked numbers (checked; at most one per beat)\n" + worked(ex.get("calcs", [])[:3]))
    if mt: style.append("## From the mathematics companion\n" + bl(f'{s["title"]}: {s["words"]}' for s in mt.get("sections", [])[:4]))
    if cd: style.append("## From the code companion (shapes to show in approach)\n" + bl(f'{m["name"]}: {m["shape"]}' for m in cd.get("modules", [])))
    brand = ("## Brand (required, overrides the folio palette and desk)\n- Every scene: `import { brandDesk, loadSign, sign } from './_brand.js';` call `brandDesk(ctx)` instead of `desk(ctx)`.\n"
             "- `await loadSign(env.ep)` in setup; `sign(ctx)` on the cover and the end card.\n- No grain, paper texture or vignette. Use only `F.*` colours.\n"
             "- Colour key: F.blue = the paper's own term; F.red (deep brown) = what changed. Never rely on colour alone: add a label or a motion.\n"
             "- On the end card add: AI-drafted explanation, not by the paper's authors.\n- Copy this section into every segment prompt.")
    text = "\n\n".join(md + style + [brand]) + "\n"
    out = folder / "out" / "video" / "handover"
    (out / "scenes").mkdir(parents=True, exist_ok=True)
    (out / "briefing.md").write_text(text, encoding="utf-8")
    name, mark = lib.identity()
    js = (HERE / "assets" / "_brand.js").read_text(encoding="utf-8").replace('"__SIGNATURE__"', json.dumps(name))
    (out / "scenes" / "_brand.js").write_text(js, encoding="utf-8")
    brandfiles = ["_brand.js"]
    (out / "scenes" / "_mark.svg").unlink(missing_ok=True)
    if mark:
        shutil.copy(mark, out / "scenes" / "_mark.svg")
        brandfiles.append("_mark.svg")
    mode = "" if full else " --lite"
    req = (f'/paper-to-video <paper url>{mode}\n\nThe folder papers/{slug}/ already exists: use that slug and resume it. briefing.md there is a prepared draft from paperkit: '
           "do the intake rights decision (playbook step 1) and write it there, keep its story answers, explanation style, memory cues and Brand section, verify its facts against the page images, then complete it. Put the Brand section into every segment prompt.\n")
    (out / "request.md").write_text(req, encoding="utf-8")
    print(f"handover written to {out.relative_to(folder)}  (slug: {slug}, {'full' if full else 'lite'}, {len(text) // 4} tokens approx.)")
    used = [n for n, x in (("explain", ex), ("math", mt), ("code", cd)) if x]
    print("used: kb" + "".join(", " + n for n in used) + ("" if ex else "  — no explain.json: run paper-primer first for a much better video"))
    if into:
        if not (into / "bin" / "paperframe").is_file(): lib.fail(f"{into} does not look like a PaperFrame folder")
        dest = into / "papers" / slug
        if not (dest / "paper").is_dir(): lib.fail(f"prepare it first: bin/paperframe new {slug} <pdf url or local file>")
        pairs = [(out / "briefing.md", dest / "briefing.md"), *((out / "scenes" / n, dest / "scenes" / n) for n in brandfiles)]
        clash = [str(d.relative_to(into)) for _, d in pairs if d.exists()]
        if clash: lib.fail(f"already there, not overwriting: {', '.join(clash)}")
        for s, d in pairs: d.parent.mkdir(parents=True, exist_ok=True); shutil.copy(s, d)
        print(f"installed into papers/{slug}/; now send the text of request.md in PaperFrame")

if __name__ == "__main__": main(sys.argv[1:])
