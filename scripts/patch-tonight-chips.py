#!/usr/bin/env python3
"""Fix the cut-off chips in "What should I open tonight?".

The food chips (#food-chips, 9 chips) and occasion chips
(#occasion, 3 chips) were single horizontally scrollable rows,
so the chips at the right edge were sliced mid-word ("Roast..." /
"Something spe..."). The fix is CSS only (new snippet
scripts/snippets/tonight-chips.css, inserted last in the style
block so it wins ties over the scrollable-row rules in
chips.css): the food chips become a 2-column grid with the 9th
chip (Celebration) spanning the full width of the final row, and
the occasion chips become one row of three equal-width chips
(flex:1). Nothing is cut off and nothing scrolls; text may wrap
to a second line inside a chip instead of being clipped, and
rows stretch so every chip stays the same height. The cellar
filter chips (#chips) and every other scrollable chip row are
untouched. No behaviour, colour or selected-state change; the
tonight picker's logic, the tab bar, FAB and bottle cards are
untouched.

Style: same as scripts/patch-chips.py — idempotent, fail
loudly on a missing or ambiguous anchor.

Usage: python3 scripts/patch-tonight-chips.py
"""
import os
import sys

BASE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
HTML = os.path.join(BASE, "public", "index.html")
SNIP = os.path.join(BASE, "scripts", "snippets")
PUSH = os.path.join(BASE, "scripts", "push-to-github.py")
PATCHES = os.path.join(BASE, "PATCHES.md")

MARKER = "/* ---------- tonight picker chips (no cut-off) ----------"

DOCS = """
## Tonight picker chips (no cut-off)

- The food chips (#food-chips, 9 chips) and occasion chips
  (#occasion, 3 chips) in "What should I open tonight?" were
  single horizontally scrollable rows, so the chips at the right
  edge were sliced mid-word ("Roast..." / "Something spe...").
  Fix (snippet `scripts/snippets/tonight-chips.css`, applied by
  `scripts/patch-tonight-chips.py`): the food chips are now a
  2-column grid with equal-width chips and the 9th chip
  (Celebration) spanning the full width of the final row, so
  there is no orphan; the occasion chips are one row of three
  equal-width chips (`flex:1`). Nothing is cut off and nothing
  scrolls; text may wrap to a second line inside a chip instead
  of being clipped, and rows stretch so every chip stays the
  same height. The cellar filter chips (#chips) and every other
  scrollable chip row are untouched — they keep scrolling. No
  colour, selected-state or behaviour change.
- Verification (11 Dec 2026): `npm run build` passes; inline JS
  parses; jsdom render checks (harness in
  `/tmp/verify/verify-tonight-chips.js`) — seeded cellar
  (Errazuriz 2024, Catena Malbec 2023 rated 8, Cloudy Bay
  Sauvignon Blanc 2023 wishlist) at ~390px: food chips computed
  as a 2-column grid with the 9th chip spanning both columns,
  occasion chips as one equal-width flex row, no horizontal
  overflow on either row, tapping a food chip and an occasion
  chip still selects them, "Pick a bottle" still produces a
  pick, filter chips still scroll, tab bar and FAB still work,
  no JS errors. jsdom has no layout engine, so "fully visible"
  rests on the computed styles (grid / flex, no overflow-x,
  wrapping text) and structure, not measured pixel positions.
"""


def fail(msg):
    raise SystemExit("patch-tonight-chips: " + msg)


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
        print("patch-tonight-chips: already applied")
        return 0
    css = read(os.path.join(SNIP, "tonight-chips.css")).rstrip("\n")

    # --- tonight chips CSS last in the style block, so it wins ties ---
    s = replace_once(s, "</style>", css + "\n</style>", "style block end")

    # --- push script: new files go in the one-commit push ---
    push = read(PUSH)
    push = replace_once(push, '    "scripts/snippets/design2.js",\n',
        '    "scripts/snippets/design2.js",\n'
        '    "scripts/patch-tonight-chips.py",\n'
        '    "scripts/snippets/tonight-chips.css",\n',
        "push FILES list")
    with open(PUSH, "w", encoding="utf-8") as f:
        f.write(push)
    print("patch-tonight-chips: updated scripts/push-to-github.py")

    # --- docs ---
    patches = read(PATCHES)
    if not patches.endswith("\n"):
        patches += "\n"
    with open(PATCHES, "w", encoding="utf-8") as f:
        f.write(patches + DOCS)
    print("patch-tonight-chips: updated PATCHES.md")

    with open(HTML, "w", encoding="utf-8") as f:
        f.write(s)
    print("patch-tonight-chips: applied to public/index.html")
    return 0


if __name__ == "__main__":
    sys.exit(main())
