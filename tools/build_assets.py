"""Build the profile's self-hosted SVGs, dark and light:
  assets/hero-*.svg          Living Identity hero
  assets/solar-system-*.svg  stack in orbit
  assets/city-*.svg          Contribution City, from tools/profile-data.json
  assets/btn-website-*.svg, assets/btn-linkedin-*.svg  Work with me buttons
Run: python3 tools/build_assets.py   (stdlib only; reads tools/portrait-grid.json, tools/portrait-center.jpg, tools/fonts/)
Type: Space Grotesk Bold drawn as outlines (name, headings, button text); Inter and JetBrains Mono as tiny
woff2 subsets embedded in the SVG (made by tools/prep_fonts.py; all three SIL OFL 1.1, licences in tools/fonts/).
No text links, no external fonts or images. Every animation sits inside
prefers-reduced-motion: no-preference, and the static frame is the finished picture."""
import base64, datetime, json, math, random
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
TOOLS = ROOT / "tools"
OUT = ROOT / "assets"

THEMES = {
    "dark": dict(page="#0d1117", text="#e6edf3", muted="#9ba7b4", teal="#2dd4bf", amber="#f59e0b",
                 off="#1c2a2e", label="#c9d1d9", glass_a=("#ffffff", .085), glass_b=("#5eead4", .025), edge=("#ffffff", .55),
                 edge_far=("#ffffff", .06), glow=.22, star="#c9d1d9", orbit="#2dd4bf"),
    "light": dict(page="#ffffff", text="#1f2328", muted="#59636e", teal="#0f766e", amber="#b45309",
                  off="#dfe7e6", label="#3d444d", glass_a=("#f6fbfa", 1), glass_b=("#e3f1ee", 1), edge=("#ffffff", 1),
                  edge_far=("#8fa9a5", .45), glow=.16, star="#8c959f", orbit="#0f766e"),
}
MONO = "'JetBrains Mono',ui-monospace,SFMono-Regular,Menlo,Consolas,monospace"
SANS = "Inter,-apple-system,BlinkMacSystemFont,'Segoe UI',Helvetica,Arial,sans-serif"
FONTS = TOOLS / "fonts"
SG = json.loads((FONTS / "space-grotesk-700.json").read_text())
JM = json.loads((FONTS / "jetbrains-mono-800.json").read_text())  # the name's letters only
FACES = [("JetBrains Mono", 400, "jetbrains-mono-400"), ("JetBrains Mono", 700, "jetbrains-mono-700"),
         ("Inter", 600, "inter-600"), ("Inter", 700, "inter-700")]


def font_faces(body):
    """@font-face rules for the embedded subsets this SVG's text actually uses (any weight above 600 maps to 700)."""
    css = []
    for family, weight, file in FACES:
        stack = MONO if family == "JetBrains Mono" else SANS
        uses = [m for m in body.split(f'font-family="{stack}"')[1:]]
        bold = [u for u in uses if 'font-weight="' in u.split(">")[0] and int(u.split('font-weight="')[1].split('"')[0]) >= 650]
        if (weight == 700 and bold) or (weight != 700 and len(bold) < len(uses)):
            data = base64.b64encode((FONTS / f"{file}.woff2").read_bytes()).decode()
            css.append(f"@font-face{{font-family:'{family}';font-weight:{weight};src:url(data:font/woff2;base64,{data}) format('woff2')}}")
    return f"<style>{''.join(css)}</style>" if css else ""


def sg_text(s, x, y, size, fill, anchor="start", track=0, extra="", font=SG):
    """Space Grotesk Bold (or `font`) text as paths. shortcut: no kerning pairs, fine for these short labels."""
    k = size / font["upm"]
    adv = sum(font["glyphs"][c][0] for c in s) * k + track * (len(s) - 1)
    x0 = x - (adv if anchor == "end" else adv / 2 if anchor == "middle" else 0)
    parts, cx = [], 0.0
    for c in s:
        w, d = font["glyphs"][c]
        if d:
            parts.append(f'<path transform="translate({f(x0 + cx)} {f(y)}) scale({k:.5f} {-k:.5f})" d="{d}"/>')
        cx += w * k + track
    return f'<g fill="{fill}"{extra}>{"".join(parts)}</g>'


def name_block(size, lead, **kw):
    """Jason / Nguyen in JetBrains Mono ExtraBold at `size` px, baselines `lead` apart; returns (svg, width, cap)."""
    k = size / JM["upm"]
    width = max(sum(JM["glyphs"][c][0] for c in w) * k for w in ("Jason", "Nguyen"))
    cap = JM["cap"] * k
    svg = "".join(sg_text(w, 0, cap + i * lead, size, font=JM, **kw) for i, w in enumerate(("Jason", "Nguyen")))
    return svg, width, cap
MOTION = "@media (prefers-reduced-motion: no-preference){%s}"
# GitHub shrinks these images to about 36-40% on a phone; SVG media queries see that rendered width,
# so small text grows there (PHONE_HERO / PHONE_CITY), as the solar labels do
PHONE_HERO = ("@media (max-width:500px){.hc{font-size:22px}.hh{font-size:26px}.hs{font-size:24px}"
              ".hl{font-size:18px;letter-spacing:.5px}.hv{font-size:36px}.tg{transform:scale(1.25);transform-origin:40px 372px}}")
PHONE_CITY = "@media (max-width:500px){.cc{font-size:20px}.cl{font-size:18px}}"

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
def name_dots(t, x0, y0, size=84):
    """Jason / Nguyen like the reference: heavy monospace letters filled with a tiled # pattern and a
    hairline outline, in teal; hero() slides the block in once."""
    lead, desc = size * 1.1, size * .26  # desc: room for the g and y below the second line
    # the glyphs are scaled paths, so a pattern can't fill them directly (it would scale with them):
    # they become a mask over a rect tiled with # in hero coordinates
    mask, w, cap = name_block(size, lead, fill="#fff")
    k = size / JM["upm"]
    outline, _, _ = name_block(size, lead, fill="none", extra=f' stroke="{t["teal"]}" stroke-width="{.5 / k:.1f}"')
    h = cap + lead + desc
    box = f'x="{x0-6}" y="{y0-8}" width="{f(w+12)}" height="{f(h+16)}"'
    return (f'<defs><pattern id="nd" width="5" height="7" patternUnits="userSpaceOnUse">'
            f'<path d="M1.7 1.2V6.2M3.5 1.2V6.2M.7 2.9H4.5M.7 4.6H4.5" stroke="{t["teal"]}" stroke-width=".75"/></pattern>'
            f'<clipPath id="nc"><rect {box}/></clipPath>'
            f'<mask id="nm" maskUnits="userSpaceOnUse" {box}><g transform="translate({x0} {y0})">{mask}</g></mask></defs>'
            f'<g clip-path="url(#nc)"><rect {box} fill="url(#nd)" mask="url(#nm)"/>'
            f'<g transform="translate({x0} {y0})" stroke-opacity=".55">{outline}</g></g>')


def halftone(t, theme, cx, cy, R, grid):
    n = grid["size"]
    pitch = 2 * R / n
    maxr = pitch * .56
    dots = []
    for j in range(n):
        for i in range(n):
            x, y = cx - R + (i + .5) * pitch, cy - R + (j + .5) * pitch
            if (x - cx) ** 2 + (y - cy) ** 2 > (R - pitch * .3) ** 2:
                continue
            k = j * n + i
            if grid["mask"][k] < 110:
                continue
            if theme == "dark":
                v = .15 + .85 * grid["lum_dark"][k] / 255
            else:
                v = (1 - grid["lum"][k] / 255) ** .8
            r = maxr * v
            if r < .55:
                continue
            dots.append(f'<circle cx="{f(x)}" cy="{f(y)}" r="{r:.2f}"/>')
    return f'<g fill="{t["teal"]}">{"".join(dots)}</g>'


def hero(theme, grid, stats):
    t = THEMES[theme]
    W, H = 960, 480
    gd, gb, gcss = glass(t, W, H, 28, glow_at=(735, 215))
    pcx, pcy, R = 735, 214, 148
    a = math.radians(-38)
    amber_dot = (pcx + 166 * math.cos(a), pcy + 166 * math.sin(a))
    cells = [("REPOSITORIES", stats["repositories"]), ("CONTRIBUTIONS", stats["contributions"]),
             ("SYSTEMS BUILDING", "4"), ("APPROVAL GATE", "Human")]
    strip = [f'<line x1="40" y1="392" x2="920" y2="392" stroke="{t["muted"]}" stroke-opacity=".3"/>']
    for k, (label, value) in enumerate(cells):
        x = 40 + k * 222
        gate = label == "APPROVAL GATE"
        strip.append(f'<text class="hl" x="{x}" y="418" font-family="{MONO}" font-size="12" font-weight="700" letter-spacing="2.5" fill="{t["label"]}">{label}</text>'
                     f'<text class="hv" x="{x}" y="452" font-family="{MONO}" font-size="28" font-weight="700" fill="{t["amber"] if gate else t["text"]}">{value}</text>')
        if k < 3:
            strip.append(f'<circle cx="{x + 196}" cy="442" r="2.5" fill="{t["teal"]}"/>')
    css = MOTION % (gcss +
                    # the reference's 16 s loop: portrait rises in, a scan line sweeps it, the name block slides in,
                    # everything holds, then fades and starts again; without motion the finished frame stays
                    ".pt{animation:arrive 16s ease-in-out infinite}@keyframes arrive{0%,5%{opacity:0;transform:translateY(18px)}24%,92%{opacity:1;transform:none}100%{opacity:0;transform:none}}"
                    f".sw{{animation:sweep 16s linear infinite}}@keyframes sweep{{0%{{opacity:0;transform:none}}8%{{opacity:.8}}30%,100%{{opacity:0;transform:translateY({2*R}px)}}}}"
                    # the name only dims to .95 (still 4.5:1 on the light glass), so it always reads
                    ".nm{animation:name 16s ease-in-out infinite}@keyframes name{0%,18%{opacity:.95;transform:translateX(-15px)}34%,92%{opacity:1;transform:none}100%{opacity:.95;transform:translateX(-15px)}}"
                    f".scan{{transform-origin:{pcx}px {pcy}px;animation:scan 60s linear infinite}}@keyframes scan{{to{{transform:rotate(360deg)}}}}"
                    ".pl{animation:breathe 5s ease-in-out infinite}@keyframes breathe{50%{opacity:.35}}")
    return "".join([
        svg_open(W, H, "Jason Nguyen: Living Identity",
                 "Hello, world. I'm Jason Nguyen, in teal # characters, beside a halftone dot portrait in a scan ring. "
                 f"Python / TypeScript / React. AI that asks before it acts. Repositories: {stats['repositories']}. "
                 f"Contributions: {stats['contributions']}. Systems building: 4. Approval gate: Human."),
        f"<defs>{gd}</defs><style>{css}{PHONE_HERO}</style>", gb,
        f'<text class="hc" x="40" y="50" font-family="{MONO}" font-size="13" font-weight="700" letter-spacing="2" fill="{t["label"]}">HUMAN IN THE LOOP / LIVING IDENTITY</text>',
        f'<text class="hc" x="920" y="50" text-anchor="end" font-family="{MONO}" font-size="13" font-weight="700" letter-spacing="1" fill="{t["label"]}">@Blvckjs96</text>',
        f'<g class="nm"><text class="hh" x="40" y="104" font-family="{MONO}" font-size="20" letter-spacing="3" fill="{t["teal"]}">HELLO, WORLD. I\'M</text>',
        name_dots(t, 40, 124),
        f'<text class="hs" x="40" y="340" font-family="{MONO}" font-size="16" fill="{t["muted"]}">Python / TypeScript / React</text>',
        '<g class="tg">', sg_text("AI that asks before it acts.", 40, 372, 24, t["text"]), "</g></g>",
        f'<g class="pt"><circle cx="{pcx}" cy="{pcy}" r="{R+4}" fill="{t["page"]}" fill-opacity=".45"/>',
        halftone(t, theme, pcx, pcy, R, grid), "</g>",
        # scan line: invisible in the static frame, only the animation shows it
        f'<path class="sw" d="M{pcx-R+12} {pcy-R}H{pcx+R-12}" stroke="{t["teal"]}" stroke-width="2" opacity="0"/>',
        f'<circle cx="{pcx}" cy="{pcy}" r="158" fill="none" stroke="{t["teal"]}" stroke-opacity=".25"/>',
        f'<g class="scan"><circle cx="{pcx}" cy="{pcy}" r="166" fill="none" stroke="{t["teal"]}" stroke-width="2" stroke-dasharray="2 9" stroke-opacity=".8"/>'
        f'<path d="M{pcx-166} {pcy} A166 166 0 0 1 {pcx-117.4} {pcy-117.4}" fill="none" stroke="{t["teal"]}" stroke-width="3" stroke-linecap="round"/>'
        f'<circle class="pl" cx="{f(amber_dot[0])}" cy="{f(amber_dot[1])}" r="6" fill="{t["amber"]}"/></g>',
        *strip, "</svg>"])


# ---------------------------------------------------------------- solar system
LANG_ICONS = json.loads((TOOLS / "lang-icons.json").read_text())  # simple-icons (CC0) glyphs, 24x24
K = 760 / 880  # the reference is drawn on 880x520; same layout, scaled so labels stay legible on a phone
# the reference's five orbits: (rx, period s, start offset s, planets it holds)
# languages fill them by share, biggest innermost; each orbit outward holds more, smaller planets.
# Periods all divide LABEL_T, so the whole sky repeats every LABEL_T seconds; that lets every label's
# show/hide timing be worked out ahead (label_plan) and baked into CSS keyframes.
ORBITS = [(130, 18.0, 0.0, 1), (180, 27.0, 0.0, 2), (230, 36.0, 7.07, 3), (280, 54.0, 28.45, 5), (330, 72.0, 6.07, 7)]
LABEL_T, DT = 216, .1
COMET_T, COMET_GAP = 12, 4


def ellipse_at(cx, cy, rx, ry, frac):
    # the reference starts on the left and runs down, right, up: angle 180 deg, decreasing
    a = math.radians(180 - 360 * frac)
    return cx + rx * math.cos(a), cy + ry * math.sin(a)


def orbit_points(i, cx, cy, steps=48):
    # shortcut: a 48-point polygon stands in for the ellipse path, invisible at this size
    rx = ORBITS[i][0] * K
    return [ellipse_at(cx, cy, rx, rx / 2, n / steps) for n in range(steps + 1)]


def orbit(t, i, cx, cy):
    rx0, dur = ORBITS[i][:2]
    pts = orbit_points(i, cx, cy)
    keys = "".join(f"{100 * n / 48:.3f}%{{transform:translate({f(x)}px,{f(y)}px)}}" for n, (x, y) in enumerate(pts))
    ring = (f'<ellipse cx="{cx}" cy="{cy}" rx="{f(rx0 * K)}" ry="{f(rx0 * K / 2)}" fill="none" stroke="{t["orbit"]}" '
            f'stroke-opacity=".3" stroke-dasharray="3 6"/>')
    return ring, f".pl{i}{{animation:o{i} {dur}s linear infinite}}@keyframes o{i}{{{keys}}}"


def share(pct):
    return f"{pct:.0f}%" if pct >= 1 else f"{pct:.1f}%" if pct >= .1 else "<0.1%"


def label_box(x, y, i, r, n_chars, fs):
    # JetBrains Mono advance is .6 em; hanging label below on even orbits, baseline label above on odd ones
    w = n_chars * .6 * fs + 4
    if i % 2 == 0:
        top, bot = y + r + 3, y + r + 5 + fs * .95
    else:
        base = y - (r + 6)
        top, bot = base - fs * .8 - 1, base + fs * .25 + 1
    return x - w / 2, top, x + w / 2, bot


def hits(a, b):
    return a[0] < b[2] and b[0] < a[2] and a[1] < b[3] and b[1] < a[3]


def hits_disc(box, cx, cy, r):
    nx, ny = min(max(cx, box[0]), box[2]), min(max(cy, box[1]), box[3])
    return (nx - cx) ** 2 + (ny - cy) ** 2 < r * r


def label_plan(items, W, H, sun, fixed, comets, size_key):
    """For every 0.1 s of the LABEL_T loop, place labels biggest share first and drop any that would
    overlap a placed label, any other planet, the sun, a comet's name, the panel text or the panel edge.
    Returns the static (t=0, no comets) visibility and per-label opacity keyframes."""
    def place(t, with_comets):
        pos = [it["at"](t) for it in items]
        rects = list(fixed) + ([c(t) for c in comets if c(t)] if with_comets else [])
        shown, out = [], [False] * len(items)
        for k in sorted(range(len(items)), key=lambda k: -items[k]["pct"]):
            it = items[k]
            fs = it[size_key]
            if not fs:
                continue
            b = label_box(*pos[k], it["i"], it["r"], it["chars"], fs)
            if b[0] < 10 or b[1] < 10 or b[2] > W - 10 or b[3] > H - 10:
                continue
            if any(hits(b, o) for o in rects + shown) or hits_disc(b, *sun):
                continue
            if any(m != k and hits_disc(b, *pos[m], items[m]["r"] + 1.5) for m in range(len(items))):
                continue
            shown.append(b)
            out[k] = True
        return out
    still = place(0, False)
    N = int(LABEL_T / DT)
    grid = [place(n * DT, True) for n in range(N)]
    pad, fade = 5, 4  # samples: a label must be clear 0.5 s either side; it fades over 0.4 s
    frames = []
    for k in range(len(items)):
        v = [grid[n][k] for n in range(N)]
        v = [all(v[(n + d) % N] for d in range(-pad, pad + 1)) for n in range(N)]
        if any(v) and not all(v):  # drop flashes shorter than 2 s
            z = v.index(False)
            n = 0
            while n < N:
                m = n
                while m < N and v[(z + m) % N]:
                    m += 1
                if 0 < m - n < 20:
                    for q in range(n, m):
                        v[(z + q) % N] = False
                n = m + 1
        # distance to the nearest hidden sample gives the fade ramp
        dist = [0 if not x else N for x in v]
        if not all(v):
            for _ in range(2):
                for n in range(2 * N):
                    q = n % N
                    if v[q]:
                        dist[q] = min(dist[q], dist[(q - 1) % N] + 1)
                for n in range(2 * N, 0, -1):
                    q = n % N
                    if v[q]:
                        dist[q] = min(dist[q], dist[(q + 1) % N] + 1)
        op = [min(1, d / fade) for d in dist]
        keys = [(n, o) for n, o in enumerate(op) if n == 0 or op[n - 1] != o or op[(n + 1) % N] != o] + [(N, op[0])]
        frames.append("".join(f"{100 * n / N:.2f}%{{opacity:{o:g}}}" for n, o in keys))
    return still, frames


def planet(t, i, j, lang, pct, color, moons, r, x, y, ahead, lid, op0):
    ink = "#1f2328" if lum(color) > .5 else "#ffffff"
    d = LANG_ICONS.get(lang)
    s = r * 1.04
    mark = (f'<path transform="translate({f(-s/2)} {f(-s/2)}) scale({s/24:.3f})" d="{d}" fill="{ink}"/>' if d else
            f'<text y="{f(r*.33)}" text-anchor="middle" font-family="{MONO}" font-size="{f(r*.85)}" font-weight="700" fill="{ink}">{lang[:2]}</text>')
    moon = "".join(f'<g class="mo{m}"><circle cx="{f(r + 9 + 7 * m)}" r="2.3" fill="{t["muted"]}"/></g>' for m in range(moons))
    # hanging baseline below, so the label clears the planet at any font size (the phone rule enlarges it)
    ly = f'y="{f(r + 4)}" dominant-baseline="hanging"' if i % 2 == 0 else f'y="{f(-(r + 6))}"'
    text = f"{lang} {share(pct)}".replace("<", "&lt;") if pct >= .1 else lang
    cls = "lb" if pct >= 1 else "ls"
    return (f'<g class="pl{i}" style="animation-delay:-{ahead}s" transform="translate({f(x)} {f(y)})">'
            f'<circle r="{f(r)}" fill="{color}"/><circle r="{f(r)}" fill="url(#shade)"/>{mark}{moon}'
            f'<text class="{cls} lv{lid}" {ly} text-anchor="middle" font-family="{MONO}" font-size="{12 if pct >= .1 else 10}" '
            f'font-weight="700" fill="{t["text"]}" opacity="{1 if op0 else 0}">{text}</text></g>')


def solar(theme, photo_b64, data):
    t = THEMES[theme]
    W, H = 760, 450
    cx, cy = 380, 233
    login = "Blvckjs96"
    langs = data["languages"]
    total = sum(l["size"] for l in langs) or 1
    room = sum(o[3] for o in ORBITS)
    # shortcut: languages past the 18 slots are dropped (smallest first); add an orbit if that ever bites
    shown = [(l["name"], 100 * l["size"] / total, l["color"] or t["teal"]) for l in langs if l["size"]][:room]
    top = shown[0][1]
    slots = [(i, j) for i, o in enumerate(ORBITS) for j in range(o[3])]
    used = sorted({i for i, _ in slots[:len(shown)]})
    rings = [orbit(t, i, cx, cy) for i in used]
    tracks = {i: orbit_points(i, cx, cy) for i in used}
    items = []
    for (i, j), (n, p, c) in zip(slots, shown):
        dur, n_on = ORBITS[i][1], ORBITS[i][3]
        ahead = (ORBITS[i][2] + j * dur / n_on) % dur  # evenly spaced on its orbit, so they never bunch up

        def at(tt, i=i, dur=dur, ahead=ahead):
            q = ((tt + ahead) % dur) / dur * 48
            m, u = int(q), q - int(q)
            (x0, y0), (x1, y1) = tracks[i][m], tracks[i][min(m + 1, 48)]
            return x0 + (x1 - x0) * u, y0 + (y1 - y0) * u
        chars = len(f"{n} {share(p)}") if p >= .1 else len(n)
        # on a phone only the 1%+ languages keep a label, at 24 px; the rest show their logo alone
        items.append(dict(i=i, j=j, name=n, pct=p, color=c, ahead=ahead, at=at, chars=chars,
                          r=(7 + 15 * math.sqrt(p / top)) * K, desk=12 if p >= .1 else 10, phone=24 if p >= 1 else 0,
                          moons=min(2, data["primary"].count(n))))
    recent = [r for r in data["recent"] if r.lower() != login.lower()][:3]
    a, b = (-60 * K, 90 * K), (1000 * K, 230 * K)  # the reference's path, 30 px lower to clear the title
    # each comet's name shows only while it is wholly inside the panel, fully opaque in between
    cwin = []
    for name in recent:
        w = len(name) * .6 * 13
        lo = (14 - 8 - a[0]) / (b[0] - a[0])
        hi = (W - 14 - 8 - w - a[0]) / (b[0] - a[0])
        cwin.append((lo, max(lo + .1, hi)))

    def comet_box(nn, w, lo, hi):
        def box(tt):
            ph = ((tt - COMET_GAP * nn) % COMET_T) / COMET_T
            if not lo - .01 <= ph <= hi + .01:
                return None
            x, y = a[0] + (b[0] - a[0]) * ph, a[1] + (b[1] - a[1]) * ph
            return x + 6, y - 18, x + 10 + w, y - 2
        return box
    comets = [comet_box(nn, len(name) * .6 * 13, *cwin[nn]) for nn, name in enumerate(recent)]
    title = "SOLAR SYSTEM · @" + login.upper()
    foot = "planets = languages · moons = repos · comets = recent pushes"
    fixed = [(20, 24, 28 + len(title) * (7.8 + 1.6), 44), (W - 28 - len(foot) * 7.2, H - 30, W - 20, H - 10)]
    sun = (cx, cy, 38 * K + 3)
    still, desk = label_plan(items, W, H, sun, fixed, comets, "desk")
    still_p, phone = label_plan(items, W, H, sun, fixed, comets, "phone")
    bodies = [(it["i"], planet(t, it["i"], it["j"], it["name"], it["pct"], it["color"], it["moons"], it["r"],
                                *it["at"](0), it["ahead"], k, still[k])) for k, it in enumerate(items)]
    comet_svg = "".join(
        f'<g class="cm cm{n}" style="animation-delay:{COMET_GAP * n}s" opacity="0"><line x2="-78" y2="-21" stroke="{t["text"]}" stroke-opacity=".6" stroke-width="2"/>'
        f'<circle r="3.5" fill="{t["text"]}"/><text x="8" y="-6" font-family="{MONO}" font-size="13" font-weight="700" fill="{t["text"]}">{name}</text></g>'
        for n, name in enumerate(recent))
    comet_css = "".join(
        f".cm{n}{{animation:cm{n} {COMET_T}s linear infinite}}@keyframes cm{n}{{0%{{opacity:0;transform:translate({f(a[0])}px,{f(a[1])}px)}}"
        f"{100*lo:.1f}%{{opacity:0}}{100*lo+2:.1f}%,{100*hi-2:.1f}%{{opacity:1}}{100*hi:.1f}%{{opacity:0}}"
        f"100%{{opacity:0;transform:translate({f(b[0])}px,{f(b[1])}px)}}}}"
        for n, (lo, hi) in enumerate(cwin))
    labels_css = "".join(f".lv{k}{{animation:lv{k} {LABEL_T}s linear infinite}}@keyframes lv{k}{{{fr}}}" for k, fr in enumerate(desk))
    phone_still = "".join(f".lv{k}{{opacity:{1 if v else 0}}}" for k, v in enumerate(still_p))
    phone_css = "".join(f".lv{k}{{animation-name:lp{k}}}@keyframes lp{k}{{{fr}}}" for k, fr in enumerate(phone))
    gd, gb, gcss = glass(t, W, H, 28, glow_at=(cx, cy), drift=22)
    rng = random.Random(7)
    stars = "".join(f'<circle cx="{rng.randint(20, W-20)}" cy="{rng.randint(20, H-20)}" r="{rng.choice((0.6, 0.9, 1.2))}"/>' for _ in range(60))
    css = MOTION % (gcss + "".join(c for _, c in rings) + labels_css + comet_css +
                    # moons and sun pulse as in the reference
                    ".mo0{animation:sp0 4s linear infinite}.mo1{animation:sp0 6s linear infinite}@keyframes sp0{to{transform:rotate(360deg)}}"
                    f".sp{{transform-origin:{cx}px {cy}px;animation:sp 4s ease-in-out infinite}}@keyframes sp{{50%{{transform:scale(1.12)}}}}")
    clip = f'<clipPath id="ph"><circle cx="{cx}" cy="{cy}" r="{f(34*K)}"/></clipPath>'
    defs = (f'<radialGradient id="sg"><stop offset="0" stop-color="{t["amber"]}" stop-opacity=".4"/>'
            f'<stop offset="1" stop-color="{t["amber"]}" stop-opacity="0"/></radialGradient>'
            '<radialGradient id="shade" cx=".35" cy=".3" r=".8"><stop offset="0" stop-color="#fff" stop-opacity=".3"/>'
            '<stop offset="1" stop-color="#000" stop-opacity=".3"/></radialGradient>')
    shares = ", ".join(f"{n} {share(p)}" for n, p, _ in shown).replace("<", "&lt;")
    return "".join([
        svg_open(W, H, "Languages in orbit",
                 f"Jason's photo at the centre as the sun, ringed in amber. Planets are the languages across all his GitHub repos, "
                 f"biggest share on the innermost orbit: {shares}. Moons are repos, comets are recent pushes: {', '.join(recent)}."),
        f"<defs>{gd}{clip}{defs}</defs><style>{css}"
        # GitHub shrinks the image to ~45% on a phone: SVG media queries see that rendered width
        f"@media (max-width:500px){{.ls{{display:none}}.lb{{font-size:24px}}{phone_still}}}"
        f"@media (max-width:500px) and (prefers-reduced-motion: no-preference){{{phone_css}}}</style>", gb,
        f'<g fill="{t["star"]}" fill-opacity=".45">{stars}</g>',
        f'<text x="24" y="38" font-family="{MONO}" font-size="13" font-weight="700" letter-spacing="1.6" fill="{t["label"]}">{title}</text>',
        "".join(r for r, _ in rings),
        # outer planets first, so inner ones pass in front
        "".join(b for _, b in sorted(bodies, key=lambda b: -b[0])),
        f'<circle class="sp" cx="{cx}" cy="{cy}" r="{f(90*K)}" fill="url(#sg)"/>',
        f'<circle cx="{cx}" cy="{cy}" r="{f(38*K)}" fill="{t["amber"]}"/>',
        f'<image href="data:image/jpeg;base64,{photo_b64}" x="{f(cx-34*K)}" y="{f(cy-34*K)}" width="{f(68*K)}" height="{f(68*K)}" clip-path="url(#ph)"/>',
        comet_svg,
        f'<text x="{W-24}" y="{H-16}" text-anchor="end" font-family="{MONO}" font-size="12" font-weight="700" fill="{t["label"]}">{foot}</text>',
        "</svg>"])


# ---------------------------------------------------------------- contribution city
CITY = {"dark": ["#1d9a8e", "#14b8a6", "#2dd4bf", "#5eead4"], "light": ["#0d9488", "#0f766e", "#115e59", "#134e4a"]}


def shade(hexc, k):
    return "#" + "".join(f"{round(int(hexc[i:i+2], 16) * k):02x}" for i in (1, 3, 5))


def city(theme, data):
    """Last year's contribution calendar as an isometric city, laid out like github-profile-3d-contrib:
    every day is a cell, empty days stay flat, busier days are taller; the busiest day is amber.
    All buildings grow together once (3 s); without motion the finished city shows."""
    t = THEMES[theme]
    W, H = 860, 420  # the template's canvas
    gd, gb, gcss = glass(t, W, H, 20, glow_at=(W * .75, H * .2), drift=20)
    days = []
    for w, week in enumerate(data["weeks"]):
        for date, count in week:
            d = (datetime.date.fromisoformat(date).weekday() + 1) % 7  # GitHub rows start on Sunday
            days.append((w, d, count))
    top = max((c for _, _, c in days), default=0)
    peak = max(((c, w, d) for w, d, c in days), default=(0, 0, 0))[1:] if top else None
    active = sum(1 for *_, c in days if c)
    ux, uy, vx, vy = 8.6, 4.97, -8.6, 4.97  # isometric: a week down-right, a weekday down-left
    ox, oy = 366, 96

    def P(w, d, h=0):
        return (ox + w * ux + d * vx, oy + w * uy + d * vy - h)

    def poly(pts, fill):
        return f'<polygon points="{" ".join(f"{f(x)},{f(y)}" for x, y in pts)}" fill="{fill}"/>'

    cells = []
    for w, d, c in sorted(days, key=lambda x: (x[0] + x[1], x[0])):  # back to front
        h = 2.6 + 112 * math.sqrt(c / top) if c else 2.6
        col = (t["amber"] if (w, d) == peak else CITY[theme][min(3, int(4 * c / (top + 1)))]) if c else t["off"]
        a, b, cc, dd = P(w + .04, d + .04), P(w + .96, d + .04), P(w + .96, d + .96), P(w + .04, d + .96)
        up = lambda p: (p[0], p[1] - h)
        kl, kr = (.82, .64) if theme == "dark" else (.72, .52)  # lighter sides on the dark panel so low buildings still read
        faces = (poly([dd, cc, up(cc), up(dd)], shade(col, kl)) + poly([cc, b, up(b), up(cc)], shade(col, kr))
                 + poly([up(a), up(b), up(cc), up(dd)], col))
        cells.append(f'<g class="b">{faces}</g>' if c else faces)
    css = MOTION % (gcss + ".b{transform-box:fill-box;transform-origin:50% 100%;animation:grow 3s ease-out both}"
                    "@keyframes grow{from{transform:scaleY(.04)}to{transform:scaleY(1)}}")
    # title block copied from the template's type scale: mono label, heavy count, 12-12.5px semibold lines
    ct = {"dark": ("#41d8c5", "#ccfbf1", "#5eead4"), "light": ("#0f766e", "#0f172a", "#475569")}[theme]
    n = data["contributions"]
    count = f"{n / 1000:.1f}".rstrip("0").rstrip(".") + "K" if n >= 1000 else str(n)
    line = lambda y, s: f'<text class="cl" x="34" y="{y}" font-family="{SANS}" font-size="12.5" font-weight="700" fill="{ct[2]}">{s}</text>'
    return "".join([
        svg_open(W, H, "Contribution City",
                 f"{n} contributions in the last year over {active} active days, busiest day {top}, "
                 "drawn as an isometric city: every cell is a day, taller means more contributions, the busiest day is amber."),
        f"<defs>{gd}</defs><style>{css}{PHONE_CITY}</style>", gb,
        f'<text class="cc" x="34" y="52" font-family="{MONO}" font-size="11" font-weight="700" letter-spacing="2.2" fill="{ct[0]}">CONTRIBUTION CITY</text>',
        sg_text(count, 34, 86, 30, ct[1]),
        f'<text class="cl" x="34" y="108" font-family="{SANS}" font-size="12.5" font-weight="600" fill="{ct[2]}">contributions in the last year</text>',
        line(140, f"{active} active days"), line(160, f"Busiest day: {top}"),
        f'<text class="cl" x="34" y="380" font-family="{MONO}" font-size="12" font-weight="700" fill="{ct[2]}">@Blvckjs96</text>',
        *cells, "</svg>"])


# ---------------------------------------------------------------- buttons
BTN = {
    "website": dict(label="My website", dark=dict(fill=("#f59e0b", .26), fill2=("#f59e0b", .10), ink="#fde68a", line="#f59e0b", glow="#fcd34d"),
                    light=dict(fill=("#fef3c7", 1), fill2=("#fde68a", 1), ink="#78350f", line="#b45309", glow="#d97706")),
    "linkedin": dict(label="LinkedIn", dark=dict(fill=("#2dd4bf", .24), fill2=("#2dd4bf", .08), ink="#ccfbf1", line="#2dd4bf", glow="#5eead4"),
                     light=dict(fill=("#ccfbf1", 1), fill2=("#99f6e4", 1), ink="#134e4a", line="#0f766e", glow="#0d9488")),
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
    H = 72
    # width hugs the label so both pills have the same 27 px margin left of the icon and right of the text
    W = round(64 + sum(SG["glyphs"][ch][0] for ch in b["label"]) * 23 / SG["upm"] + 27)
    # a short bright arc runs round the border, like the template's Visit button; static, it rests at the top left
    spec = ".spec{animation:spec 7s ease-in-out infinite}@keyframes spec{0%%,30%%{transform:translateX(-130px)}100%%{transform:translateX(%dpx)}}" % (W + 30)
    css = MOTION % (spec + ".run{animation:run 4.5s linear infinite}@keyframes run{from{stroke-dashoffset:100}to{stroke-dashoffset:0}}")
    arc = (f'<rect class="run" x="2" y="2" width="{W-4}" height="{H-4}" rx="34" pathLength="100" fill="none" stroke="{c["glow"]}" '
           'stroke-width="{w}" stroke-opacity="{o}" stroke-linecap="round" stroke-dasharray="18 82"{x}/>')
    return "".join([
        svg_open(W, H, b["label"], b["label"]),
        f'<defs><linearGradient id="f" x1="0" y1="0" x2="0" y2="1">{stop(0, c["fill"])}{stop(1, c["fill2"])}</linearGradient>'
        '<linearGradient id="e" x1="0" y1="0" x2="1" y2="1"><stop offset="0" stop-color="#fff" stop-opacity=".9"/>'
        f'<stop offset=".5" stop-color="{c["line"]}" stop-opacity=".5"/><stop offset="1" stop-color="{c["line"]}" stop-opacity=".35"/></linearGradient>'
        '<linearGradient id="s" x1="0" y1="0" x2="1" y2="0"><stop offset="0" stop-color="#fff" stop-opacity="0"/>'
        '<stop offset=".5" stop-color="#fff" stop-opacity=".35"/><stop offset="1" stop-color="#fff" stop-opacity="0"/></linearGradient>'
        f'<clipPath id="c"><rect x="2" y="2" width="{W-4}" height="{H-4}" rx="34"/></clipPath>'
        '<filter id="g" x="-10%" y="-30%" width="120%" height="160%"><feGaussianBlur stdDeviation="1.6"/></filter></defs>'
        f'<style>{css}</style>',
        f'<rect x="2" y="2" width="{W-4}" height="{H-4}" rx="34" fill="url(#f)"/>',
        f'<g clip-path="url(#c)"><rect x="8" y="5" width="{W-16}" height="24" rx="12" fill="#fff" fill-opacity=".14"/>'
        f'<g class="spec"><rect x="0" y="-20" width="44" height="{H+40}" fill="url(#s)" transform="rotate(20 22 36)"/></g></g>',
        f'<rect x="2" y="2" width="{W-4}" height="{H-4}" rx="34" fill="none" stroke="url(#e)" stroke-width="2"/>',
        arc.format(w=6, o=.75, x=' filter="url(#g)"'), arc.format(w=2.5, o=1, x=""),
        icon(kind, c),
        sg_text(b["label"], 64, 44, 23, c["ink"]),
        "</svg>"])


# ---------------------------------------------------------------- type outside the panels
STRIP_W = 720  # natural width: GitHub shows these at 720 px on desktop and scales them to the column on a phone
SECTIONS = [("01", "Experience · Education"), ("02", "Selected work"), ("03", "The city I built this year"),
            ("04", "My stack in orbit"), ("05", "Work with me")]
HEADLINE = ("Full-stack developer ", "building AI that ", "asks before it acts.")


def sg_width(s, size):
    return sum(SG["glyphs"][c][0] for c in s) * size / SG["upm"]


def headline(theme):
    """The pitch stacked on three lines, the last, "asks before it acts.", in amber. Narrow on purpose:
    a phone scales it down only a little, so it stays the biggest type there (about 30 px)."""
    t = THEMES[theme]
    size, lead = 34, 44
    W, H = math.ceil(max(sg_width(l.strip(), size) for l in HEADLINE)) + 4, 38 + 2 * lead + 10
    text = "".join(HEADLINE)
    return "".join([svg_open(W, H, text, text),
                    *(sg_text(l.strip(), 0, 38 + k * lead, size, t["amber"] if k == 2 else t["text"]) for k, l in enumerate(HEADLINE)),
                    "</svg>"])


def section(theme, num, title):
    """Section heading: teal mono number, one amber dot, Space Grotesk title, a glass rule fading out. No motion.
    On a phone the strip shrinks to ~43%, so the number and title grow 1.7x there and the rule starts after them."""
    t = THEMES[theme]
    W, H = STRIP_W, 48
    x2 = 56 + sg_width(title, 28) + 18
    zoom = 1.8  # ~22 px on a phone: above the 17 px body, below the headline
    assert (x2 - 18) * zoom < W, title
    rule = ("#ffffff", .55) if theme == "dark" else ("#ffffff", 1)
    return "".join([
        svg_open(W, H, f"{num} {title}", f"{num} {title}"),
        f'<defs><linearGradient id="r" x1="0" y1="0" x2="1" y2="0"><stop offset="0" stop-color="{t["teal"]}" stop-opacity=".6"/>'
        f'<stop offset="1" stop-color="{t["teal"]}" stop-opacity="0"/></linearGradient>'
        f'<linearGradient id="h" x1="0" y1="0" x2="1" y2="0">{stop(0, rule)}<stop offset="1" stop-color="#fff" stop-opacity="0"/></linearGradient></defs>',
        f"<style>.p{{display:none}}@media (max-width:500px){{.t{{transform-origin:0 34px;transform:scale({zoom})}}.d{{display:none}}.p{{display:inline}}}}</style>",
        f'<g class="t"><text x="0" y="33" font-family="{MONO}" font-size="22" font-weight="700" fill="{t["teal"]}">{num}</text>',
        f'<circle cx="40" cy="25" r="3.5" fill="{t["amber"]}"/>',
        sg_text(title, 56, 34, 28, t["text"]), "</g>",
        *(f'<g class="{c}"><rect x="{f(x)}" y="24" width="{f(W - x)}" height="1.5" fill="url(#r)"/>'
          f'<rect x="{f(x)}" y="25.5" width="{f((W - x) * .6)}" height="1" fill="url(#h)" opacity=".5"/></g>'
          for c, x in (("d", x2), ("p", x2 * zoom)) if x < W - 40),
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
    # live numbers and calendar, refreshed daily by .github/workflows/profile-3d.yml
    data = json.loads((TOOLS / "profile-data.json").read_text())
    stats = {"repositories": str(data["repositories"]), "contributions": str(data["contributions"])}
    photo = base64.b64encode((TOOLS / "portrait-center.jpg").read_bytes()).decode()
    files = {}
    for theme in THEMES:
        files[f"hero-{theme}.svg"] = hero(theme, grid, stats)
        files[f"solar-system-{theme}.svg"] = solar(theme, photo, data)
        files[f"city-{theme}.svg"] = city(theme, data)
        for kind in BTN:
            files[f"btn-{kind}-{theme}.svg"] = button(kind, theme)
        files[f"headline-{theme}.svg"] = headline(theme)
        for num, title in SECTIONS:
            files[f"section-{num}-{theme}.svg"] = section(theme, num, title)
    for name, body in files.items():
        assert "href=\"http" not in body and "<a " not in body and "@import" not in body, name
        body = body.replace("</svg>", font_faces(body) + "</svg>")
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
