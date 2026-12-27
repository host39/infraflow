"""Build the Infraflow brand kit (hexagon mark).
Usage: python3 build_kit.py <out_dir>
Needs cairosvg and Pillow. The lettering is stored as outlines in lettering.json, so no fonts are needed."""
import io, json, math, os, shutil, sys, zipfile
import cairosvg
from PIL import Image, ImageChops

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = sys.argv[1]
TEXT = json.load(open(os.path.join(HERE, 'lettering.json')))
NAME, FILE = 'Infraflow', 'infraflow'

AMBER, NAVY, GREY, WHITE, NIGHT = '#F5A91E', '#27384A', '#B9C6D3', '#FFFFFF', '#151A23'
LIFT, PAPER, EDGE = '#232A36', '#F6F6F4', '#E2E2DE'

A, B, C, BIG, TINY = (37, 35), (37, 93), (87, 64), (101, 14), (123, 36)

def n(v):
    return f'{v:.2f}'.rstrip('0').rstrip('.')

def hexpath(c, r):
    pts = [(c[0] + r * math.cos(math.radians(60 * i)), c[1] + r * math.sin(math.radians(60 * i))) for i in range(6)]
    return 'M' + 'L'.join(f'{n(x)} {n(y)}' for x, y in pts) + 'Z'

def fill(c, col, r=31, soft=3):
    return f'<path d="{hexpath(c, r - soft / 2)}" fill="{col}" stroke="{col}" stroke-width="{soft}" stroke-linejoin="round"/>'

def ring(c, col, r, w):
    return f'<path d="{hexpath(c, r - w / 2)}" fill="none" stroke="{col}" stroke-width="{w}" stroke-linejoin="round"/>'

def prompt(col):
    x, y = C
    st = f'fill="none" stroke="{col}" stroke-width="6.5" stroke-linecap="round" stroke-linejoin="round"'
    return (f'<path d="M{x - 12} {y - 10}L{x - 1} {y}L{x - 12} {y + 10}" {st}/>'
            f'<path d="M{x + 2} {y + 11}L{x + 14} {y + 11}" {st}/>')

def bars(col):
    x, y = TINY
    return ''.join(f'<rect x="{n(x - 4.2)}" y="{n(y + k * 3.1 - 0.85)}" width="8.4" height="1.7" rx="0.85" fill="{col}"/>' for k in (-1, 0, 1))

def fit(cells, content):
    """Scale the listed (centre, radius) cells to fill 124 of a 128 box."""
    x0 = min(c[0] - r for c, r in cells); x1 = max(c[0] + r for c, r in cells)
    y0 = min(c[1] - r * 0.866 for c, r in cells); y1 = max(c[1] + r * 0.866 for c, r in cells)
    k = 124 / max(x1 - x0, y1 - y0)
    return f'<g transform="translate({n(64 - (x0 + x1) / 2 * k)} {n(64 - (y0 + y1) / 2 * k)}) scale({k:.4f})">{content}</g>'

ALL = [(A, 31), (B, 31), (C, 31), (BIG, 15), (TINY, 9)]
CORE = [(A, 31), (B, 31), (C, 31)]

def mark():
    """The full mark: three cells and two small ones."""
    return fit(ALL, fill(A, AMBER) + fill(B, NAVY) + ring(B, GREY, 31, 3.5) + fill(C, AMBER) + prompt(WHITE)
               + ring(BIG, AMBER, 15, 4) + fill(BIG, AMBER, 7.6, 2) + fill(TINY, AMBER, 9, 2) + bars(WHITE))

def small_mark():
    """For 48 px and below: the three large cells only."""
    return fit(CORE, fill(A, AMBER) + fill(B, NAVY) + ring(B, GREY, 31, 4.5) + fill(C, AMBER) + prompt(WHITE))

def mono_parts(col, small=False):
    solid = fill(A, col) + ring(B, col, 31, 7) + fill(C, col)
    cut = prompt('#000000')
    if not small:
        solid += ring(BIG, col, 15, 4) + fill(BIG, col, 7.6, 2) + fill(TINY, col, 9, 2)
        cut += bars('#000000')
    return solid, cut

def mono(col):
    """One colour on transparent; the prompt and the lines are cut out."""
    solid, cut = mono_parts(col)
    body = (f'<mask id="c" maskUnits="userSpaceOnUse" x="0" y="0" width="160" height="128">'
            f'<rect width="160" height="128" fill="#fff"/>{cut}</mask><g mask="url(#c)">{solid}</g>')
    return fit(ALL, body)

def mono_png(col, size, scale=1.0):
    solid, cut = mono_parts('#FFFFFF')
    off = 64 * (1 - scale)
    wrap = lambda g: f'<g transform="translate({n(off)} {n(off)}) scale({scale})">{fit(ALL, g)}</g>'
    def alpha(content):
        data = cairosvg.svg2png(bytestring=svg(128, 128, content).encode(), output_width=size, output_height=size)
        return Image.open(io.BytesIO(data)).convert('RGBA').split()[3]
    a = ImageChops.subtract(alpha(wrap(solid)), alpha(wrap(cut)))
    im = Image.new('RGBA', (size, size), tuple(int(col[i:i + 2], 16) for i in (1, 3, 5)) + (0,))
    im.putalpha(a)
    return im

def tile(inner, bg, edge=None, scale=0.8, rx=30):
    st = f' stroke="{edge}" stroke-width="2.5"' if edge else ''
    i = 1.25 if edge else 0
    off = 64 * (1 - scale)
    return (f'<rect x="{n(i)}" y="{n(i)}" width="{n(128 - 2 * i)}" height="{n(128 - 2 * i)}" rx="{n(max(rx - i, 0))}" fill="{bg}"{st}/>'
            f'<g transform="translate({n(off)} {n(off)}) scale({scale})">{inner}</g>')

def svg(w, h, body, title=NAME):
    return (f'<svg xmlns="http://www.w3.org/2000/svg" width="{n(w)}" height="{n(h)}" viewBox="0 0 {n(w)} {n(h)}" role="img" aria-label="{title}">'
            f'<title>{title}</title>{body}</svg>\n')

def path(rel):
    p = os.path.join(OUT, rel)
    os.makedirs(os.path.dirname(p), exist_ok=True)
    return p

def write(rel, content):
    open(path(rel), 'w').write(content)
    return content

def png(content, rel, w=None, h=None):
    cairosvg.svg2png(bytestring=content.encode(), write_to=path(rel), output_width=w, output_height=h)

def lockup(col):
    return svg(TEXT['lockup_width'], 128, mark() + f'<path d="{TEXT["lockup"]}" fill="{col}"/>')

def stacked(col):
    w = TEXT['stacked_width']
    return svg(w, 212, f'<g transform="translate({n((w - 128) / 2)} 0)">{mark()}</g><path d="{TEXT["stacked"]}" fill="{col}"/>')

def wordmark(col):
    return svg(TEXT['wordmark_width'], 112, f'<path d="{TEXT["wordmark"]}" fill="{col}"/>')

logos = {
    'symbol': (svg(128, 128, mark()), 512),
    'symbol-white': (svg(128, 128, mark()), 512),
    'icon': (svg(128, 128, tile(mark(), NIGHT)), 512),
    'icon-on-dark': (svg(128, 128, tile(mark(), LIFT)), 512),
    'icon-light': (svg(128, 128, tile(mark(), WHITE, EDGE)), 512),
    'lockup': (lockup(NAVY), 1200),
    'lockup-white': (lockup(WHITE), 1200),
    'stacked': (stacked(NAVY), 600),
    'stacked-white': (stacked(WHITE), 600),
    'wordmark': (wordmark(NAVY), 1200),
    'wordmark-white': (wordmark(WHITE), 1200),
}
for name, (content, width) in logos.items():
    write(f'logo/svg/{FILE}-{name}.svg', content)
    png(content, f'logo/png/{FILE}-{name}.png', width)
for name, col in (('monochrome', NAVY), ('monochrome-white', WHITE)):
    write(f'logo/svg/{FILE}-{name}.svg', svg(128, 128, mono(col)))
    mono_png(col, 512).save(path(f'logo/png/{FILE}-{name}.png'))

# Icons: the square versions
for suffix, bg, edge in (('', NIGHT, None), ('-on-dark', LIFT, None), ('-light', WHITE, EDGE)):
    for s in (16, 24, 32, 48, 64, 128, 256, 512, 1024):
        inner = small_mark() if s <= 48 else mark()
        png(svg(128, 128, tile(inner, bg, edge, 0.82 if s <= 48 else 0.8)), f'icons/icon{suffix}-{s}.png', s, s)
write('icons/favicon.svg', svg(128, 128, tile(small_mark(), NIGHT, scale=0.82)))
write('icons/favicon-on-dark.svg', svg(128, 128, tile(small_mark(), LIFT, scale=0.82)))
ims = [Image.open(path(f'icons/icon-{s}.png')).convert('RGBA') for s in (16, 32, 48)]
ims[2].save(path('icons/favicon.ico'), sizes=[(16, 16), (32, 32), (48, 48)], append_images=ims[:2])
png(svg(128, 128, tile(mark(), NIGHT, rx=0)), 'icons/apple-touch-icon-180.png', 180, 180)
for s in (192, 512):
    png(svg(128, 128, tile(mark(), NIGHT)), f'icons/android-chrome-{s}.png', s, s)
maskable = write('icons/maskable.svg', svg(128, 128, tile(mark(), NIGHT, scale=0.64, rx=0)))
for s in (192, 512):
    png(maskable, f'icons/maskable-{s}.png', s, s)
write('icons/monochrome.svg', svg(128, 128, f'<g transform="translate(12.8 12.8) scale(0.8)">{mono(NAVY)}</g>'))
mono_png(NAVY, 512, 0.8).save(path('icons/monochrome-512.png'))
write('icons/site.webmanifest', json.dumps({'name': NAME, 'short_name': NAME, 'theme_color': NIGHT, 'background_color': NIGHT,
    'display': 'standalone', 'icons': [
        {'src': '/android-chrome-192.png', 'sizes': '192x192', 'type': 'image/png', 'purpose': 'any'},
        {'src': '/android-chrome-512.png', 'sizes': '512x512', 'type': 'image/png', 'purpose': 'any'},
        {'src': '/maskable-192.png', 'sizes': '192x192', 'type': 'image/png', 'purpose': 'maskable'},
        {'src': '/maskable-512.png', 'sizes': '512x512', 'type': 'image/png', 'purpose': 'maskable'},
        {'src': '/monochrome-512.png', 'sizes': '512x512', 'type': 'image/png', 'purpose': 'monochrome'}]}, indent=2) + '\n')

# Social
av = write('social/github-avatar-500.svg', svg(500, 500, f'<rect width="500" height="500" fill="{NIGHT}"/><g transform="translate(77.6 77.6) scale(2.7)">{mark()}</g>'))
png(av, 'social/github-avatar-500.png', 500, 500)
def banner(bg, fg, sub, rail, name):
    wm, line1, line2, url = TEXT['banner']
    body = (f'<rect width="1280" height="640" fill="{bg}"/><path d="M0 586H1280" stroke="{rail}" stroke-width="2"/>'
            f'<path d="{wm}" fill="{fg}"/><path d="{line1}" fill="{sub}"/><path d="{line2}" fill="{sub}"/>'
            f'<path d="{fill_dot}" fill="{AMBER}"/><path d="{url}" fill="{sub}"/>'
            f'<g transform="translate(820 120) scale(3)">{mark()}</g>')
    content = write(f'social/{name}.svg', svg(1280, 640, body))
    png(content, f'social/{name}.png', 1280, 640)
fill_dot = hexpath((120, 498), 8)
banner(PAPER, NAVY, '#56616F', EDGE, 'banner-1280x640')
banner(NIGHT, '#F2F2F2', '#A8B2C0', '#2C3544', 'banner-dark-1280x640')

# Colours
LIGHT = {'canvas': PAPER, 'surface': WHITE, 'line': EDGE, 'fg': NAVY, 'muted': '#56616F', 'accent': AMBER,
         'accent-text': '#8A5A00', 'accent-strong': AMBER, 'on-accent': NIGHT}
DARK = {'canvas': NIGHT, 'surface': '#1C2330', 'line': '#2C3544', 'fg': '#F2F2F2', 'muted': '#A8B2C0', 'accent': AMBER,
        'accent-text': '#F9BC4A', 'accent-strong': AMBER, 'on-accent': NIGHT}
css = ''.join(f'  --if-{k}: light-dark({LIGHT[k]}, {DARK[k]});\n' for k in LIGHT)
write('colors/palette.css', f""":root {{
  /* The logo colours */
  --if-amber: {AMBER};  /* cells */
  --if-navy: {NAVY};   /* the dark cell, wordmark */
  --if-grey: {GREY};   /* the dark cell's ring */
  --if-night: {NIGHT};  /* square icon */
  --if-white: {WHITE};  /* prompt and lines */

{css}  color-scheme: light dark;
}}
""")
CORE_COLOURS = {'amber': AMBER, 'navy': NAVY, 'grey': GREY, 'night': NIGHT, 'white': WHITE}
write('colors/tokens.json', json.dumps({'color': {'core': CORE_COLOURS, 'light': LIGHT, 'dark': DARK}}, indent=2) + '\n')
body = '<rect width="1200" height="240" fill="#FFFFFF"/>'
for i, (key, col) in enumerate(CORE_COLOURS.items()):
    x = 30 + i * 232
    t = WHITE if key in ('navy', 'night') else NAVY
    body += (f'<rect x="{x}" y="30" width="212" height="180" rx="18" fill="{col}" stroke="{EDGE}" stroke-width="2"/>'
             f'<text x="{x + 20}" y="150" font-family="Inter, sans-serif" font-size="24" font-weight="600" fill="{t}">{key.title()}</text>'
             f'<text x="{x + 20}" y="182" font-family="Inter, sans-serif" font-size="20" fill="{t}">{col}</text>')
pal = write('colors/palette.svg', svg(1200, 240, body, 'Infraflow palette'))
png(pal, 'colors/palette.png', 1200)

def lum(h):
    c = [int(h[i:i + 2], 16) / 255 for i in (1, 3, 5)]
    c = [x / 12.92 if x <= 0.03928 else ((x + 0.055) / 1.055) ** 2.4 for x in c]
    return 0.2126 * c[0] + 0.7152 * c[1] + 0.0722 * c[2]
def cr(a, b):
    hi, lo = sorted((lum(a), lum(b)), reverse=True)
    return f'{(hi + 0.05) / (lo + 0.05):.1f}'

rows = ''.join(f'| {k} | {LIGHT[k]} | {DARK[k]} | {cr(LIGHT[k], LIGHT["canvas"])} / {cr(DARK[k], DARK["canvas"])} |\n'
               for k in ('fg', 'muted', 'accent-text'))
write('README.md', f"""# Infraflow Brand Kit

The brand for **Infraflow**, a small, security-first homelab you build one step at a time.

![Infraflow](logo/svg/infraflow-symbol.svg)

The mark is a honeycomb: three large cells, one holding the terminal you deploy from, with two small ones flowing out, the smallest carrying server lines.

## Which File to Use

- **Main logo, no square:** `logo/svg/infraflow-symbol.svg`, or `infraflow-lockup.svg` with the name. Use this wherever you can. The mark is the same on light and dark; `-white` files are for dark backgrounds.
- **Secondary logo, in a square:** only where a site asks for a square upload. `logo/svg/infraflow-icon.svg` (dark square) or `infraflow-icon-light.svg` (white square); `-on-dark` has a slightly lifted square for dark pages.
- **GitHub avatar:** `social/github-avatar-500.png`.
- **Repo social preview:** `social/banner-1280x640.png` (or the `-dark` one).

## What's Inside

- `logo/svg` and `logo/png`: symbol, both squares, lockup, stacked, wordmark and one-colour versions.
- `icons`: square PNGs from 16 to 1024 px (dark, `-on-dark` and `-light`), `favicon.ico`, `favicon.svg`, `apple-touch-icon-180.png`, `android-chrome-*`, `maskable-*`, `monochrome-*` and `site.webmanifest`. At 48 px and below the two small cells are left out so the icon stays clear.
- `social`: GitHub avatar and banners.
- `colors`: `palette.css`, `tokens.json`, `palette.svg` and `palette.png`.
- `scripts`: `build_kit.py` rebuilds every file (needs `cairosvg` and `Pillow`).

## README Header

Paths assume the kit sits in `docs/brand/`.

```html
<p align="center">
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="docs/brand/logo/svg/infraflow-lockup-white.svg">
    <img alt="Infraflow" src="docs/brand/logo/svg/infraflow-lockup.svg" width="280">
  </picture>
</p>
```

## Colours

| Core | Value | Use |
|---|---|---|
| Amber | {AMBER} | Cells, accent |
| Navy | {NAVY} | Dark cell, wordmark and text on light |
| Grey | {GREY} | The dark cell's ring |
| Night | {NIGHT} | Square icon, dark canvas |
| White | {WHITE} | Terminal symbol and server lines |

Text colours, with contrast against the canvas (light / dark):

| Token | Light | Dark | Contrast |
|---|---|---|---|
{rows}
Amber is {cr(AMBER, PAPER)}:1 on the light canvas, so there it is for shapes, not small text.

## Rules

- Keep the cells where they are. Don't recolour, rotate, stretch, outline or add shadows or gradients.
- Leave clear space around the mark of at least a quarter of its width.
- In text, write "Infraflow" with a capital I.
""")

os.makedirs(os.path.join(OUT, 'scripts'), exist_ok=True)
for f in ('build_kit.py', 'lettering.json'):
    shutil.copy(os.path.join(HERE, f), os.path.join(OUT, 'scripts', f))
z = os.path.join(OUT, 'infraflow-brand-kit.zip')
files = sorted(os.path.relpath(os.path.join(d, f), OUT) for d, _, fs in os.walk(OUT) for f in fs if not f.endswith('.zip'))
with zipfile.ZipFile(z, 'w', zipfile.ZIP_DEFLATED) as zf:
    for f in files:
        zf.write(os.path.join(OUT, f), 'brand/' + f)
print(len(files), 'files')
