#!/usr/bin/env python3
"""Fix the filter-chip rows on public/index.html so they never wrap.

The cellar filter chips ("All wines" / "In the cellar" / "Finished" /
"Wishlist") wrapped unevenly — three on the first row, "Wishlist"
orphaned alone on the second. The fix is CSS only (new snippet
scripts/snippets/chips.css, inserted last in the style block so it
wins ties): the cellar filter row, the food chips and the occasion
chips become single horizontally scrollable rows — no wrapping,
chips never shrink or wrap mid-word, uniform height. The flavour
chips on the add / log-a-drink forms are a multi-select cloud and
keep wrapping; they are not touched. No behaviour, colour or
selected-state change; the tab bar, FAB and bottle cards are
untouched.

Style: same as scripts/patch-professional.py — idempotent, fail
loudly on a missing or ambiguous anchor.

Usage: python3 scripts/patch-chips.py
"""
import os
import sys

BASE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
HTML = os.path.join(BASE, "public", "index.html")
SNIP = os.path.join(BASE, "scripts", "snippets")
PUSH = os.path.join(BASE, "scripts", "push-to-github.py")
PATCHES = os.path.join(BASE, "PATCHES.md")

MARKER = "/* ---------- filter chip rows ----------"

DOCS = """
## Filter chip rows (single scrollable row)

- The cellar filter chips, the food chips and the occasion chips are
  single horizontally scrollable rows (`flex-wrap:nowrap`,
  `overflow-x:auto`, chips `flex:none` + `white-space:nowrap`,
  min-height 44px), so no chip is orphaned on a second row and every
  chip in a row is the same height. The flavour chips on the add /
  log-a-drink forms are a multi-select cloud and keep wrapping.
- No edge fade: a static fade would dim the last chip even when the
  row is scrolled all the way right; the chip cut off at the right
  edge is the scroll hint. No colour or selected-state change.
- Verification (11 Dec 2026): `npm run build` passes; inline JS
  parses; jsdom render checks (harness in
  `/tmp/verify/verify-chips.js`) — seeded cellar (Errazuriz 2024,
  Catena Malbec 2023 rated 8, Cloudy Bay Sauvignon Blanc 2023
  wishlist): chip rows computed as single non-wrapping scrollable
  rows, tapping each filter chip filters the list, flavour chips
  still wrap, tab bar and FAB still work, no JS errors. jsdom has
  no layout engine, so "one row" rests on the computed styles
  (nowrap + no-shrink + no-wrap text), not measured positions.
"""


def fail(msg):
    raise SystemExit("patch-chips: " + msg)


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
        print("patch-chips: already applied")
        return 0
    css = read(os.path.join(SNIP, "chips.css")).rstrip("\n")

    # --- chips CSS last in the style block, so it wins ties ---
    s = replace_once(s, "</style>", css + "\n</style>", "style block end")

    # --- push script: new files go in the one-commit push ---
    push = read(PUSH)
    push = replace_once(push, '    "scripts/patch-professional.py",\n',
        '    "scripts/patch-professional.py",\n'
        '    "scripts/patch-chips.py",\n'
        '    "scripts/snippets/chips.css",\n',
        "push FILES list")
    with open(PUSH, "w", encoding="utf-8") as f:
        f.write(push)
    print("patch-chips: updated scripts/push-to-github.py")

    # --- docs ---
    patches = read(PATCHES)
    if not patches.endswith("\n"):
        patches += "\n"
    with open(PATCHES, "w", encoding="utf-8") as f:
        f.write(patches + DOCS)
    print("patch-chips: updated PATCHES.md")

    with open(HTML, "w", encoding="utf-8") as f:
        f.write(s)
    print("patch-chips: applied to public/index.html")
    return 0


if __name__ == "__main__":
    sys.exit(main())
