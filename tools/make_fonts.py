#!/usr/bin/env python3
"""Regenerates the bundled body and maths fonts (subsets) so every machine lays pages out the same way.
Needs fontTools (pip install fonttools). Inputs are the full OFL / GUST fonts; outputs go to skills/paper-digest/assets/fonts.
  python3 tools/make_fonts.py --sans SourceSans3[wght].ttf --math latinmodern-math.otf --mono DejaVuSansMono.ttf"""
import argparse
from pathlib import Path
from fontTools import subset
from fontTools.ttLib import TTFont
from fontTools.varLib import instancer

OUT = Path(__file__).resolve().parent.parent / "skills" / "paper-digest" / "assets" / "fonts"
TEXT = (list(range(0x20, 0x7F)) + list(range(0xA0, 0x180)) + list(range(0x370, 0x400)) + list(range(0x2000, 0x2070)) + list(range(0x2070, 0x20A0))
        + list(range(0x2190, 0x2200)) + [0x2212, 0x00D7, 0x00F7, 0x2248, 0x2264, 0x2265, 0x2260, 0x221A, 0x2211, 0x2192, 0x2193, 0x2022, 0x25CF, 0x2713])
MATH = (list(range(0x20, 0x7F)) + list(range(0xA0, 0x100)) + list(range(0x370, 0x400)) + list(range(0x2010, 0x2030)) + [0x2032, 0x2033, 0x2034, 0x2016, 0x2044]
        + list(range(0x2070, 0x20A0)) + [0x2102, 0x210B, 0x210F, 0x2113, 0x2115, 0x211A, 0x211D, 0x2124, 0x2133, 0x2135]
        + list(range(0x2190, 0x21B0)) + [0x21A6, 0x21D0, 0x21D2, 0x21D4] + list(range(0x2200, 0x2300)) + [0x2308, 0x2309, 0x230A, 0x230B, 0x27E8, 0x27E9, 0x27F6, 0x27F9, 0x27FA]
        + [0x25A1, 0x25AA, 0x25CB, 0x25CF, 0x2A00, 0x2A01, 0x2A02, 0x2A0C, 0x2A7D, 0x2A7E]
        + list(range(0x1D400, 0x1D4D0)) + list(range(0x1D504, 0x1D538)) + list(range(0x1D538, 0x1D56C)) + list(range(0x1D6A8, 0x1D6E2)) + list(range(0x1D6E2, 0x1D71C)) + list(range(0x1D7CE, 0x1D800)))

def save(font, name, unicodes, family):
    opts = subset.Options()
    opts.layout_features, opts.name_IDs, opts.notdef_outline, opts.glyph_names = ["*"], [0, 1, 2, 3, 4, 5, 6], True, False
    opts.flavor = "woff"
    s = subset.Subsetter(opts)
    s.populate(unicodes=unicodes)
    s.subset(font)
    for rec in font["name"].names:   # a subset is a modified font: it must not keep the original family name
        if rec.nameID in (1, 4, 16): rec.string = family
        if rec.nameID == 6: rec.string = family.replace(" ", "")
    font.flavor = "woff"
    font.save(OUT / name)
    print(name, (OUT / name).stat().st_size // 1024, "KB")

if __name__ == "__main__":
    a = argparse.ArgumentParser()
    a.add_argument("--sans", required=True)
    a.add_argument("--math", required=True)
    a.add_argument("--mono", required=True)
    o = a.parse_args()
    for w in (400, 700):
        save(instancer.instantiateVariableFont(TTFont(o.sans), {"wght": w}), f"sans-{w}.woff", TEXT, "PaperKit Sans")
    save(TTFont(o.math), "math.woff", MATH, "PaperKit Math")
    save(TTFont(o.mono), "mono.woff", list(range(0x20, 0x7F)) + list(range(0xA0, 0x180)) + list(range(0x370, 0x400)) + [0x2192, 0x2212, 0x00D7, 0x2264, 0x2265, 0x2260, 0x2248, 0x2026, 0x2022], "PaperKit Mono")
