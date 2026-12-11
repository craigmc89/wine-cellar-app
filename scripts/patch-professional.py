#!/usr/bin/env python3
"""Apply the professional redesign to public/index.html.

Bottom tab bar (Cellar / Scan / Tonight / Wishlist / More) over the
same tasting-notebook design, a floating burgundy scan button, a
launch splash, consistent bottle cards (rating as a pill badge,
top-right), one type/spacing scale, skeleton shimmer while prices and
scores are being checked, and a proper app icon (favicon SVG +
apple-touch-icon + 192/512 PNGs drawn with Pillow). The login page
gets the same icon. No feature, field or behaviour changes: the
existing sections are only re-parented into tab panels, the wishlist
grid is one node moved between the Cellar panel and the Wishlist tab
at runtime, and the scan sheet just taps the existing buttons.

Style: same as scripts/patch-notebook.py — idempotent, fail loudly on
a missing or ambiguous anchor, made of small exact replacements plus
line splices (for the tab panels, where whole sections move).

Usage: python3 scripts/patch-professional.py
"""
import os
import shutil
import sys

BASE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
HTML = os.path.join(BASE, "public", "index.html")
SNIP = os.path.join(BASE, "scripts", "snippets")
LOGIN = os.path.join(BASE, "app", "login", "page.tsx")
PUSH = os.path.join(BASE, "scripts", "push-to-github.py")


def fail(msg):
    raise SystemExit("patch-professional: " + msg)


def read(path):
    with open(path, "r", encoding="utf-8") as f:
        return f.read()


def replace_once(s, old, new, label):
    n = s.count(old)
    if n == 0:
        fail("anchor not found: " + label)
    if n > 1:
        fail("anchor not unique (%d): %s" % (n, label))
    return s.replace(old, new, 1)


def find_line(lines, needle, label):
    hits = [i for i, line in enumerate(lines) if needle in line]
    if len(hits) != 1:
        fail("line anchor %s (%d hits): %s" % (label, len(hits), needle))
    return hits[0]


def extract_block(lines, start_needle, end_text, label):
    """Lines from the line containing start_needle to the first later
    line whose stripped text is end_text, inclusive."""
    start = find_line(lines, start_needle, label + " start")
    end = None
    for i in range(start + 1, len(lines)):
        if lines[i].strip() == end_text:
            end = i
            break
    if end is None:
        fail(label + " end not found")
    return lines[start:end + 1]


SPLASH = (
    '<div class="splash" aria-hidden="true">'
    '<svg viewBox="0 0 64 64" aria-hidden="true">'
    '<path d="M18 13 H46 A14 21 0 0 1 18 13 Z" fill="#FFFDF9"/>'
    '<path d="M22 20 H42 A10 11 0 0 1 22 20 Z" fill="#8A2A40"/>'
    '<rect x="30.5" y="34" width="3" height="11" fill="#FFFDF9"/>'
    '<rect x="23" y="45" width="18" height="3.5" rx="1.75" fill="#FFFDF9"/>'
    '</svg><span class="splash-name">Wine Cellar</span></div>'
)

ICON = (
    '<svg width="23" height="23" viewBox="0 0 24 24" fill="none" '
    'stroke="currentColor" stroke-width="1.8" stroke-linecap="round" '
    'stroke-linejoin="round" aria-hidden="true">'
)


def tab_button(tab, label, inner):
    pressed = "true" if tab == "cellar" else "false"
    return ('    <button type="button" class="tabbar-btn" data-tab="%s" '
            'aria-pressed="%s">%s%s</svg><span>%s</span></button>'
            % (tab, pressed, ICON, inner, label))


CHROME = [
    '  <nav class="tabbar" aria-label="Sections">',
    tab_button("cellar", "Cellar",
               '<path d="M7 3h10v5a5 5 0 0 1-10 0V3z"/>'
               '<path d="M12 13v6M8.5 21h7"/>'),
    tab_button("scan", "Scan",
               '<path d="M4 8h3l2-3h6l2 3h3v11H4z"/>'
               '<circle cx="12" cy="13" r="3.6"/>'),
    tab_button("tonight", "Tonight",
               '<path d="M5 4h14l-7 8-7-8z"/><path d="M12 12v7M8.5 21h7"/>'),
    tab_button("wishlist", "Wishlist",
               '<path d="M12 20.5C7 16.5 4 13.6 4 10.2 4 7.6 6 5.5 8.5 5.5'
               'c1.5 0 2.8.8 3.5 2 .7-1.2 2-2 3.5-2C18 5.5 20 7.6 20 10.2'
               'c0 3.4-3 6.3-8 10.3z"/>'),
    tab_button("more", "More",
               '<circle cx="5" cy="12" r="1.6" fill="currentColor" stroke="none"/>'
               '<circle cx="12" cy="12" r="1.6" fill="currentColor" stroke="none"/>'
               '<circle cx="19" cy="12" r="1.6" fill="currentColor" stroke="none"/>'),
    '  </nav>',
    '  <button type="button" class="fab" id="fab-scan" aria-label="Scan a bottle">',
    '    <svg width="26" height="26" viewBox="0 0 24 24" fill="none" '
    'stroke="currentColor" stroke-width="1.8" stroke-linecap="round" '
    'stroke-linejoin="round" aria-hidden="true">'
    '<path d="M4 8h3l2-3h6l2 3h3v11H4z"/><circle cx="12" cy="13" r="3.6"/></svg>',
    '  </button>',
    '  <div class="overlay" id="ov-scan" role="dialog" aria-modal="true" aria-labelledby="scan-title">',
    '    <div class="sheet">',
    '      <div class="sheet-head"><h2 id="scan-title">Scan &amp; add</h2>'
    '<button class="x" type="button" data-close aria-label="Close">\u2715</button></div>',
    '      <div class="scan-options">',
    '        <button type="button" class="scan-opt" data-target="btn-scan">'
    + ICON + '<path d="M4 8h3l2-3h6l2 3h3v11H4z"/>'
    '<circle cx="12" cy="13" r="3.6"/></svg>'
    '<span>Scan a bottle<small>Photograph the label</small></span></button>',
    '        <button type="button" class="scan-opt" data-target="btn-barcode">'
    + ICON + '<path d="M4 6v12M8 6v12M11 6v12M14.5 6v12M18 6v12M20.5 6v12"/></svg>'
    '<span>Scan barcode<small>Point the camera at the barcode</small></span></button>',
    '        <button type="button" class="scan-opt" data-target="btn-shop">'
    + ICON + '<path d="M5 8h14l-1.2 12H6.2z"/>'
    '<path d="M8.5 10V6.5a3.5 3.5 0 0 1 7 0V10"/></svg>'
    '<span>Scan in the shop<small>Check the price before you buy</small></span></button>',
    '        <button type="button" class="scan-opt" data-target="btn-winelist">'
    + ICON + '<path d="M6 3h12v18l-2-1.4L14 21l-2-1.4L10 21l-2-1.4L6 21z"/>'
    '<path d="M9 8h6M9 12h6M9 16h4"/></svg>'
    '<span>Scan a wine list<small>Best picks from a restaurant list</small></span></button>',
    '        <button type="button" class="scan-opt" data-target="btn-add">'
    + ICON + '<path d="M12 5v14M5 12h14"/></svg>'
    '<span>Add by hand<small>Type the name in yourself</small></span></button>',
    '      </div>',
    '    </div>',
    '  </div>',
]


def make_icons():
    """Draw the burgundy + cream wine-glass icon as PNGs with Pillow.
    Deterministic, so re-running the patch writes identical bytes."""
    try:
        from PIL import Image, ImageDraw
    except ImportError:
        fail("Pillow is required to draw the app icons")

    def draw(size):
        s = 4  # supersample, then downscale for smooth edges
        img = Image.new("RGB", (size * s, size * s), (110, 33, 51))
        d = ImageDraw.Draw(img)

        def u(v):
            return int(round(v * size * s))

        cream = (255, 253, 249)
        wine = (138, 42, 64)
        # Bowl: bottom half of an ellipse — flat top at y=0.20, bottom 0.54.
        d.pieslice([u(0.28), u(-0.14), u(0.72), u(0.54)], 0, 180, fill=cream)
        # Wine fill inside the bowl.
        d.pieslice([u(0.31), u(0.12), u(0.69), u(0.52)], 0, 180, fill=wine)
        # Stem + foot.
        d.rectangle([u(0.485), u(0.54), u(0.515), u(0.72)], fill=cream)
        d.rounded_rectangle([u(0.36), u(0.72), u(0.64), u(0.755)],
                            radius=u(0.018), fill=cream)
        return img.resize((size, size), Image.LANCZOS)

    for size, name, rounded in ((180, "apple-touch-icon.png", False),
                                (192, "icon-192.png", True),
                                (512, "icon-512.png", True)):
        img = draw(size)
        path = os.path.join(BASE, "public", name)
        if rounded:
            mask = Image.new("L", (size, size), 0)
            md = ImageDraw.Draw(mask)
            md.rounded_rectangle([0, 0, size - 1, size - 1],
                                 radius=int(size * 0.225), fill=255)
            out = Image.new("RGBA", (size, size), (0, 0, 0, 0))
            out.paste(img.convert("RGBA"), (0, 0), mask)
            out.save(path)
        else:
            img.save(path)
        print("patch-professional: wrote public/%s (%dx%d)" % (name, size, size))


def main():
    s = read(HTML)
    if "pro-tabs" in s or "tab-panel" in s:
        print("patch-professional: already applied")
        return 0
    css = read(os.path.join(SNIP, "professional.css")).rstrip("\n")
    js = read(os.path.join(SNIP, "professional.js")).rstrip("\n")

    lines = s.split("\n")

    # --- head: real icon files replace the inline data-URI icon ---
    icon_i = find_line(lines, 'rel="apple-touch-icon"', "apple touch icon")
    lines[icon_i] = (
        '  <link rel="icon" type="image/svg+xml" href="favicon.svg" />\n'
        '  <link rel="apple-touch-icon" href="apple-touch-icon.png" />\n'
        '  <link rel="icon" type="image/png" sizes="192x192" href="icon-192.png" />\n'
        '  <link rel="icon" type="image/png" sizes="512x512" href="icon-512.png" />'
    )

    # --- launch splash right after <body> ---
    body_i = find_line(lines, "<body>", "body open")
    lines[body_i + 1:body_i + 1] = [SPLASH]

    # --- main: re-parent the existing sections into tab panels ---
    main_start = find_line(lines, '<main class="wrap">', "main start")
    main_end = find_line(lines, "</main>", "main end")
    blocks = {
        "stats": extract_block(lines, '<section class="stats"', "</section>", "stats"),
        "actions": extract_block(lines, '<section class="actions"', "</section>", "actions"),
        "search": extract_block(lines, '<div class="search">', "</div>", "search"),
        "chips": extract_block(lines, 'id="chips"', "</nav>", "chips"),
        "grid": [lines[find_line(lines, 'id="wine-grid"', "wine grid")]],
        "tonight": extract_block(lines, 'aria-labelledby="tonight-h"', "</section>", "tonight"),
        "recs": extract_block(lines, 'aria-labelledby="recs-h"', "</section>", "recs"),
        "timeline": extract_block(lines, 'aria-labelledby="timeline-h"', "</section>", "timeline"),
        "value": extract_block(lines, 'aria-labelledby="value-h"', "</section>", "value"),
        "watch": extract_block(lines, 'aria-labelledby="watch-h"', "</section>", "watch"),
        "backup": extract_block(lines, '<section class="panel"', "</section>", "backup"),
    }
    for label, block in blocks.items():
        first = lines.index(block[0])
        if not (main_start < first < main_end):
            fail("block %s is outside <main>" % label)
    new_main = ['<main class="wrap">']
    new_main.append('  <div class="tab-panel active" id="tab-cellar" data-tab="cellar">')
    new_main += blocks["stats"] + blocks["search"] + blocks["chips"] + blocks["grid"]
    new_main.append('  </div>')
    new_main.append('  <div class="tab-panel" id="tab-scan" data-tab="scan">')
    new_main.append('    <h1 class="tab-title">Scan &amp; add</h1>')
    new_main.append('    <p class="tab-lede">Photograph a label or a barcode, check a wine in the shop, or add one by hand.</p>')
    new_main += blocks["actions"]
    new_main.append('  </div>')
    new_main.append('  <div class="tab-panel" id="tab-tonight" data-tab="tonight">')
    new_main += blocks["tonight"] + blocks["recs"]
    new_main.append('  </div>')
    new_main.append('  <div class="tab-panel" id="tab-wishlist" data-tab="wishlist">')
    new_main.append('    <h1 class="tab-title">Wishlist</h1>')
    new_main.append('    <div class="grid-slot" id="wish-slot"></div>')
    new_main += blocks["watch"]
    new_main.append('  </div>')
    new_main.append('  <div class="tab-panel" id="tab-more" data-tab="more">')
    new_main.append('    <h1 class="tab-title">More</h1>')
    new_main += blocks["timeline"] + blocks["value"] + blocks["backup"]
    new_main.append('  </div>')
    new_main.append('</main>')
    lines[main_start:main_end + 1] = new_main

    # --- tab bar + floating scan button + scan options sheet ---
    close_i = find_line(lines, "</main>", "main close")
    lines[close_i + 1:close_i + 1] = CHROME

    s = "\n".join(lines)

    # --- professional CSS last in the style block, so it wins ties ---
    s = replace_once(s, "</style>", css + "\n</style>", "style block end")

    # --- professional JS helpers before render() ---
    s = replace_once(s, "/* ---------- render ---------- */",
                     js + "\n/* ---------- render ---------- */", "professional js insert")

    # --- bottle cards: rating as a pill badge, top-right ---
    s = replace_once(s,
        "    var ratingHTML = rating\n"
        "      ? '<span class=\"row-rating\"><span class=\"rating-num\">'+rating+'</span><span class=\"rating-of\">/10</span><span class=\"row-status\">'+esc(status)+'</span></span>'\n"
        "      : '<span class=\"row-rating\"><span class=\"rating-none\">\u2014</span><span class=\"row-status\">'+esc(status)+'</span></span>';",
        "    var ratingHTML = rating\n"
        "      ? '<span class=\"row-rating\"><span class=\"rating-badge\"><span class=\"rating-num\">'+rating+'</span><span class=\"rating-of\">/10</span></span><span class=\"row-status\">'+esc(status)+'</span></span>'\n"
        "      : '<span class=\"row-rating\"><span class=\"rating-badge rating-none\">\u2014</span><span class=\"row-status\">'+esc(status)+'</span></span>';",
        "rating badge markup")

    # --- icon files ---
    shutil.copyfile(os.path.join(SNIP, "icon.svg"),
                    os.path.join(BASE, "public", "favicon.svg"))
    print("patch-professional: wrote public/favicon.svg")
    make_icons()

    # --- login page: same icon, and the wine emoji becomes the icon ---
    login = read(LOGIN)
    login = replace_once(login,
        '        <div style={{ fontSize: 40, textAlign: "center" }}>\U0001f377</div>',
        '        <img src="/apple-touch-icon.png" alt="" width={72} height={72} style={{ display: "block", margin: "0 auto", borderRadius: 16 }} />',
        "login emoji")
    login = replace_once(login,
        "      <form\n        onSubmit={submit}",
        '      <link rel="icon" type="image/svg+xml" href="/favicon.svg" />\n'
        '      <link rel="apple-touch-icon" href="/apple-touch-icon.png" />\n'
        "      <form\n        onSubmit={submit}",
        "login icon links")
    with open(LOGIN, "w", encoding="utf-8") as f:
        f.write(login)
    print("patch-professional: updated app/login/page.tsx")

    # --- push script: new files go in the one-commit push ---
    push = read(PUSH)
    push = replace_once(push, '    "scripts/snippets/labelscan.js",\n]',
        '    "scripts/snippets/labelscan.js",\n'
        '    "scripts/patch-professional.py",\n'
        '    "scripts/snippets/professional.css",\n'
        '    "scripts/snippets/professional.js",\n'
        '    "scripts/snippets/icon.svg",\n'
        '    "public/favicon.svg",\n'
        '    "public/apple-touch-icon.png",\n'
        '    "public/icon-192.png",\n'
        '    "public/icon-512.png",\n]',
        "push FILES list")
    with open(PUSH, "w", encoding="utf-8") as f:
        f.write(push)
    print("patch-professional: updated scripts/push-to-github.py")

    with open(HTML, "w", encoding="utf-8") as f:
        f.write(s)
    print("patch-professional: applied to public/index.html")
    return 0


if __name__ == "__main__":
    sys.exit(main())
