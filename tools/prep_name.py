"""One-off: turn the name into plain SVG outlines (no font is shipped or loaded).
Needs fontTools and a bold system font; writes tools/name-paths.json for build_assets.py.
  python3 tools/prep_name.py /System/Library/Fonts/Helvetica.ttc 1"""
import json, sys
from pathlib import Path
from fontTools.pens.svgPathPen import SVGPathPen
from fontTools.pens.transformPen import TransformPen
from fontTools.ttLib import TTCollection, TTFont

CAP = 64  # cap height in hero px
path, index = sys.argv[1], int(sys.argv[2]) if len(sys.argv) > 2 else 0
font = TTCollection(path).fonts[index] if path.endswith(".ttc") else TTFont(path)
gs, cmap = font.getGlyphSet(), font.getBestCmap()
k = CAP / font["OS/2"].sCapHeight
lines = []
for text in ("JASON", "NGUYEN"):
    pen, x = SVGPathPen(None), 0
    for ch in text:
        name = cmap[ord(ch)]
        gs[name].draw(TransformPen(pen, (k, 0, 0, -k, x, CAP)))  # y down, cap top at 0
        x += gs[name].width * k + 2  # a little tracking
    lines.append({"text": text, "d": pen.getCommands(), "width": round(x - 2, 1)})
Path(__file__).with_name("name-paths.json").write_text(json.dumps({"cap": CAP, "lines": lines}))
print([(l["text"], l["width"]) for l in lines])
