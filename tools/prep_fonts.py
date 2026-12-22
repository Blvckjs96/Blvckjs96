"""One-off: turn the three OFL fonts into small files the SVG generator can use without any font loading.
  Space Grotesk Bold -> glyph outlines (tools/fonts/space-grotesk-700.json): headings and button text become paths.
  JetBrains Mono ExtraBold -> outlines of the name's letters (tools/fonts/jetbrains-mono-800.json).
  Inter 600/700 and JetBrains Mono 400/700 -> tiny woff2 subsets, embedded as data URIs for the small text.
Needs fontTools + brotli. Sources: github.com/google/fonts (ofl/spacegrotesk, ofl/inter, ofl/jetbrainsmono).
  python3 tools/prep_fonts.py <dir with SpaceGrotesk[wght].ttf, Inter[opsz,wght].ttf, JetBrainsMono[wght].ttf>"""
import json, string, sys
from pathlib import Path
from fontTools import subset
from fontTools.pens.svgPathPen import SVGPathPen
from fontTools.ttLib import TTFont
from fontTools.varLib.instancer import instantiateVariableFont

src, out = Path(sys.argv[1]), Path(__file__).with_name("fonts")
# every character the SVGs draw; digits and K/. cover the counts the workflow refreshes
CHARS = string.ascii_letters + string.digits + " .,:;'/+-=@·&()"


def instance(name, **axes):
    return instantiateVariableFont(TTFont(src / name), axes)


def outlines(font, name, chars=CHARS):
    gs, cmap = font.getGlyphSet(), font.getBestCmap()
    glyphs = {}
    for ch in chars:
        if ord(ch) in cmap:
            pen = SVGPathPen(gs)
            gs[cmap[ord(ch)]].draw(pen)
            glyphs[ch] = [round(gs[cmap[ord(ch)]].width), pen.getCommands()]
    (out / f"{name}.json").write_text(json.dumps(
        {"upm": font["head"].unitsPerEm, "cap": font["OS/2"].sCapHeight, "glyphs": glyphs}, separators=(",", ":")))


outlines(instance("SpaceGrotesk[wght].ttf", wght=700), "space-grotesk-700")
# the hero name, like the reference: heavy monospace letters filled with a # pattern
outlines(instance("JetBrainsMono[wght].ttf", wght=800), "jetbrains-mono-800", "JasonNguyen")

for file, name, axes in [("Inter[opsz,wght].ttf", "inter-600", dict(wght=600, opsz=14)),
                         ("Inter[opsz,wght].ttf", "inter-700", dict(wght=700, opsz=14)),
                         ("JetBrainsMono[wght].ttf", "jetbrains-mono-400", dict(wght=400)),
                         ("JetBrainsMono[wght].ttf", "jetbrains-mono-700", dict(wght=700))]:
    font = instance(file, **axes)
    opts = subset.Options()
    opts.flavor, opts.layout_features, opts.name_IDs, opts.hinting = "woff2", ["kern"], [1, 2], False
    sub = subset.Subsetter(opts)
    sub.populate(text=CHARS)
    sub.subset(font)
    font.flavor = "woff2"
    font.save(out / f"{name}.woff2")
for f in sorted(out.iterdir()):
    print(f"{f.name:28s} {f.stat().st_size/1024:5.1f} KB")
