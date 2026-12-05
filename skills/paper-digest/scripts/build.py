#!/usr/bin/env python3
"""build.py <paper folder> <onepager|explain|poster|math|code|map>  (standard library only)"""
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
from pages import code, explain, maths, onepager, poster
from pages import map as survey_map

def main(a):
    modes = {"onepager": onepager.build, "explain": explain.build, "poster": poster.build, "math": maths.build, "code": code.build, "map": survey_map.build}
    if len(a) != 2 or a[1] not in modes: sys.exit(__doc__)
    folder = Path(a[0]).resolve()
    print(f"built {modes[a[1]](folder).relative_to(folder)}  (opens in any browser)")

if __name__ == "__main__": main(sys.argv[1:])
