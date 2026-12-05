#!/usr/bin/env python3
"""paperframe.py check                      is PaperFrame installed? (looks only; exit 0 yes, 3 no)
paperframe.py install [--dir D] [--ref R]  show what installing would do
paperframe.py install ... --yes            do it. Pass --yes only after the person agreed to the plan."""
import os, shutil, subprocess, sys
from pathlib import Path

REPO = "https://github.com/Marcelfedz/paperframe"

def home(): return Path(os.environ.get("PAPERFRAME_HOME") or Path.home() / "paperframe").expanduser().resolve()

def state(d):
    if not (d / "bin" / "paperframe").is_file(): return "missing"
    return "installed" if (d / ".venv").is_dir() and (d / "engine" / "node_modules").is_dir() else "unfinished"

def main(a):
    cmd, rest, dest, ref, yes = (a[0] if a else ""), a[1:], home(), "main", False
    while rest:
        k = rest.pop(0)
        if k == "--yes": yes = True
        elif k == "--dir" and rest: dest = Path(rest.pop(0)).expanduser().resolve()
        elif k == "--ref" and rest: ref = rest.pop(0)
        else: sys.exit(__doc__)
    if cmd == "check":
        s = state(dest)
        print({"installed": f"PaperFrame is installed: {dest}", "unfinished": f"PaperFrame is downloaded but its setup is not finished: {dest}", "missing": f"PaperFrame is not installed (looked in {dest})"}[s])
        return 0 if s == "installed" else 3
    if cmd not in ("install", "plan"): sys.exit(__doc__)
    if state(dest) == "installed": print(f"already installed: {dest}"); return 0
    print(f"""Installing PaperFrame (a separate MIT project by its own author, not part of PaperKit):
  1. git clone {REPO} (ref {ref}) into {dest}
  2. run its install.sh there. That runs third-party code, installs npm and Python packages
     and a Chromium browser, and downloads a voice model of about 350 MB.
Needs macOS or Linux, git, Node 20+, Python 3.10+, ffmpeg and poppler. Read it first: {REPO}/blob/{ref}/install.sh""")
    if cmd == "plan": return 0
    if not yes: print("Nothing was done. Run again with --yes once the person agrees."); return 2
    if os.name == "nt": print("PaperFrame supports macOS and Linux only."); return 1
    for tool in ("git", "sh"):
        if not shutil.which(tool): print(f"missing: {tool}"); return 1
    if state(dest) == "missing":
        if dest.exists() and any(dest.iterdir()): print(f"{dest} exists and is not empty; nothing changed."); return 1
        if subprocess.call(["git", "clone", "--depth", "1", "--branch", ref, REPO + ".git", str(dest)]): return 1
    env = {k: v for k, v in os.environ.items() if k not in ("PAPERFRAME_HOME", "PAPERFRAME_REPO", "PAPERFRAME_REF")}
    return subprocess.call(["sh", "install.sh"], cwd=dest, env=env)

if __name__ == "__main__": sys.exit(main(sys.argv[1:]))
