"""Wrap the generated Contribution City SVG in the profile's liquid glass frame.
Adds a tinted glass backing, a bright top-left edge and a corner light; leaves the
city's own drawing and animation untouched. If the file does not look as expected,
it is left as generated and the script says so (the workflow still commits it).
Run: python3 tools/glass_city.py profile-3d-contrib/profile-city.svg"""
import re, sys
from pathlib import Path

MARK = "<!-- glass -->"
path = Path(sys.argv[1])
svg = path.read_text()
m = re.search(r'<svg[^>]*viewBox="0 0 (\d+) (\d+)"[^>]*>', svg)
if MARK in svg or not m or svg.rstrip().count("</svg>") != 1:
    print("glass_city: left unchanged"); sys.exit(0)
w, h = int(m.group(1)), int(m.group(2))
style = ("<style>.gl-a{stop-color:#f6fbfa}.gl-b{stop-color:#e3f1ee}.gl-e{stop-color:#8fa9a5}"
         "@media (prefers-color-scheme: dark){.gl-a{stop-color:#1b2a30}.gl-b{stop-color:#0f1a1f}.gl-e{stop-color:#ffffff;stop-opacity:.1}}</style>")
back = (f'{MARK}{style}<defs><linearGradient id="gl-f" x1="0" y1="0" x2="1" y2="1"><stop offset="0" class="gl-a"/><stop offset="1" class="gl-b"/></linearGradient>'
        '<linearGradient id="gl-s" x1="0" y1="0" x2="1" y2="1"><stop offset="0" stop-color="#fff" stop-opacity=".7"/><stop offset=".45" class="gl-e" stop-opacity=".35"/><stop offset="1" class="gl-e" stop-opacity=".2"/></linearGradient>'
        '<radialGradient id="gl-g"><stop offset="0" stop-color="#2dd4bf" stop-opacity=".18"/><stop offset="1" stop-color="#2dd4bf" stop-opacity="0"/></radialGradient></defs>'
        f'<rect x="1" y="1" width="{w-2}" height="{h-2}" rx="32" fill="url(#gl-f)"/><circle cx="{w*.8:.0f}" cy="{h*.15:.0f}" r="{w*.4:.0f}" fill="url(#gl-g)"/>')
edge = f'<rect x="1.5" y="1.5" width="{w-3}" height="{h-3}" rx="32" fill="none" stroke="url(#gl-s)" stroke-width="2"/>'
svg = svg[:m.end()] + back + svg[m.end():]
svg = svg[: svg.rindex("</svg>")] + edge + "</svg>\n"
path.write_text(svg)
print(f"glass_city: framed {w}x{h}")
