#!/usr/bin/env python3
"""Builds the installable packages from this repository. Python standard library only.
  python3 tools/build.py [--out dist] [--check] [--render] [--tag v1.2.3]"""
import argparse, gzip, hashlib, io, json, re, shutil, subprocess, sys, tarfile, tempfile, zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
ROUTER_DESCRIPTION = ("PaperKit: understand a research paper. One-page summary, beginner primer, worked maths, "
                      "code walkthrough, survey map, poster or video hand-off. Use for any paper, review or survey, as PDF or link.")

def die(msg): sys.exit(f"build: {msg}")

def files(folder):
    """Every shippable file under a folder, as {relative posix path: bytes}."""
    skip = {"__pycache__", ".DS_Store", "out", ".paperkit"}
    return {p.relative_to(ROOT).as_posix(): p.read_bytes() for p in sorted((ROOT / folder).rglob("*"))
            if p.is_file() and not skip & set(p.relative_to(ROOT).parts) and p.suffix != ".pyc"}

def manifest(path):
    return json.loads((ROOT / path).read_text(encoding="utf-8"))

def version(tag):
    found = {p: manifest(p).get("version") for p in (".claude-plugin/plugin.json", "gemini-extension.json", "package.json")}
    if len(set(found.values())) != 1: die(f"versions differ: {found}")
    v = found["package.json"]
    if tag and tag != f"v{v}": die(f"tag {tag} does not match version {v}")
    return v

def skills():
    found = {}
    for d in sorted((ROOT / "skills").iterdir()):
        if not d.is_dir(): continue
        text = (d / "SKILL.md").read_text(encoding="utf-8") if (d / "SKILL.md").is_file() else die(f"{d.name}: no SKILL.md")
        m = re.match(r"---\n(.*?)\n---\n(.*)", text, re.S) or die(f"{d.name}: no front matter")
        fields = dict(line.split(":", 1) for line in m[1].splitlines() if ":" in line)
        name, description = fields.get("name", "").strip(), fields.get("description", "").strip()
        if ": " in description and description[0] not in "\"'": die(f"{d.name}: quote the description, it contains a colon")
        if name != d.name: die(f"{d.name}: name in SKILL.md is '{name}'")
        if not 0 < len(description) <= 1024: die(f"{d.name}: description must be 1 to 1024 characters")
        found[name] = (description, m[2])
    if "paper-digest" not in found: die("paper-digest is missing")
    return found

def single_skill():
    """All skills folded into one, for apps that upload one skill at a time. Sibling paths stay valid."""
    found = skills()
    table = "\n".join(f"| {n} | `parts/{n}/GUIDE.md` | {d.replace('|', '/')} |" for n, (d, _) in found.items())
    out = {"SKILL.md": f"""---
name: paperkit
description: {json.dumps(ROUTER_DESCRIPTION)}
---

# PaperKit

Several skills packed as one. Pick the part that matches the request, read only its guide, and follow it.

- Where a guide names another skill (for example paper-primer), read that part's guide.
- In a guide, `<this folder>` and relative paths start from the folder that holds that guide. `<core>` is `parts/paper-digest`.
- Start with `parts/paper-digest/GUIDE.md` when the paper has no `kb.json` yet.
- If you cannot run Python here, say so; do not claim a page was built.

| Part | Guide | When |
|---|---|---|
{table}
""".encode()}
    for path, data in files("skills").items():
        parts = path.split("/")
        if parts[2:] == ["SKILL.md"]: out[f"parts/{parts[1]}/GUIDE.md"] = found[parts[1]][1].lstrip().encode()
        else: out["parts/" + "/".join(parts[1:])] = data
    for extra in ("NOTICE.md",):
        out[extra] = (ROOT / extra).read_bytes()
    return out

def write_zip(path, entries):
    with zipfile.ZipFile(path, "w", zipfile.ZIP_DEFLATED) as z:
        for name in sorted(entries):
            info = zipfile.ZipInfo(name, (2020, 1, 1, 0, 0, 0))
            info.compress_type, info.external_attr = zipfile.ZIP_DEFLATED, 0o100644 << 16
            z.writestr(info, entries[name])

def write_targz(path, entries):
    with open(path, "wb") as raw, gzip.GzipFile(filename="", mode="wb", fileobj=raw, mtime=0) as gz, tarfile.open(fileobj=gz, mode="w") as tar:
        for name in sorted(entries):
            info = tarfile.TarInfo(name)
            info.size, info.mode = len(entries[name]), 0o644
            tar.addfile(info, io.BytesIO(entries[name]))

def build(out, v):
    out.mkdir(parents=True, exist_ok=True)
    common = {**files("skills"), **{n: (ROOT / n).read_bytes() for n in ("README.md", "NOTICE.md")}}
    claude = manifest(".claude-plugin/plugin.json")
    codex = {k: claude[k] for k in ("name", "version", "description", "author", "repository") if k in claude}
    codex["skills"] = "./skills/"
    combined = single_skill()
    # The Gemini app lists the file types it accepts; fonts and .mjs are not among them. Pages fall back to system fonts.
    gemini_app = {k: d for k, d in combined.items() if not k.endswith((".woff2", ".woff", ".ttf", ".mjs"))}
    extension = {**common, "gemini-extension.json": (ROOT / "gemini-extension.json").read_bytes()}

    write_zip(out / "paperkit-claude.plugin", {**common, ".claude-plugin/plugin.json": (ROOT / ".claude-plugin/plugin.json").read_bytes()})
    write_zip(out / "paperkit-chatgpt-plugin.zip", {**common, ".codex-plugin/plugin.json": (json.dumps(codex, indent=2) + "\n").encode()})
    write_zip(out / "paperkit-skill.zip", {f"paperkit/{k}": d for k, d in combined.items()})
    write_zip(out / "paperkit-gemini-app.zip", gemini_app)
    # Gemini CLI picks a release asset by platform prefix, so each platform gets its own name.
    for platform in ("darwin", "linux"): write_targz(out / f"{platform}.paperkit.tar.gz", extension)
    write_zip(out / "win32.paperkit.zip", extension)

    made = ["paperkit-claude.plugin", "paperkit-chatgpt-plugin.zip", "paperkit-skill.zip", "paperkit-gemini-app.zip",
            "darwin.paperkit.tar.gz", "linux.paperkit.tar.gz", "win32.paperkit.zip"]
    (out / "SHA256SUMS.txt").write_text("".join(f"{hashlib.sha256((out / n).read_bytes()).hexdigest()}  {n}\n" for n in made))
    print(f"PaperKit {v}: {len(made)} packages in {out}")
    for n in made: print(f"  {n}  {(out / n).stat().st_size // 1024} KB")

def check(out):
    """Unpacks packages into temporary folders and builds the bundled example pages from each."""
    for name, core in (("paperkit-claude.plugin", "skills/paper-digest"), ("paperkit-skill.zip", "paperkit/parts/paper-digest"),
                       ("paperkit-gemini-app.zip", "parts/paper-digest")):
        with tempfile.TemporaryDirectory() as tmp:
            tmp = Path(tmp)
            with zipfile.ZipFile(out / name) as z: z.extractall(tmp / "pkg")
            skill_files = list((tmp / "pkg").rglob("SKILL.md"))
            if "plugin" not in name and len(skill_files) != 1: die(f"{name}: needs exactly one SKILL.md, has {len(skill_files)}")
            for example, mode in (("videomae", "onepager"), ("open-metrics", "onepager"), ("open-metrics", "poster"), ("survey-map", "map")):
                folder = tmp / f"{example}-{mode}"
                shutil.copytree(tmp / "pkg" / core / "examples" / example, folder)
                run = subprocess.run([sys.executable, "-B", str(tmp / "pkg" / core / "scripts" / "build.py"), str(folder), mode],
                                     cwd=tmp, capture_output=True, text=True)
                if run.returncode or not (folder / "out" / mode / "page.html").is_file(): die(f"{name}: {example} did not build\n{run.stdout}{run.stderr}")
            print(f"checked {name}: example pages build")

def render_check(out):
    """Builds the example pages and exports each to PDF with the shipped renderer; fails on any layout problem or wrong page count.
    Needs Node and a Chrome-family browser (or Playwright); where there is none it says so and skips."""
    node = shutil.which("node")
    if not node: print("render check skipped: Node not found"); return
    with tempfile.TemporaryDirectory() as tmp:
        tmp = Path(tmp)
        with zipfile.ZipFile(out / "paperkit-claude.plugin") as z: z.extractall(tmp / "pkg")
        core = tmp / "pkg" / "skills" / "paper-digest"
        jobs = [("videomae", m) for m in ("onepager", "poster", "explain", "math", "code")] + [("open-metrics", m) for m in ("onepager", "poster")] + [("survey-map", "map")]
        for example, mode in jobs:
            folder = tmp / f"{example}-{mode}"
            shutil.copytree(core / "examples" / example, folder)
            for step in ([sys.executable, "-B", str(core / "scripts" / "build.py"), str(folder), mode], [node, str(core / "scripts" / "render.mjs"), str(folder), mode, "--name", "check.pdf"]):
                run = subprocess.run(step, cwd=tmp, capture_output=True, text=True)
                if run.returncode:
                    if "No Playwright and no Chrome" in run.stderr + run.stdout: print("render check skipped: no browser found"); return
                    die(f"{example} {mode}: {' '.join(step[-3:])} failed\n{run.stdout}{run.stderr}")
            print(f"rendered {example} {mode}: {run.stdout.strip().splitlines()[0].split(' ', 1)[1][:90]}")

if __name__ == "__main__":
    a = argparse.ArgumentParser()
    a.add_argument("--out", default=str(ROOT / "dist"))
    a.add_argument("--check", action="store_true")
    a.add_argument("--tag", default="")
    a.add_argument("--render", action="store_true", help="also export the example pages to PDF and fail on layout problems (needs Node and a browser)")
    o = a.parse_args()
    out = Path(o.out).resolve()
    build(out, version(o.tag))
    if o.check: check(out)
    if o.render: render_check(out)
