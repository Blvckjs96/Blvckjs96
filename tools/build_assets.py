"""Build the profile's self-hosted SVGs, dark and light:
  assets/hero-*.svg          Living Identity hero
  assets/solar-system-*.svg  stack in orbit
  assets/btn-website-*.svg, assets/btn-linkedin-*.svg  Work with me buttons
Run: python3 tools/build_assets.py   (stdlib only; reads tools/portrait-grid.json and tools/portrait-center.jpg)
No text links, no external fonts or images. Every animation sits inside
prefers-reduced-motion: no-preference, and the static frame is the finished picture."""
import base64, json, math, random
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
TOOLS = ROOT / "tools"
OUT = ROOT / "assets"

THEMES = {
    "dark": dict(page="#0d1117", text="#e6edf3", muted="#9ba7b4", teal="#2dd4bf", amber="#f59e0b",
                 off="#1c2a2e", glass_a=("#ffffff", .085), glass_b=("#5eead4", .025), edge=("#ffffff", .55),
                 edge_far=("#ffffff", .06), glow=.22, star="#c9d1d9", orbit="#2dd4bf"),
    "light": dict(page="#ffffff", text="#1f2328", muted="#59636e", teal="#0f766e", amber="#b45309",
                  off="#dfe7e6", glass_a=("#f6fbfa", 1), glass_b=("#e3f1ee", 1), edge=("#ffffff", 1),
                  edge_far=("#8fa9a5", .45), glow=.16, star="#8c959f", orbit="#0f766e"),
}
MONO = "ui-monospace,SFMono-Regular,Menlo,Consolas,monospace"
SANS = "-apple-system,BlinkMacSystemFont,'Segoe UI',Helvetica,Arial,sans-serif"
MOTION = "@media (prefers-reduced-motion: no-preference){%s}"

# 5 wide x 9 tall: rows 0-6 cap height, rows 2-6 lower case, rows 7-8 descenders
_ = "00000"
GLYPHS = {
    "J": ["00111", "00010", "00010", "00010", "00010", "10010", "01100", _, _],
    "N": ["10001", "11001", "10101", "10011", "10001", "10001", "10001", _, _],
    "a": [_, _, "01110", "00001", "01111", "10001", "01111", _, _],
    "s": [_, _, "01111", "10000", "01110", "00001", "11110", _, _],
    "o": [_, _, "01110", "10001", "10001", "10001", "01110", _, _],
    "n": [_, _, "10110", "11001", "10001", "10001", "10001", _, _],
    "g": [_, _, "01111", "10001", "10001", "01111", "00001", "00001", "01110"],
    "u": [_, _, "10001", "10001", "10001", "10011", "01101", _, _],
    "y": [_, _, "10001", "10001", "10001", "01111", "00001", "00001", "01110"],
    "e": [_, _, "01110", "10001", "11111", "10000", "01110", _, _],
}


def f(v):
    return f"{v:.1f}".rstrip("0").rstrip(".")


def stop(off, color_alpha):
    c, a = color_alpha
    return f'<stop offset="{off}" stop-color="{c}" stop-opacity="{a}"/>'


def glass(t, w, h, r, glow_at=None, drift=16):
    """Liquid glass drawn in the SVG itself: tinted fill, bright top-left edge for thickness,
    a soft corner light and a slow diagonal specular band, clipped to the panel."""
    gx, gy = glow_at or (w * .82, h * .12)
    defs = (
        f'<linearGradient id="gf" x1="0" y1="0" x2="1" y2="1">{stop(0, t["glass_a"])}{stop(1, t["glass_b"])}</linearGradient>'
        f'<linearGradient id="ge" x1="0" y1="0" x2="1" y2="1">{stop(0, t["edge"])}{stop(.45, t["edge_far"])}{stop(1, t["edge_far"])}</linearGradient>'
        f'<radialGradient id="gg"><stop offset="0" stop-color="{t["teal"]}" stop-opacity="{t["glow"]}"/><stop offset="1" stop-color="{t["teal"]}" stop-opacity="0"/></radialGradient>'
        '<linearGradient id="gs" x1="0" y1="0" x2="1" y2="0"><stop offset="0" stop-color="#fff" stop-opacity="0"/>'
        '<stop offset=".5" stop-color="#fff" stop-opacity=".13"/><stop offset="1" stop-color="#fff" stop-opacity="0"/></linearGradient>'
        f'<clipPath id="gc"><rect x="1" y="1" width="{w-2}" height="{h-2}" rx="{r}"/></clipPath>'
    )
    body = (
        f'<rect x="1" y="1" width="{w-2}" height="{h-2}" rx="{r}" fill="url(#gf)"/>'
        f'<g clip-path="url(#gc)"><circle cx="{f(gx)}" cy="{f(gy)}" r="{f(max(w, h)*.45)}" fill="url(#gg)"/>'
        f'<g class="spec"><rect x="{f(w*.12)}" y="{-h}" width="{f(w*.16)}" height="{h*3}" fill="url(#gs)" transform="rotate(24 {f(w*.2)} {f(h/2)})"/></g></g>'
        f'<rect x="1" y="1" width="{w-2}" height="{h-2}" rx="{r}" fill="none" stroke="url(#ge)" stroke-width="1.6"/>'
        f'<rect x="2.6" y="2.6" width="{f(w-5.2)}" height="{f(h-5.2)}" rx="{r-1.6}" fill="none" stroke="#fff" stroke-opacity=".08"/>'
    )
    css = f".spec{{animation:spec {drift}s linear infinite}}@keyframes spec{{from{{transform:translateX({-w*.4:.0f}px)}}to{{transform:translateX({w*.9:.0f}px)}}}}"
    return defs, body, css


def svg_open(w, h, title, desc):
    return (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {w} {h}" width="{w}" height="{h}" role="img">'
            f"<title>{title}</title><desc>{desc}</desc>")


# ---------------------------------------------------------------- hero
def name_dots(t, x0, y0, pitch, rad):
    """Jason / Nguyen in lit dots; each column fades in once, left to right."""
    groups, col = {}, 0
    for line, text in enumerate(["Jason", "Nguyen"]):
        cx = 0
        for ch in text:
            for r, row in enumerate(GLYPHS[ch]):
                for c, bit in enumerate(row):
                    if bit == "1":
                        x, y = x0 + (cx + c) * pitch, y0 + line * pitch * 8 + r * pitch
                        groups.setdefault(col + cx + c, []).append(f'<circle cx="{f(x)}" cy="{f(y)}" r="{rad}"/>')
            cx += 6
        col += cx
    return f'<g fill="{t["teal"]}">' + "".join(
        f'<g class="w" style="animation-delay:{c*.03:.2f}s">{"".join(v)}</g>' for c, v in sorted(groups.items())) + "</g>"


# grid cell on the glasses where the single amber (human) dot sits
AMBER_CELL = (32, 27)


def halftone(t, theme, cx, cy, R, grid):
    """Bust from the masked photo; not clipped to the ring, only faded off at the corners."""
    n = grid["size"]
    pitch = 2 * R / n
    maxr = pitch * .56
    dots, amber = [], ""
    for j in range(n):
        for i in range(n):
            x, y = cx - R + (i + .5) * pitch, cy - R + (j + .5) * pitch
            if (x - cx) ** 2 + (y - cy) ** 2 > (R * 1.04) ** 2:
                continue
            k = j * n + i
            if grid["mask"][k] < 110:
                continue
            if (i, j) == AMBER_CELL:
                amber = f'<circle cx="{f(x)}" cy="{f(y)}" r="{maxr*1.15:.2f}" fill="{t["amber"]}"/>'
                continue
            lum = grid["lum"][k] / 255
            v = lum ** 1.5 if theme == "dark" else (1 - lum) ** .8
            r = maxr * v
            if r < .55:
                continue
            dots.append(f'<circle cx="{f(x)}" cy="{f(y)}" r="{r:.2f}"/>')
    return f'<g fill="{t["teal"]}">{"".join(dots)}</g>{amber}'


def hero(theme, grid, stats):
    t = THEMES[theme]
    W, H = 960, 480
    gd, gb, gcss = glass(t, W, H, 28, glow_at=(735, 205))
    pcx, pcy, R = 735, 200, 168
    cells = [("REPOSITORIES", stats["repositories"]), ("CONTRIBUTIONS", stats["contributions"]),
             ("SYSTEMS BUILDING", "4"), ("APPROVAL GATE", "Human")]
    strip = [f'<line x1="40" y1="378" x2="920" y2="378" stroke="{t["muted"]}" stroke-opacity=".3"/>']
    for k, (label, value) in enumerate(cells):
        x = 40 + k * 222
        gate = label == "APPROVAL GATE"
        strip.append(f'<text x="{x}" y="408" font-family="{MONO}" font-size="12" letter-spacing="2.5" fill="{t["muted"]}">{label}</text>'
                     f'<text x="{x}" y="446" font-family="{MONO}" font-size="28" font-weight="700" fill="{t["amber"] if gate else t["text"]}">{value}</text>')
        if k < 3:
            strip.append(f'<circle cx="{x + 196}" cy="436" r="2.5" fill="{t["teal"]}"/>')
    css = MOTION % (gcss +
                    ".w{animation:w .5s ease-out both}@keyframes w{from{opacity:.12}to{opacity:1}}"
                    f".scan{{transform-origin:{pcx}px {pcy}px;animation:scan 90s linear infinite}}@keyframes scan{{to{{transform:rotate(360deg)}}}}")
    return "".join([
        svg_open(W, H, "Jason Nguyen: Living Identity",
                 "Hello, world. I'm Jason Nguyen, in teal dots, beside a halftone dot portrait in a scan ring. "
                 f"Python / TypeScript / React. AI that asks before it acts. Repositories: {stats['repositories']}. "
                 f"Contributions: {stats['contributions']}. Systems building: 4. Approval gate: Human."),
        f"<defs>{gd}</defs><style>{css}</style>", gb,
        f'<text x="40" y="50" font-family="{MONO}" font-size="13" letter-spacing="3" fill="{t["muted"]}">HUMAN IN THE LOOP / LIVING IDENTITY</text>',
        f'<text x="920" y="50" text-anchor="end" font-family="{MONO}" font-size="13" letter-spacing="1" fill="{t["muted"]}">@Blvckjs96</text>',
        f'<text x="40" y="100" font-family="{MONO}" font-size="16" letter-spacing="5" fill="{t["teal"]}">HELLO, WORLD. I\'M</text>',
        name_dots(t, 46, 126, 10.4, 4),
        f'<text x="40" y="326" font-family="{MONO}" font-size="18" fill="{t["text"]}">Python / TypeScript / React</text>',
        f'<text x="40" y="352" font-family="{SANS}" font-size="15" fill="{t["muted"]}">AI that asks before it acts.</text>',
        # rings sit inside the bust, so the head breaks out of them as in the approved mockup
        f'<circle cx="{pcx}" cy="{pcy+12}" r="132" fill="none" stroke="{t["teal"]}" stroke-opacity=".3"/>',
        f'<g class="scan"><circle cx="{pcx}" cy="{pcy+12}" r="146" fill="none" stroke="{t["teal"]}" stroke-width="1.6" stroke-dasharray="2 10" stroke-opacity=".7"/>'
        f'<path d="M{pcx-146} {pcy+12} A146 146 0 0 1 {pcx-103.2} {pcy+12-103.2}" fill="none" stroke="{t["teal"]}" stroke-width="2.5" stroke-linecap="round"/></g>',
        halftone(t, theme, pcx, pcy, R, grid),
        *strip, "</svg>"])


# ---------------------------------------------------------------- solar system
INNER = ["Argo", "Cine Studio", "Portfolio3D", "Messenger\nBubble"]
# full names are in the README line under the image; these fit at 375px
OUTER = ["Python", "TypeScript", "React · Three", "FastAPI · SSE", "MCP", "Ollama", "Workers + D1", "Qdrant"]


def orbit_ring(t, cx, cy, r, names, start, cls, fs, dot, color):
    items = []
    for k, name in enumerate(names):
        a = math.radians(start + 360 * k / len(names))
        x, y = cx + r * math.cos(a), cy + r * math.sin(a)
        lines = name.split("\n")
        half = max(max(len(l) for l in lines) * fs * .31, fs * 1.6 * len(lines)) + 4
        # transparent ring makes the group's box centred on the planet, so the label can counter-rotate in place
        items.append(f'<g transform="translate({f(x)} {f(y)})"><g class="u{cls}">'
                     f'<circle r="{f(half)}" fill="none"/>'
                     f'<circle r="{dot+5}" fill="{color}" fill-opacity=".18"/><circle r="{dot}" fill="{color}"/>'
                     f'<text y="{f(dot + fs + 4)}" text-anchor="middle" font-family="{SANS}" font-size="{fs}" font-weight="600" fill="{t["text"]}">'
                     + "".join(f'<tspan x="0" dy="{0 if i == 0 else fs * 1.1:.0f}">{l}</tspan>' for i, l in enumerate(lines)) + '</text></g></g>')
    return f'<g class="o{cls}">{"".join(items)}</g>'


def solar(theme, photo_b64):
    t = THEMES[theme]
    W, H = 720, 680  # small viewBox so labels stay ~11px when GitHub scales it to 343px on a phone
    cx, cy = 360, 340
    gd, gb, gcss = glass(t, W, H, 28, glow_at=(cx, cy), drift=22)
    rng = random.Random(7)
    stars = "".join(f'<circle cx="{rng.randint(20, W-20)}" cy="{rng.randint(20, H-20)}" r="{rng.choice((0.8, 1, 1.3))}"/>' for _ in range(70))
    comets = [((700, 40), (620, 66), "recent push"), ((700, 668), (610, 640), "PR awaiting approval")]
    comet_svg = "".join(
        f'<g class="c{n}"><line x1="{a[0]}" y1="{a[1]}" x2="{b[0]}" y2="{b[1]}" stroke="{t["muted"]}" stroke-opacity=".6" stroke-width="1.5"/>'
        f'<circle cx="{b[0]}" cy="{b[1]}" r="4" fill="{t["text"]}"/>'
        f'<text x="{b[0] - 12}" y="{b[1]+5}" text-anchor="end" font-family="{MONO}" font-size="15" fill="{t["muted"]}">{label}</text></g>'
        for n, (a, b, label) in enumerate(comets))
    css = MOTION % (gcss +
                    f".o1,.o2{{transform-origin:{cx}px {cy}px}}.u1,.u2{{transform-box:fill-box;transform-origin:center}}"
                    ".o1{animation:r 240s linear infinite}.u1{animation:r 240s linear infinite reverse}"
                    ".o2{animation:r 420s linear infinite reverse}.u2{animation:r 420s linear infinite}"
                    "@keyframes r{to{transform:rotate(360deg)}}"
                    ".c0,.c1{animation:cm 9s ease-in-out infinite alternate}.c1{animation-delay:-4s}"
                    "@keyframes cm{from{transform:translate(-14px,-6px);opacity:.55}to{transform:translate(0,0);opacity:1}}")
    clip = f'<clipPath id="ph"><circle cx="{cx}" cy="{cy}" r="52"/></clipPath>'
    sun_glow = (f'<radialGradient id="sg"><stop offset="0" stop-color="{t["amber"]}" stop-opacity=".35"/>'
                f'<stop offset="1" stop-color="{t["amber"]}" stop-opacity="0"/></radialGradient>')
    return "".join([
        svg_open(W, H, "My stack, in orbit",
                 "Jason at the centre as the approval gate. Inner orbit, systems being built: " + ", ".join(INNER) +
                 ". Outer orbit, stack: Python, TypeScript, React and Three.js, FastAPI and SSE, MCP, Ollama and local models, "
                 "Cloudflare Workers and D1, Qdrant vectors."),
        f"<defs>{gd}{clip}{sun_glow}</defs><style>{css}</style>", gb,
        f'<g fill="{t["star"]}" fill-opacity=".45">{stars}</g>',
        f'<text x="32" y="46" font-family="{MONO}" font-size="16" letter-spacing="2" fill="{t["muted"]}">SOLAR SYSTEM · @Blvckjs96</text>',
        f'<circle cx="{cx}" cy="{cy}" r="140" fill="none" stroke="{t["orbit"]}" stroke-opacity=".35" stroke-dasharray="3 7"/>',
        f'<circle cx="{cx}" cy="{cy}" r="250" fill="none" stroke="{t["orbit"]}" stroke-opacity=".25" stroke-dasharray="3 7"/>',
        comet_svg,
        f'<circle cx="{cx}" cy="{cy}" r="110" fill="url(#sg)"/>',
        f'<image href="data:image/jpeg;base64,{photo_b64}" x="{cx-52}" y="{cy-52}" width="104" height="104" clip-path="url(#ph)"/>',
        f'<circle cx="{cx}" cy="{cy}" r="54" fill="none" stroke="{t["amber"]}" stroke-width="4"/>',
        orbit_ring(t, cx, cy, 140, INNER, -90, 1, 24, 8, t["teal"]),
        orbit_ring(t, cx, cy, 250, OUTER, -112.5, 2, 23, 6, t["orbit"]),
        # drawn last so a passing label never covers it
        f'<rect x="{cx-98}" y="{cy+62}" width="196" height="32" rx="16" fill="{t["page"]}" fill-opacity=".8"/>',
        f'<text x="{cx}" y="{cy+85}" text-anchor="middle" font-family="{MONO}" font-size="20" font-weight="700" letter-spacing="1.5" fill="{t["amber"]}">JASON APPROVES</text>',
        "</svg>"])


# ---------------------------------------------------------------- buttons
BTN = {
    "website": dict(label="My website", dark=dict(fill=("#f59e0b", .26), fill2=("#f59e0b", .10), ink="#fde68a", line="#f59e0b"),
                    light=dict(fill=("#fef3c7", 1), fill2=("#fde68a", 1), ink="#78350f", line="#b45309")),
    "linkedin": dict(label="LinkedIn", dark=dict(fill=("#2dd4bf", .24), fill2=("#2dd4bf", .08), ink="#ccfbf1", line="#2dd4bf"),
                     light=dict(fill=("#ccfbf1", 1), fill2=("#99f6e4", 1), ink="#134e4a", line="#0f766e")),
}


def icon(kind, c):
    if kind == "website":  # globe
        return (f'<g fill="none" stroke="{c["ink"]}" stroke-width="2.2"><circle cx="40" cy="36" r="13"/>'
                '<ellipse cx="40" cy="36" rx="5.5" ry="13"/><path d="M27 36h26M29.5 29h21M29.5 43h21"/></g>')
    # LinkedIn "in" mark from plain shapes
    return ('<rect x="27" y="23" width="26" height="26" rx="5" fill="#0a66c2"/>'
            '<g fill="#fff"><circle cx="33.2" cy="29.6" r="2.3"/><rect x="31.2" y="33.4" width="4" height="11.4"/>'
            '<path d="M38.4 33.4h3.8v1.7c.8-1.3 2.3-2 4-2 3 0 4.4 1.9 4.4 5.2v6.5h-4v-5.9c0-1.6-.6-2.5-1.9-2.5s-2.3.9-2.3 2.6v5.8h-4z"/></g>')


def button(kind, theme):
    b = BTN[kind]
    c = b[theme]
    W, H = 232, 72
    css = MOTION % ".spec{animation:spec 7s ease-in-out infinite}@keyframes spec{0%,30%{transform:translateX(-130px)}100%{transform:translateX(260px)}}"
    return "".join([
        svg_open(W, H, b["label"], b["label"]),
        f'<defs><linearGradient id="f" x1="0" y1="0" x2="0" y2="1">{stop(0, c["fill"])}{stop(1, c["fill2"])}</linearGradient>'
        '<linearGradient id="e" x1="0" y1="0" x2="1" y2="1"><stop offset="0" stop-color="#fff" stop-opacity=".9"/>'
        f'<stop offset=".5" stop-color="{c["line"]}" stop-opacity=".5"/><stop offset="1" stop-color="{c["line"]}" stop-opacity=".35"/></linearGradient>'
        '<linearGradient id="s" x1="0" y1="0" x2="1" y2="0"><stop offset="0" stop-color="#fff" stop-opacity="0"/>'
        '<stop offset=".5" stop-color="#fff" stop-opacity=".35"/><stop offset="1" stop-color="#fff" stop-opacity="0"/></linearGradient>'
        f'<clipPath id="c"><rect x="2" y="2" width="{W-4}" height="{H-4}" rx="34"/></clipPath></defs><style>{css}</style>',
        f'<rect x="2" y="2" width="{W-4}" height="{H-4}" rx="34" fill="url(#f)"/>',
        f'<g clip-path="url(#c)"><rect x="8" y="5" width="{W-16}" height="24" rx="12" fill="#fff" fill-opacity=".14"/>'
        f'<g class="spec"><rect x="0" y="-20" width="44" height="{H+40}" fill="url(#s)" transform="rotate(20 22 36)"/></g></g>',
        f'<rect x="2" y="2" width="{W-4}" height="{H-4}" rx="34" fill="none" stroke="url(#e)" stroke-width="2"/>',
        icon(kind, c),
        f'<text x="64" y="44" font-family="{SANS}" font-size="23" font-weight="700" fill="{c["ink"]}">{b["label"]}</text>',
        "</svg>"])


# ---------------------------------------------------------------- checks
def lum(hexc):
    v = [int(hexc[i:i + 2], 16) / 255 for i in (1, 3, 5)]
    v = [x / 12.92 if x <= .03928 else ((x + .055) / 1.055) ** 2.4 for x in v]
    return .2126 * v[0] + .7152 * v[1] + .0722 * v[2]


def ratio(a, b):
    la, lb = sorted((lum(a), lum(b)), reverse=True)
    return (la + .05) / (lb + .05)


def main():
    OUT.mkdir(exist_ok=True)
    grid = json.loads((TOOLS / "portrait-grid.json").read_text())
    # live numbers, refreshed daily by .github/workflows/profile-3d.yml
    stats = json.loads((TOOLS / "profile-stats.json").read_text())
    photo = base64.b64encode((TOOLS / "portrait-center.jpg").read_bytes()).decode()
    files = {}
    for theme in THEMES:
        files[f"hero-{theme}.svg"] = hero(theme, grid, stats)
        files[f"solar-system-{theme}.svg"] = solar(theme, photo)
        for kind in BTN:
            files[f"btn-{kind}-{theme}.svg"] = button(kind, theme)
    for name, body in files.items():
        assert "href=\"http" not in body and "<a " not in body and "@import" not in body, name
        (OUT / name).write_text(body)
        print(f"{name:28s} {len(body.encode())/1024:6.1f} KB")
    for theme, t in THEMES.items():
        print(theme, "text/page", f"{ratio(t['text'], t['page']):.2f}", "muted/page", f"{ratio(t['muted'], t['page']):.2f}",
              "teal/page", f"{ratio(t['teal'], t['page']):.2f}", "amber/page", f"{ratio(t['amber'], t['page']):.2f}")
    for kind, b in BTN.items():
        print(kind, "light ink/fill", f"{ratio(b['light']['ink'], b['light']['fill'][0]):.2f}",
              "dark ink/page", f"{ratio(b['dark']['ink'], THEMES['dark']['page']):.2f}")


if __name__ == "__main__":
    main()
