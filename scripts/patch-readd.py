#!/usr/bin/env python3
"""Add a sixth button, "Re-add a favourite", to the "Scan & add" grid.

The grid had five buttons (Scan a bottle, Add by hand, Scan in the
shop, Scan a wine list, Scan barcode) in a 2-column grid, leaving the
sixth cell empty. The new button opens a sheet listing Craig's
finished bottles (list "cellar", qty 0), most recently finished
first, showing vintage + name, producer · region, and his last
rating where he gave one. Tapping one adds a bottle back into the
cellar (qty + 1, list "cellar") and confirms with a toast, reusing
the existing save/render/toast and bottle-count logic — nothing is
duplicated. With no finished bottles the sheet shows an honest
empty state instead of a blank list.

Applied by scripts/patch-readd.py (snippets
scripts/snippets/readd.css and readd.js); idempotent, fails loudly
on a missing or ambiguous anchor.

Usage: python3 scripts/patch-readd.py
"""
import os
import sys

BASE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
HTML = os.path.join(BASE, "public", "index.html")
SNIP = os.path.join(BASE, "scripts", "snippets")
PUSH = os.path.join(BASE, "scripts", "push-to-github.py")
PATCHES = os.path.join(BASE, "PATCHES.md")
README = os.path.join(BASE, "README.md")

MARKER = "/* ---------- re-add a favourite ---------- */"

BUTTON = """    <button class="btn gold" id="btn-readd" type="button">
      <svg width="21" height="21" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M12 20.5C7 16.5 4 13.6 4 10.2 4 7.6 6 5.5 8.5 5.5c1.5 0 2.8.8 3.5 2 .7-1.2 2-2 3.5-2C18 5.5 20 7.6 20 10.2c0 3.4-3 6.3-8 10.3z"/></svg>
      Re-add a favourite
    </button>"""

OVERLAY = """  <div class="overlay" id="ov-readd" role="dialog" aria-modal="true" aria-labelledby="readd-title">
    <div class="sheet">
      <div class="sheet-head"><h2 id="readd-title">Re-add a favourite</h2><button class="x" type="button" data-close aria-label="Close">✕</button></div>
      <div class="readd-list" id="readd-list" data-dynamic></div>
    </div>
  </div>

"""

DOCS = """
## Re-add a favourite (`scripts/patch-readd.py`)

- The "Scan & add" grid had five buttons, leaving the sixth cell
  empty. A sixth button, "Re-add a favourite" (heart glyph, same
  `btn gold` styling as the other secondary buttons), makes a clean
  2 columns x 3 rows grid; "Scan a bottle" stays the burgundy
  primary in the first cell. Applied by
  `scripts/patch-readd.py` (snippets `scripts/snippets/readd.css`
  and `readd.js`); idempotent, fails loudly on a missing or
  ambiguous anchor.
- Tapping it opens a sheet (`ov-readd`, same overlay pattern as
  the scan sheet) listing finished bottles (`isFinished`: list
  "cellar", qty 0), most recently finished first by last drink
  date, then newest added. Each row shows the bottle thumbnail,
  vintage + name, producer · region, and the last rating where
  one was given (filled glasses + number, plus the last-drunk
  date). Tapping a row adds one bottle back (`qty` + 1, list
  "cellar") via the existing `save()` / `render()` / `toast()`,
  closes the sheet and confirms ("Added back to your cellar —
  2023 Catena Malbec."). With no finished bottles the sheet shows
  an honest empty state ("Nothing finished yet — log a bottle as
  drunk and it will wait here, ready to re-add.") instead of a
  blank list.
- Verification (11 Dec 2026): `npm run build` passes; inline JS
  parses; jsdom render checks (harness in
  `/tmp/verify/verify-readd.js`) — seeded cellar (Errazuriz 2024
  in cellar, Catena Malbec 2023 finished with a drink logged at 9
  on 5 Dec 2026, a second finished wine with an older last drink,
  Cloudy Bay Sauvignon Blanc 2023 wishlist) and a no-finished
  cellar: 6 buttons in 3 rows of 2, the sheet opens with the
  finished list in most-recently-finished order, tapping a row
  adds the bottle back (qty 0 → 1, status back in cellar) with a
  toast, the empty state shows when nothing is finished, and tab
  bar / FAB / scan flows / tonight picker / chips / sort / cards
  / backup all still work, no JS errors. jsdom has no layout
  engine, so row/column layout rests on structure and computed
  styles, not measured pixel positions.
"""

README_BULLET = """
- **Re-add a favourite:** a sixth button in the "Scan & add" grid
  (clean 3×2 grid) opens a sheet of finished bottles, most recently
  finished first; tapping one adds a bottle back into the cellar.
  Applied by `scripts/patch-readd.py`; see `PATCHES.md`.
"""


def fail(msg):
    raise SystemExit("patch-readd: " + msg)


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


def main():
    s = read(HTML)
    if MARKER in s:
        print("patch-readd: already applied")
        return 0
    css = read(os.path.join(SNIP, "readd.css")).rstrip("\n")
    js = read(os.path.join(SNIP, "readd.js")).rstrip("\n")

    # --- 6th button, after Scan barcode in the Scan & add grid ---
    s = replace_once(s,
        "      Scan barcode\n    </button>",
        "      Scan barcode\n    </button>\n" + BUTTON,
        "barcode button")

    # --- re-add sheet, before the add/edit form overlay ---
    s = replace_once(s,
        "<!-- Add / edit wine -->",
        OVERLAY + "<!-- Add / edit wine -->",
        "add/edit form comment")

    # --- re-add CSS last in the style block, so it wins ties ---
    s = replace_once(s, "</style>", css + "\n</style>", "style block end")

    # --- re-add JS helpers before render() ---
    s = replace_once(s, "/* ---------- render ---------- */",
                     js + "\n/* ---------- render ---------- */", "readd js insert")

    # --- push script: new files go in the one-commit push ---
    push = read(PUSH)
    push = replace_once(push, '    "scripts/snippets/tonight-chips.css",\n',
        '    "scripts/snippets/tonight-chips.css",\n'
        '    "scripts/patch-readd.py",\n'
        '    "scripts/snippets/readd.css",\n'
        '    "scripts/snippets/readd.js",\n',
        "push FILES list")
    with open(PUSH, "w", encoding="utf-8") as f:
        f.write(push)
    print("patch-readd: updated scripts/push-to-github.py")

    # --- docs ---
    patches = read(PATCHES)
    if not patches.endswith("\n"):
        patches += "\n"
    with open(PATCHES, "w", encoding="utf-8") as f:
        f.write(patches + DOCS)
    print("patch-readd: updated PATCHES.md")
    readme = read(README)
    readme = replace_once(readme,
        "  search. Applied by `scripts/patch-design2.py`; see `PATCHES.md`.",
        "  search. Applied by `scripts/patch-design2.py`; see `PATCHES.md`."
        + README_BULLET,
        "README bullet")
    with open(README, "w", encoding="utf-8") as f:
        f.write(readme)
    print("patch-readd: updated README.md")

    with open(HTML, "w", encoding="utf-8") as f:
        f.write(s)
    print("patch-readd: applied to public/index.html")
    return 0


if __name__ == "__main__":
    sys.exit(main())
