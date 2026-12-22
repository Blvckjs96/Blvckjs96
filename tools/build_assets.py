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
                 off="#1c2a2e", glass_a=("#ffffff", .085), glass_b=("#5eead4", .025), edge=("#ffffff", .55),
                 edge_far=("#ffffff", .06), glow=.22, star="#c9d1d9", orbit="#2dd4bf"),
    "light": dict(page="#ffffff", text="#1f2328", muted="#59636e", teal="#0f766e", amber="#b45309",
                  off="#dfe7e6", glass_a=("#f6fbfa", 1), glass_b=("#e3f1ee", 1), edge=("#ffffff", 1),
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
        strip.append(f'<text x="{x}" y="418" font-family="{MONO}" font-size="12" letter-spacing="2.5" fill="{t["muted"]}">{label}</text>'
                     f'<text x="{x}" y="452" font-family="{MONO}" font-size="28" font-weight="700" fill="{t["amber"] if gate else t["text"]}">{value}</text>')
        if k < 3:
            strip.append(f'<circle cx="{x + 196}" cy="442" r="2.5" fill="{t["teal"]}"/>')
    css = MOTION % (gcss +
                    # the reference's 16 s loop: portrait rises in, a scan line sweeps it, the name block slides in,
                    # everything holds, then fades and starts again; without motion the finished frame stays
                    ".pt{animation:arrive 16s ease-in-out infinite}@keyframes arrive{0%,5%{opacity:0;transform:translateY(18px)}24%,92%{opacity:1;transform:none}100%{opacity:0;transform:none}}"
                    f".sw{{animation:sweep 16s linear infinite}}@keyframes sweep{{0%{{opacity:0;transform:none}}8%{{opacity:.8}}30%,100%{{opacity:0;transform:translateY({2*R}px)}}}}"
                    ".nm{animation:name 16s ease-in-out infinite}@keyframes name{0%,18%{opacity:0;transform:translateX(-15px)}34%,92%{opacity:1;transform:none}100%{opacity:0;transform:none}}"
                    f".scan{{transform-origin:{pcx}px {pcy}px;animation:scan 60s linear infinite}}@keyframes scan{{to{{transform:rotate(360deg)}}}}"
                    ".pl{animation:breathe 5s ease-in-out infinite}@keyframes breathe{50%{opacity:.35}}")
    return "".join([
        svg_open(W, H, "Jason Nguyen: Living Identity",
                 "Hello, world. I'm Jason Nguyen, in teal # characters, beside a halftone dot portrait in a scan ring. "
                 f"Python / TypeScript / React. AI that asks before it acts. Repositories: {stats['repositories']}. "
                 f"Contributions: {stats['contributions']}. Systems building: 4. Approval gate: Human."),
        f"<defs>{gd}</defs><style>{css}</style>", gb,
        f'<text x="40" y="50" font-family="{MONO}" font-size="13" letter-spacing="2" fill="{t["muted"]}">HUMAN IN THE LOOP / LIVING IDENTITY</text>',
        f'<text x="920" y="50" text-anchor="end" font-family="{MONO}" font-size="13" letter-spacing="1" fill="{t["muted"]}">@Blvckjs96</text>',
        f'<g class="nm"><text x="40" y="104" font-family="{MONO}" font-size="20" letter-spacing="3" fill="{t["teal"]}">HELLO, WORLD. I\'M</text>',
        name_dots(t, 40, 124),
        f'<text x="40" y="340" font-family="{MONO}" font-size="16" fill="{t["muted"]}">Python / TypeScript / React</text>',
        sg_text("AI that asks before it acts.", 40, 372, 24, t["text"]), "</g>",
        f'<g class="pt"><circle cx="{pcx}" cy="{pcy}" r="{R+4}" fill="{t["page"]}" fill-opacity=".45"/>',
        halftone(t, theme, pcx, pcy, R, grid), "</g>",
        # scan line: invisible in the static frame, only the animation shows it
        f'<path class="sw" d="M{pcx-R+12} {pcy-R}H{pcx+R-12}" stroke="{t["teal"]}" stroke-width="2" opacity="0"/>',
        f'<circle cx="{pcx}" cy="{pcy}" r="158" fill="none" stroke="{t["teal"]}" stroke-opacity=".25"/>',
        f'<g class="scan"><circle cx="{pcx}" cy="{pcy}" r="166" fill="none" stroke="{t["teal"]}" stroke-width="2" stroke-dasharray="2 9" stroke-opacity=".8"/>'
        f'<path d="M{pcx-166} {pcy} A166 166 0 0 1 {pcx-117.4} {pcy-117.4}" fill="none" stroke="{t["teal"]}" stroke-width="3" stroke-linecap="round"/>'
        f'<circle class="pl" cx="{f(amber_dot[0])}" cy="{f(amber_dot[1])}" r="6" fill="{t["amber"]}"/></g>',
        *strip, "</svg>"])


# ---------------------------------------------------------------- logos
def _badge(fill, text, ink="#ffffff", fs=12, stroke=None):
    s = f' stroke="{stroke}" stroke-width="1.5"' if stroke else ""
    return (f'<circle r="19" fill="{fill}"{s}/>'
            f'<text y="{fs*.36:.1f}" text-anchor="middle" font-family="{SANS}" font-size="{fs}" font-weight="800" fill="{ink}">{text}</text>')


# simple shapes drawn here, no external images; brand colours so each reads at a glance
LOGOS = {
    "python": '<circle r="19" fill="#ffffff" stroke="#d0d7de"/>'
              '<rect x="-12" y="-12" width="15" height="15" rx="4.5" fill="#3776ab"/><rect x="-3" y="-3" width="15" height="15" rx="4.5" fill="#ffd43b"/>'
              '<circle cx="-7.5" cy="-7.5" r="1.8" fill="#fff"/><circle cx="7.5" cy="7.5" r="1.8" fill="#fff"/>',
    "typescript": '<rect x="-17" y="-17" width="34" height="34" rx="6" fill="#3178c6"/>'
                  f'<text x="14" y="13" text-anchor="end" font-family="{SANS}" font-size="15" font-weight="800" fill="#fff">TS</text>',
    "react": '<circle r="19" fill="#20232a"/><g fill="none" stroke="#61dafb" stroke-width="1.6">'
             '<ellipse rx="14" ry="5.3"/><ellipse rx="14" ry="5.3" transform="rotate(60)"/><ellipse rx="14" ry="5.3" transform="rotate(120)"/></g>'
             '<circle r="2.6" fill="#61dafb"/>',
    "fastapi": '<circle r="19" fill="#009688"/><path d="M2-13-8 2h7l-3 11 11-16h-7z" fill="#fff"/>',
    "mcp": _badge("#8b5cf6", "MCP", fs=10),
    "ollama": _badge("#ffffff", "Ol", ink="#1f2328", fs=13, stroke="#d0d7de"),
    "cloudflare": '<circle r="19" fill="#ffffff" stroke="#d0d7de"/><g fill="#f38020"><circle cx="-5" cy="2" r="6.5"/>'
                  '<circle cx="3" cy="-2" r="8.5"/><circle cx="10" cy="4" r="5"/><rect x="-12" y="3" width="26" height="6" rx="3"/></g>',
    "qdrant": _badge("#dc244c", "Qd", fs=13),
}


def system_badge(t, text):
    return _badge(t["teal"], text, ink=t["page"], fs=13)


# (name, small sub-label, logo); full stack names are also in the README line under the image
INNER = [("Argo", "assistant", "Ar"), ("Cine Studio", "AI film", "CS"),
         ("Portfolio3D", "jasonngdev.com", "P3"), ("Messenger\nBubble", "", "Mb")]
OUTER = [("Python", "", "python"), ("TypeScript", "", "typescript"), ("React", "Three.js", "react"),
         ("FastAPI", "SSE", "fastapi"), ("MCP", "tools", "mcp"), ("Ollama", "local models", "ollama"),
         ("Cloudflare", "Workers + D1", "cloudflare"), ("Qdrant", "vectors", "qdrant")]


def orbit_ring(t, cx, cy, rx, ry, items, start, cls, dur, fs, inner):
    """Items riding one ellipse, like the solar-system reference: each planet only translates along the
    path, so labels stay upright. The static frame is each planet's own spot; CSS keyframes take over in motion."""
    steps = 48  # shortcut: a 48-point polygon stands in for the ellipse path, invisible at this size
    pts = [(cx + rx * math.cos(math.radians(start - 360 * i / steps)), cy + ry * math.sin(math.radians(start - 360 * i / steps)))
           for i in range(steps + 1)]
    keys = "".join(f"{100 * i / steps:.3f}%{{transform:translate({f(x)}px,{f(y)}px)}}" for i, (x, y) in enumerate(pts))
    out = []
    for k, (name, sub, logo) in enumerate(items):
        a = math.radians(start - 360 * k / len(items))
        x, y = cx + rx * math.cos(a), cy + ry * math.sin(a)
        lines = name.split("\n")
        mark = system_badge(t, logo) if inner else LOGOS[logo]
        text = (f'<text y="{19 + fs + 2}" text-anchor="middle" font-family="{SANS}" font-size="{fs}" font-weight="700" fill="{t["text"]}">'
                + "".join(f'<tspan x="0" dy="{0 if i == 0 else fs * 1.1:.0f}">{l}</tspan>' for i, l in enumerate(lines)) + "</text>")
        if sub:
            text += (f'<text y="{19 + fs + 2 + fs * 1.1 * (len(lines) - 1) + 17:.0f}" text-anchor="middle" font-family="{MONO}" '
                     f'font-size="13" fill="{t["muted"]}">{sub}</text>')
        delay = -dur * k / len(items)
        out.append(f'<g class="m{cls}" style="animation-delay:{delay:.2f}s" transform="translate({f(x)} {f(y)})">{mark}{text}</g>')
    css = f".m{cls}{{animation:e{cls} {dur}s linear infinite}}@keyframes e{cls}{{{keys}}}"
    ring = (f'<ellipse cx="{cx}" cy="{cy}" rx="{rx}" ry="{ry}" fill="none" stroke="{t["orbit"]}" '
            f'stroke-opacity="{.35 if inner else .25}" stroke-dasharray="3 7"/>')
    return ring, "".join(out), css


def solar(theme, photo_b64):
    t = THEMES[theme]
    W, H = 760, 600  # small viewBox so labels stay ~10px when GitHub scales it to 343px on a phone
    cx, cy = 380, 300
    # flattened orbits like the reference (it uses 2:1; 5:3 here so the inner labels clear the photo and its label)
    r1, p1, c1 = orbit_ring(t, cx, cy, 200, 120, INNER, 90, 1, 40, 21, True)
    r2, p2, c2 = orbit_ring(t, cx, cy, 320, 200, OUTER, 112.5, 2, 70, 21, False)
    gd, gb, gcss = glass(t, W, H, 28, glow_at=(cx, cy), drift=22)
    rng = random.Random(7)
    stars = "".join(f'<circle cx="{rng.randint(20, W-20)}" cy="{rng.randint(20, H-20)}" r="{rng.choice((0.8, 1, 1.3))}"/>' for _ in range(70))
    comets = [((W - 20, 40), (W - 100, 66), "recent push"), ((W - 20, H - 10), (W - 80, H - 32), "PR awaiting approval")]
    comet_svg = "".join(
        f'<g class="c{n}"><line x1="{a[0]}" y1="{a[1]}" x2="{b[0]}" y2="{b[1]}" stroke="{t["muted"]}" stroke-opacity=".6" stroke-width="1.5"/>'
        f'<circle cx="{b[0]}" cy="{b[1]}" r="4" fill="{t["text"]}"/>'
        f'<text x="{b[0] - 12}" y="{b[1]+5}" text-anchor="end" font-family="{MONO}" font-size="14" fill="{t["muted"]}">{label}</text></g>'
        for n, (a, b, label) in enumerate(comets))
    css = MOTION % (gcss +
                    # timings from the solar-system reference: orbits of 18-73 s, a 4 s sun pulse, 12 s comets
                    c1 + c2 +
                    f".sp{{transform-origin:{cx}px {cy}px;animation:sp 4s ease-in-out infinite}}@keyframes sp{{50%{{transform:scale(1.12)}}}}"
                    ".c0,.c1{animation:cm 12s linear infinite}.c1{animation-delay:-6s}"
                    "@keyframes cm{0%{opacity:0;transform:translate(-24px,-10px)}5%{opacity:1}60%{opacity:1}70%,100%{opacity:0;transform:none}}")
    clip = f'<clipPath id="ph"><circle cx="{cx}" cy="{cy}" r="52"/></clipPath>'
    sun_glow = (f'<radialGradient id="sg"><stop offset="0" stop-color="{t["amber"]}" stop-opacity=".35"/>'
                f'<stop offset="1" stop-color="{t["amber"]}" stop-opacity="0"/></radialGradient>')
    return "".join([
        svg_open(W, H, "My stack, in orbit",
                 "Jason at the centre as the approval gate. Inner orbit, systems being built: Argo, Cine Studio, Portfolio3D, "
                 "Messenger-Bubble. Outer orbit, stack: Python, TypeScript, React and Three.js, FastAPI and SSE, MCP, "
                 "Ollama and local models, Cloudflare Workers and D1, Qdrant vectors."),
        f"<defs>{gd}{clip}{sun_glow}</defs><style>{css}</style>", gb,
        f'<g fill="{t["star"]}" fill-opacity=".45">{stars}</g>',
        f'<text x="32" y="46" font-family="{MONO}" font-size="16" letter-spacing="2" fill="{t["muted"]}">SOLAR SYSTEM · @Blvckjs96</text>',
        r1, r2,
        comet_svg,
        f'<circle class="sp" cx="{cx}" cy="{cy}" r="110" fill="url(#sg)"/>',
        f'<image href="data:image/jpeg;base64,{photo_b64}" x="{cx-52}" y="{cy-52}" width="104" height="104" clip-path="url(#ph)"/>',
        f'<circle cx="{cx}" cy="{cy}" r="54" fill="none" stroke="{t["amber"]}" stroke-width="4"/>',
        p1, p2,
        f'<text x="32" y="{H-22}" font-family="{MONO}" font-size="13" fill="{t["muted"]}">inner = systems · outer = stack</text>',
        # drawn last so a passing label never covers it
        f'<rect x="{cx-98}" y="{cy+62}" width="196" height="32" rx="16" fill="{t["page"]}" fill-opacity=".8"/>',
        f'<text x="{cx}" y="{cy+85}" text-anchor="middle" font-family="{MONO}" font-size="20" font-weight="700" letter-spacing="1.5" fill="{t["amber"]}">JASON APPROVES</text>',
        "</svg>"])


# ---------------------------------------------------------------- contribution city
CITY = {"dark": ["#1d9a8e", "#14b8a6", "#2dd4bf", "#5eead4"], "light": ["#99f6e4", "#2dd4bf", "#0d9488", "#0f766e"]}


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
    line = lambda y, s: f'<text x="34" y="{y}" font-family="{SANS}" font-size="12" font-weight="600" fill="{ct[2]}">{s}</text>'
    return "".join([
        svg_open(W, H, "Contribution City",
                 f"{n} contributions in the last year over {active} active days, busiest day {top}, "
                 "drawn as an isometric city: every cell is a day, taller means more contributions, the busiest day is amber."),
        f"<defs>{gd}</defs><style>{css}</style>", gb,
        f'<text x="34" y="52" font-family="{MONO}" font-size="11" font-weight="700" letter-spacing="2.2" fill="{ct[0]}">CONTRIBUTION CITY</text>',
        sg_text(count, 34, 86, 30, ct[1]),
        f'<text x="34" y="108" font-family="{SANS}" font-size="12.5" font-weight="600" fill="{ct[2]}">contributions in the last year</text>',
        line(140, f"{active} active days"), line(160, f"Busiest day: {top}"),
        f'<text x="34" y="380" font-family="{MONO}" font-size="11" fill="{ct[2]}" opacity=".8">@Blvckjs96</text>',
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
    W, H = 232, 72
    # a short bright arc runs round the border, like the template's Visit button; static, it rests at the top left
    css = MOTION % (".spec{animation:spec 7s ease-in-out infinite}@keyframes spec{0%,30%{transform:translateX(-130px)}100%{transform:translateX(260px)}}"
                    ".run{animation:run 4.5s linear infinite}@keyframes run{from{stroke-dashoffset:100}to{stroke-dashoffset:0}}")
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
        '<filter id="g" x="-10%" y="-30%" width="120%" height="160%"><feGaussianBlur stdDeviation="1.6"/></filter></defs><style>{css}</style>',
        f'<rect x="2" y="2" width="{W-4}" height="{H-4}" rx="34" fill="url(#f)"/>',
        f'<g clip-path="url(#c)"><rect x="8" y="5" width="{W-16}" height="24" rx="12" fill="#fff" fill-opacity=".14"/>'
        f'<g class="spec"><rect x="0" y="-20" width="44" height="{H+40}" fill="url(#s)" transform="rotate(20 22 36)"/></g></g>',
        f'<rect x="2" y="2" width="{W-4}" height="{H-4}" rx="34" fill="none" stroke="url(#e)" stroke-width="2"/>',
        arc.format(w=6, o=.75, x=' filter="url(#g)"'), arc.format(w=2.5, o=1, x=""),
        icon(kind, c),
        sg_text(b["label"], 64, 44, 23, c["ink"]),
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
        files[f"solar-system-{theme}.svg"] = solar(theme, photo)
        files[f"city-{theme}.svg"] = city(theme, data)
        for kind in BTN:
            files[f"btn-{kind}-{theme}.svg"] = button(kind, theme)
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
