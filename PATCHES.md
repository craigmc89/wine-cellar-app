# Frontend patches (what `scripts/patch-frontend.py` changes)

The served page is the GitHub Pages dashboard (`index.html`, 6,142
lines) with a minimal server adapter patched in. The patch script
(`scripts/patch-frontend.py`) takes that file as input and writes
`public/index.html`. Re-run it against a newer GitHub Pages export to
regenerate the page after dashboard edits. Nothing else in the file
is changed — design, features and wording are untouched.

## 1. Server adapter block (inserted right after `STORE_KEY`)

- `buildServerEnvelope()` — builds the envelope the server stores:
  `{ savedAt, wines, recEnrichment, watchAuto, recDismissed }`.
- `queueServerSync()` / `syncServerSoon()` — debounced (1,200 ms)
  PUT of the envelope to `/api/state` after any change.
- `loadServerState()` — GET `/api/state` on start; if the server has
  a cellar, it becomes the local state (and is written to the device
  copies as a cache). If the server has nothing yet, the local state
  is uploaded once.
- `serverFetchText(url)` / `serverFetchBlob(url)` — call
  `/api/fetch` and `/api/fetch-blob` first; fall back to the original
  direct fetch if the proxy fails (offline, or a host the proxy
  refuses).
- `serverExtras` — envelope keys the frontend does not own (for
  example `priceWatchRun`, the cron summary) are kept and sent back
  unchanged, so the cron's notes are never wiped by a save.

## 2. Lookup functions

- `fetchText` / `fetchBlob` were renamed to `fetchTextDirect` /
  `fetchBlobDirect`. The names `fetchText` / `fetchBlob` now point at
  the server-first wrappers above, so every existing lookup (details,
  reviews, images, prices, wine-list OCR results) goes through the
  server with no other code changes.

## 3. Save / load hooks

- `save()` now builds the server envelope and queues a server sync,
  in addition to its existing IndexedDB / localStorage writes (kept
  as a local cache, so the page still works if the server is briefly
  unreachable).
- `init()` loads the server cellar first, then runs the original
  device load as `initFromDevice()`.
- `saveRecEnrichment`, `saveRecDismissed` and the price-watch
  auto-toggle also queue a server sync.

## 4. Copy

- User-facing "on this device" wording was updated to the server
  model (data lives in the cellar database, not the phone).

## 5. Scores from trusted sources (server lookup)

- `SCORES_JS` block (inserted with the adapter): `sanitizeScores()`,
  `fetchServerScores()` (POST `/api/scores`, never throws — a failed
  lookup leaves existing scores alone), `scoresSectionHTML()` (one row
  per source, "No score published" when the score is null).
- `lookupWine()` also fetches the server scores and carries them on
  the lookup object, so scan / add by hand / Scan in the shop /
  Refresh all pick them up; `lookupSummary()` counts them.
- `formState` carries `scores` / `scoresAt` through add / edit /
  shop presets, and the form save writes them onto the wine.
  `attachLookupToSavedWine()` attaches them when a lookup finishes
  after saving. Changing the wine's identity clears them, as it does
  facts and findings.
- The wine detail page shows a "Scores from trusted sources" section
  with a **Refresh scores** button (re-runs just the score lookup and
  saves), and the detail Refresh also updates `w.scores`.
- `sanitizeScores()` runs wherever findings are sanitised (backup
  import + load), so a bad backup cannot smuggle in a bogus score.

## Verification of the patched page

- Inline JS parses (`new Function` check) and every adapter function
  is present.
- Errazuriz seed bottle present; feature markers present: stats,
  scan / shop / wine-list buttons, wine grid, "What should I open
  tonight?", recommendations, timeline, cellar value, price watch,
  backup, Tesseract OCR, grape list, bottle-image hosts.
- Served page is 421,002 bytes (original 410,299 + adapter + scores
  section).

## Post-patch additions (not in this script — do not lose them)

`public/index.html` now also carries additions made after the
server patch, which live only in that file:

- **Scores** (scores agent): `/api/scores` lookup and the "Scores
  from trusted sources" section on each wine's page.
- **Barcode scanner, price history chart, premium polish:**
  applied by `scripts/patch-premium.py` (snippets in
  `scripts/snippets/`, new route `app/api/barcode/route.ts`).
  Re-running `patch-frontend.py` would drop all of these. If the
  page ever needs regenerating from the GitHub Pages source, run
  `patch-frontend.py` first, then re-run `patch-premium.py` and
  `patch-notebook.py` in that order (both are idempotent and refuse
  to apply twice), and re-apply the scores changes from the scores
  agent's own notes.

## Warm tasting-notebook restyle (`scripts/patch-notebook.py`)

Restyles the served page as a warm tasting notebook — linen
background, burgundy primary, serif bottle names — without removing
or changing any feature. Applied by `scripts/patch-notebook.py`
(snippets `scripts/snippets/notebook.css` and
`scripts/snippets/notebook.js`); idempotent, fails loudly on a
missing or ambiguous anchor, and verified by re-applying it to the
pre-restyle page and diffing byte-for-byte.
- **Look:** `:root` redefined to the notebook palette (#F7F4EE
  background, #FFFDF9 cards, #EFEAE0 fills, #E2DBD0 borders,
  #1F1B18 text, #665E57 secondary, #6E2133 burgundy primary,
  #F2E4E7 selected chips, #2F5D46 in-cellar, #756E68 finished).
  Gold variables are mapped to burgundy, so the gold stats, gold
  buttons and gold accents become burgundy without touching their
  markup. No dark mode, no gold gradients, no heavy shadows. The
  notebook CSS sits last in the `<style>` block so it wins ties.
  Fraunces (serif) + Inter (sans) load from Google Fonts with
  serif/sans fallbacks; meta `color-scheme` / `theme-color` /
  status-bar-style switched to light. The login page
  (`app/login/page.tsx`) was restyled to match by hand (linen,
  white card, burgundy button, serif title).
- **Rows:** one full-width row per wine — thumbnail (own photo,
  official image, or a serif monogram of producer + name initials
  where the bottle illustration used to be), vintage + wine name in
  the serif heading, producer · region, and a right-aligned rating
  column with a tiny style dot (red / white / rosé / orange /
  sparkling). The rating is the average of drink ratings, falling
  back to the wine's own rating. Status ("2 in cellar" / "Wishlist"
  / "Finished") sits under the rating. Badges for grapes, price and
  pulled scores no longer show on the row — all of that data is
  still on the wine's own page.
- **Quick-log form:** name, producer, vintage, then the new tasting
  group (1–10 rating picker, flavour chips, acidity / tannin /
  body steppers), then the short note — all up front. Grape,
  region, country, style, bottle count, price paid, current price,
  target price and where-bought move behind a "More details"
  disclosure; the original field lines are reused verbatim, so
  submit/save behaviour is unchanged.
- **Tasting inputs (new optional fields):** 24 tappable flavour
  chips (max 8 per entry) and three 1–5 steppers (acidity, tannin,
  body), on the add/edit form (wine-level first taste) and the
  log-a-drink form (per tasting). Saved flat on the wine
  (`w.rating` 1–10, `w.flavours`, `w.acidity`/`w.tannin`/`w.body`)
  and on each drink entry (`d.flavours`, `d.acidity`/`d.tannin`/
  `d.body`). `sanitizeWineTasting()` / `sanitizeDrinks()` run in
  both load/import loops, so old entries without them load fine.
  Tasting lines render on the detail page, in the Tastings list
  and in the timeline; nothing renders when nothing was recorded.
- **Empty state:** "Log the bottle on your table" with one
  "Add a wine" button (shown for the All wines / In the cellar
  filters when there is no search query).
- **Verification (11 Dec 2026):** `npm run build` passes cleanly;
  inline JS parses (`node --check`); jsdom render checks against
  the served page — seeded cellar (39/39) and empty cellar (28/28)
  — confirm the linen palette, serif bottle names, four-thing rows,
  pill chips, More details, flavour chips + steppers (chip toggle
  and stepper increment exercised), the empty state and its button
  opening the form, burgundy primary, and every feature marker
  (scan, shop scanner, barcode, wine-list scanner, open tonight,
  cellar value, price watch, recommendations, timeline, search-as-
  you-type, scores, price chart, backup). A full round-trip in
  jsdom (add a wine with rating 8 / Cherry / acidity 3, then log a
  drink with rating 9 / Plum / body 2) saves the tasting fields on
  both entries and decrements the bottle count. One bug found and
  fixed during verification: the empty-state button was hidden by
  default because the default filter is "all", not "cellar".
- **Not verified:** the look on a real iPhone (Safari rendering,
  Google Fonts loading, camera/barcode flows) and the live Vercel
  deploy beyond the GitHub push — Vercel auto-deploys from the repo.

## Deployments: ONE commit per push (Vercel daily limit)

`scripts/push-to-github.py` pushes with the Git Data API: it uploads
only changed files as blobs, builds one tree and one commit, and moves
`main` once — so one push costs exactly **one** Vercel deployment. A
push with no changes makes no commit and triggers nothing.

This matters because the old script made one Contents-API PUT per file
— one commit (and one Vercel deployment) per file, ~30 deployments
per push. On 11 Dec 2026 the repo collected 171 commits in one day
and Vercel Hobby's 100-deployments-a-day limit was hit mid-push
("Deployment rate limited — retry in 24 hours"). Every deployment in
the "What drinkers say" push failed, so the live site stayed on the
14:48 build (notebook restyle, no drinker reviews) even though the
code was on GitHub — the section itself was never the problem. The
fix was a single-commit push once the limit allowed a deployment
through. Never go back to one-commit-per-file pushes.

## "What drinkers say" (`scripts/patch-drinkers.py`)

Community & customer reviews, shown on a wine's page only when
every trusted critic score came back "No score published" — a blank
scores section is a poor answer when drinkers have reviewed the
bottle. Applied by `scripts/patch-drinkers.py` (snippets
`scripts/snippets/drinkers.js` and `scripts/snippets/drinkers.css`);
idempotent, fails loudly on a missing or ambiguous anchor.

- **Server:** `POST /api/drinkers` (`lib/search-server.js` →
  `lookupDrinkerReviews`). Sources, in order: Majestic, Waitrose
  Cellar, The Wine Society, Laithwaites, CellarTracker community
  tasting notes, and — best-effort only, from search snippets —
  Vivino ratings (never fetched directly, never forced). Other UK
  retailers (Virgin Wines, Naked Wines, Tesco, Sainsbury's, Wine
  Direct) are accepted when they surface in the general queries.
  One entry per source, at most six.
- **Acceptance (never guess):** the result or page must name the
  exact wine (producer + name, vintage matched when given; a title
  naming the wine as NV is a different bottling). A star rating must
  sit next to "out of 5" / "/5" / "stars" wording. A review quote
  must read like a review: retailer snippets need review wording
  ("review", "customer", "rated") — sensory language alone is the
  shop's own product description; CellarTracker snippets need
  sensory language — review wording alone is the site's own page
  blurb. A source link is dropped rather than mislinked when a
  search result rebuilds it as a bare listing page (Brave strips
  query strings from CellarTracker URLs). Nothing found returns an
  empty array, shown honestly as "No drinker reviews found yet".
- **Frontend:** `sanitizeDrinkerReviews()` / `fetchServerDrinkers()`
  / `drinkersSectionHTML()` next to the scores block; the section
  sits under the scores on the detail page, labelled "Community &
  customer reviews — not critic scores", reusing the `.finding`
  card (burgundy ★ rating, 1px rules). **Refresh scores** now
  refreshes both scores and drinker reviews in one tap; the
  auto-pull (scan / add by hand / Scan in the shop / Refresh) picks
  them up too, via `formState` and `attachLookupToSavedWine` exactly
  like scores. Results save on the wine (`w.drinkerReviews`,
  `w.drinkerReviewsAt`) and are sanitised on load/import like
  scores.
- **Verification (11 Dec 2026):** `npm run build` passes cleanly;
  inline JS parses (`node --check`); every feature marker still
  present (scan, shop scanner, barcode, wine-list scanner, open
  tonight, cellar value, price watch, recommendations, timeline,
  search-as-you-type, scores, price chart, backup, notebook
  styling). Live lookup via `POST /api/drinkers` on a local dev
  server: Château Margaux 2015 returned one genuine CellarTracker
  community note; Errazuriz Reserva Estate Malbec 2024 returned no
  reviews — confirmed honest by a general web search showing no
  published drinker reviews for that wine. One false positive found
  and fixed during testing: a CellarTracker page blurb ("Community
  wine reviews and ratings on NV …") was accepted as a review; the
  extractor now requires sensory language for CellarTracker notes
  and rejects NV titles, and the genuine note for Catena Malbec
  2023 ("Stags wrote: 91 Points … Integrated fruit, coffee,
  peppery, perfectly balanced…") survives. Verified locally 11 Dec
  2026 in jsdom against the dev server: opening the Errazuriz and
  tapping Refresh scores (real /api/scores + /api/drinkers lookups)
  shows "What drinkers say" with the honest "No drinker reviews
  found yet" and six "No score published". Not verified in a real
  browser: tapping Refresh scores on a phone and watching the
  section appear.

## Label scanner (`scripts/patch-labelscan.py`)

The label scanner used to run one OCR pass (whole photo, contrast
stretch, PSM 6) and take the first lines as producer and name, with
no plausibility check — so Craig's Prima Luna Frascati label (a
screenshot of the bottle in Safari) was read as producer "« Safari"
and name "rr Ri Zine", and the app searched the web for that
gibberish. Applied by `scripts/patch-labelscan.py` (snippet
`scripts/snippets/labelscan.js`); idempotent, fails loudly on a
missing or ambiguous anchor, `--force` re-applies after restoring
from the pre-patch backup.

- **Multi-pass OCR (`readLabelMultiPass`):** pass 1 whole photo,
  contrast stretch, PSM 6; pass 2 whole photo, Otsu binarisation
  (`otsuThreshold`), PSM 6 — binarising keeps light-coloured print
  the stretch can wash out; pass 3 only when the best so far is
  weak, a bottle-band crop (x 0.15–0.85, y 0.20–0.95) at PSM 11
  (sparse text — suits a label with an illustration in the middle).
  Passes are scored (`scoreOcrPass`: confidence of real words +
  bonus per high-confidence word + 25 per wine-vocabulary hit:
  grape, region ×2, country, DOC/DOCG/IGT/IGP/AOC/AOP/
  denominazione/appellation/controllata/garantita/estate/reserva/
  reserve/vineyard/château/domaine) and the best wins. A strong
  read (≥5 real words, wine vocabulary, mean confidence ≥75) stops
  the later passes, so a clean label costs one pass and a hard
  label earns all three. The band crop is what cuts the phone's
  status bar and Safari chrome ("« Safari") out of the read.
- **Defensive parsing (`parseLabelText` reworked):**
  `cleanLabelLine` strips junk punctuation and drops fragments
  (no-vowel tokens, single letters, two-letter tokens not on a
  small allowlist — "Ri" goes, "di"/"de"/"St" stay); `labelLineScore`
  scores lines by real words and wine vocabulary, and lines under
  2 are dropped; lines whose every matched word was read with
  confidence under 50 are dropped (removes hallucinations like
  "SROSCATI", confidence 0); a line that is just a fragment of a
  fuller line ("LUN" inside "PRIMA LUNA") is dropped; descriptor
  lines (contains, sulphites, bottled by, denominazione, …) are
  evidence for region/country, never name/producer candidates; a
  leading junk line is skipped when a later line scores ≥5 (stops
  the neck-capsule/"« Safari" misread becoming the producer); a
  region- or country-only line is not part of the name — unless it
  is the only name line left (FRASCATI is both the region and the
  wine's name). "Frascati" added to `REGIONS` (was missing).
- **Plausibility gate (`labelReadPlausible`):** all three label
  call sites (Scan button, `setFormPhoto`, `setShopPhoto`) now
  fill the form and fire the web lookup ONLY when the parse is
  plausible — a real-word name, ≥2 real words across name +
  producer, `nameScore` ≥4, mean confidence ≥55 with ≥2
  high-confidence (≥60) real words. Otherwise the form is left
  blank and Craig is told what was made out ("I could make out:
  PRIMA LUNA · FRASCATI.") and asked to type the name; the shop
  flow still shows the tappable OCR lines so he can tap the right
  one, but does not auto-lookup. The wine-list reader is untouched.
- **Bugs found and fixed during testing:** (1) the best-pass
  comparison compared a number with the score object
  (`s.score > best.score`), which is always false, so the first
  pass always won — now `best.score.score`; (2) the early-stop bar
  was too low (4 words, one vocabulary hit), so the band pass
  never ran on the Prima Luna label — now 5 words, vocabulary and
  mean confidence ≥75, checked after pass 1 as well as pass 2.
- **Verification (11 Dec 2026):** real tesseract.js 5.1.1 against
  Craig's actual bottle photo plus a synthetic Errazuriz label;
  26/26 checks pass (harness in `~/workspace/ocr-test-scratch/`,
  deleted after the work). Prima Luna Frascati: producer "Prima
  Luna", name "Frascati", region "Frascati", country "Italy",
  plausible, mean confidence 76, all three passes used. Errazuriz
  Reserva Estate Malbec 2024: producer "Errazuriz", name "Reserva
  Estate Malbec", vintage 2024, region "Aconcagua Valley",
  country "Chile", grapes "Malbec", style "Red", plausible, one
  pass. The original gibberish ("« Safari / rr Ri Zine") is
  correctly judged NOT plausible, so no lookup fires. `npm run
  build` passes; inline JS parses (`node --check`); every feature
  marker still present. Not verified in a real browser: scanning
  the Prima Luna bottle on Craig's iPhone and watching the form
  fill in correctly.

## Professional redesign (`scripts/patch-professional.py`)

Bottom tab bar + floating scan button over the same warm notebook
design, so the phone app reads like a bought app instead of one long
scrolling page. Applied by `scripts/patch-professional.py`
(snippets `scripts/snippets/professional.css`,
`professional.js`, `icon.svg`); idempotent, fails loudly on a
missing or ambiguous anchor, and the tab-bar/FAB only appear when
the tab JS is live — if the script ever fails, the whole page shows
exactly as before, with no tab bar.

- **Tabs:** Cellar (stats + search + filters + bottle list), Scan
  (scan a bottle / barcode / in the shop / wine list / add by hand),
  Tonight ("What should I open tonight?" + "Bottles you may like"),
  Wishlist (wishlist + price watch), More (tasting history, cellar
  value, backup). The existing sections are only re-parented into
  `<div class="tab-panel">` wrappers — no section, field, filter or
  behaviour was removed. The wishlist grid is one node: while the
  Wishlist tab is active it is moved into that tab's slot and the
  filter is forced to "wishlist", then it moves home and the previous
  filter is restored.
- **Floating scan button:** one big burgundy circle, fixed
  bottom-centre above the tab bar, opening a scan-options sheet.
  Each option just taps the existing button, so every scan flow is
  unchanged. The bar and button hide while the search keyboard is
  open, so the bar never rides up over the keyboard on iPhone.
- **Bottle cards:** the same row everywhere (list and wishlist) —
  3:4 photo or serif monogram, vintage + name in Fraunces,
  producer · region underneath, your rating as a small pill badge
  top-right, tiny style dot and status underneath. Only the rating
  markup changed (badge span); the row is still built the same way.
- **Type + spacing:** one size each for screen titles, section
  titles, card names, body and captions; tabular numerals for
  vintages, ratings and prices; the 4/8/12/16/24/32px spacing scale
  throughout.
- **Polish:** loading skeletons (shimmer bars, never blank space)
  on recommendation prices while they are being checked, and on the
  score values while Refresh scores is running (a MutationObserver
  watches the button's disabled state); the toast now sits above the
  tab bar + FAB; a burgundy launch splash (glass mark + "Wine
  Cellar") fades on its own and is also removed by JS, so it can
  never stick.
- **App icon + launch screen:** burgundy rounded square with a cream
  wine glass (burgundy wine fill), drawn with Pillow by the patch
  script — `public/favicon.svg`, `public/apple-touch-icon.png`
  (180×180), `public/icon-192.png`, `public/icon-512.png` — linked
  from the page head with relative paths. The login page
  (`app/login/page.tsx`) uses the same icon instead of the 🍷 emoji.
- **Verification (11 Dec 2026):** `npm run build` passes; inline JS
  parses (`node --check`); jsdom render checks (harness in
  `/tmp/verify/verify-professional.js`) — seeded cellar (Errazuriz
  2024, Catena Malbec 2023 ×2 rated 8 with a drink logged at 9,
  Cloudy Bay Sauvignon Blanc 2023 wishlist) 82/82 checks: all five
  tabs reachable, FAB opens the scan sheet and Add by hand opens the
  form, grid moves to the Wishlist tab and back with the filter
  restored, rating badges render, scores show (CellarTracker 91) with
  the checking shimmer, price chart renders, recommendation price
  skeletons show, timeline/value/backup all present; empty cellar
  shows "Log the bottle on your table" with a working Add a wine
  button; every feature marker still present. One harness bug found
  and fixed during testing (price-history entries need a `date`
  field, not `at`). Not verified on a real iPhone: tab-bar/FAB
  placement with the keyboard, the splash, or the home-screen icon.

## Recommendation price deadline (`scripts/patch-rec-price.py`)

- The "Bottles you may like" cards sat on "Finding best price…" for
  minutes in the live test on 11 Dec 2026. Root cause: the price queue
  ran picks strictly one at a time and each `searchWeb` call had no
  overall deadline — only 25s per fetch attempt, with the retry chain
  (server proxy, direct fetch, Brave, each retried once) able to spend
  over three minutes on one pick, so six picks could take ~20 minutes;
  and prices could not start until the whole bottle-image queue had
  drained first. A healthy search measures about 5–11s, so the queue
  was slow, not broken — but with nothing bounding it, it looked stuck.
- Fix (snippet `scripts/snippets/rec-price-deadline.js`): a hard 15s
  deadline per pick — a pick that has not answered is abandoned, the
  card falls back honestly ("Check price") and the queue moves on; a
  late answer is dropped. A failed search now records the attempt
  (`priceTriedAt`), as the no-price branch already did. The price
  queue runs alongside the image queue (at most two searches in
  flight, never the six-way burst that tripped the proxy rate limit),
  so prices no longer wait for every image to drain.
- Verification (11 Dec 2026): `npm run build` passes; inline JS parses;
  jsdom harness (`/tmp/verify/verify-rec-price.js`, stubbed fetch,
  seeded cellar Errazuriz 2024 / Catena Malbec 2023 rated 8 / Cloudy
  Bay 2023 wishlist): hang mode 17/17 — first card falls back at the
  15s deadline, all six settled honestly by ~95s, no card stuck;
  ok mode 15/15 — all six cards show "Best price £17.03" within
  seconds; fail mode 16/16 — all six fall back to "Check price" in
  ~36s; tab bar, FAB, scores, barcode, price history and backup
  markers all present, no page errors. Live server search timed
  separately: 5–11s per query with prices extracting. Caveats: jsdom
  has no layout engine and the harness stubs fetch, so the live
  phone path (Vercel proxy hop, Jina rate limits) was not measured
  end to end; the image queue still has no deadline of its own, so
  the status line can keep saying "Pulling in bottle images…" while
  images are outstanding — that is pre-existing behaviour, out of
  scope here, and honest.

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

## Design improvements, round 2 (`scripts/patch-design2.py`)

Seven design items on the phone app, notebook identity kept
throughout. Applied by `scripts/patch-design2.py` (snippets
`scripts/snippets/design2.css` and `design2.js`); idempotent,
fails loudly on a missing or ambiguous anchor.

- **Bottle page hero:** the detail sheet's top is a profile — big
  bottle photo (132px thumb), the vintage as a large serif number,
  Craig's rating prominent with filled glasses + number. The
  "Vintage" and "Your rating" facts were dropped from the facts
  list because the hero shows them; the sheet opens and closes
  exactly as before.
- **Catalogue photo treatment:** `.thumb` (cards, hero,
  recommendations, timeline) has one soft cream backdrop (#F7F4EE)
  with a gentle shadow and a 1px inset rule, so photos of different
  shapes and backgrounds look uniform. Photos are never cropped or
  distorted.
- **Stats visuals:** a `#stat-visuals` block under the four stat
  numbers, rendered by `renderStatVisuals()` from the real cellar:
  bottles in the cellar by style (Red / White / Rosé / Orange /
  Sparkling, plus Other when present) as small bars, and the
  average rating as a gauge with the tasting count. Honest with
  one bottle (a single bar); hidden entirely with an empty cellar.
- **Card quick actions:** each card carries "Log a drink" (cellar
  wines with bottles left — opens the existing `openDrink` form)
  and a wishlist toggle ("Add to wishlist" / "Move to cellar").
  Both stop propagation so the card itself does not open, and the
  card's click/keydown handlers ignore events from the buttons.
  The toggle is `toggleWineList(w)`, shared with the detail
  sheet's Move button, so the move logic lives in one place.
  In-flow buttons, so they lay out the same at iPad widths.
- **Journal timeline:** each tasting entry now leads with the date
  in serif (`.tl-date`, from `fmtDate`), then the photo, name,
  rating with glasses and note in one entry. Same data, same month
  grouping; the date left the `meta` line.
- **Filled-glass ratings:** `glassesHTML(rating)` renders ten
  small wine-glass SVGs, filled burgundy to the rounded rating,
  outline for the rest; the number stays alongside ("8/10"). Used
  on cards (a row under the meta), in journal entries, on the
  detail hero and in the detail Tastings list. The existing rating
  badge/pill is untouched.
- **Sort control:** a `<select id="sort-by">` next to the search
  on the Cellar tab — Default (current order: cellar, finished,
  wishlist; newest added first), Highest rated, Vintage newest /
  oldest, Price highest / lowest (current price, else price paid),
  Date added newest / oldest. Session-only (`var sortBy`);
  `sortWines(a, b)` replaces the old comparator in `render()`, so
  it composes with the search and filter chips.
- Verification (11 Dec 2026): `npm run build` passes; inline JS
  parses; jsdom render checks (harness in
  `/tmp/verify/verify-design2.js`) — seeded cellar (Errazuriz
  2024, Catena Malbec 2023 rated 8 with a drink logged at 9,
  Cloudy Bay Sauvignon Blanc 2023 wishlist) and empty cellar:
  hero, photo backdrop, stat visuals (including the one-bottle
  case), quick actions (log-a-drink opens the form without the
  detail sheet; wishlist toggle moves the wine and the button
  label follows), journal entries, glass ratings with numbers,
  every sort order reordering the list and composing with search
  + filter chips, and tab bar / FAB / scan / scores / drinkers /
  price history / recommendations / backup all still working, no
  JS errors. jsdom has no layout engine, so pixel positions were
  not measured — structure and computed styles were checked.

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

## Merge on load (`scripts/patch-merge.py`)

- Data-safety fix, 14 Dec 2026. The shared Postgres database was
  only connected that day and was seeded with a 1-bottle cellar,
  while Craig's phone held a fuller on-device copy. The old
  `init()` wrote the server snapshot over both device copies
  (localStorage and IndexedDB) before reading them, so opening the
  app would have destroyed the fuller copy.
- Now `init()` only stashes the server snapshot (`serverSnapshot`;
  `serverExtras`, `recEnrichment`, `watchAuto` and `recDismissed`
  handling unchanged), and `initFromDevice()` union-merges server +
  IndexedDB + localStorage by wine id (`mergeSnapshots` in
  `scripts/snippets/merge.js`): every wine present in any copy
  survives; where the same id exists in more than one copy, the
  copy from the snapshot with the newest `savedAt` wins (ties go to
  the server, then IndexedDB, then localStorage). Wines with no id
  are taken only from the newest snapshot, never duplicated. After
  merging, `save()` pushes the merged cellar back to the server and
  rewrites the device copies whenever the merge differs from the
  server copy or a device copy is missing/stale, so all copies
  converge.
- Unchanged: an empty server (`{wines: null}`) still seeds from the
  device; with no snapshot anywhere the seed bottle still appears;
  a server cellar of `[]` with empty device copies stays empty.
- Known trade-off: a wine deleted on one device can reappear if
  another device still holds an older copy containing it. Keeping
  bottles is preferred over propagating deletions; tombstones would
  be the follow-up if deletions ever need to stick across devices.
- Verification (14 Dec 2026): `npm run build` passes; inline JS
  parses; jsdom harness (stubbed `/api/state`, seeded localStorage;
  jsdom has no IndexedDB, so the device copy is localStorage —
  IndexedDB feeds the same merge) covering: server 1 wine + device
  3 (incl. the server's) merges to 3 and pushes up; server 3 +
  device 1 merges to 3; same id edited in both, newer `savedAt`
  wins either way round; server `{wines: null}` + device 2 seeds
  the server; no snapshots anywhere keeps the seed bottle. Not
  verified on a real phone/iPad — that is Craig opening the app
  once this deploy is live.

## Smarter search, tombstones, complete backups (`scripts/patch-search2.py`)

Craig's picks 1, 2, 3, 4, 7 and 8 from the improvement list
(14 Dec 2026). Applied by `scripts/patch-search2.py` (snippets
`scripts/snippets/search2.js` and `search2.css`); idempotent, fails
loudly on a missing or ambiguous anchor. The server-side parts are
ordinary source files: `lib/search-cache.ts`, caching in the
search/scores/barcode routes, and (phone app only)
`app/api/cron/backup/route.ts`.

- **Match picker (1):** `runFormLookup` is now a wrapper: apply any
  learned alias, rank candidates, and when there is a real choice
  show the picker sheet (`ov-match`, best match highlighted, producer
  · region · country, vintage, thumbnail or serif monogram, source)
  for Craig to tap, with a "None of these — enter manually" escape.
  The old lookup runs unchanged as `runFormLookupDirect` for the
  chosen identity. A single exact match (or no candidates) goes
  straight through, so the common case costs no extra tap; otherwise
  adding a wine costs one tap in exchange for not silently pulling
  another wine's details. Scan in the shop, the wine-list scanner,
  recommendations and the tonight picker do not use the picker;
  search-as-you-type picks pass `skipPicker` (already chosen).
  Barcode and label-scan flows reach the picker through
  `runFormLookup`, as does manual Auto-fill.
- **Ranking (2):** `candidateQueries` searches producer+name+vintage,
  name+region and an accent-folded variant (third phrasing only when
  the first two found little); `scoreCandidate` scores name match
  (40), producer match (30), exact vintage (+25; a different vintage
  scores −10 and is flagged on the candidate, an unconfirmed vintage
  is flagged without penalty), region match (+10), and a small bonus
  for wines already in the cellar or the catalogue. Candidates under
  25 are dropped; the top five show. `lookupWine` also accent-folds
  its first query and appends the region to its second.
- **Fuzzy + aliases (3):** `editDistance` / `fuzzyTokenMatch`
  (1 edit for tokens of 4–7 letters, 2 for 8+) now feed
  search-as-you-type scoring, the relevance producer/name checks and
  candidate ranking, so shorthand and misread labels still match
  (the producer safeguard is loosened only to a near-spelling of the
  same producer, never to a different one). Correcting the
  producer/name after a lookup — in the picker choice or on save —
  records an alias `{from, producer, name}` in the synced envelope
  (`cellarAliases`, capped at 100); `applyAlias` rewrites the typed
  or scanned identity before searching.
- **Search caching (4):** frontend `searchWeb` now POSTs to the
  server's `/api/search` first and falls back to the direct
  DuckDuckGo/Brave route (`searchWebDirect`) on any failure, so
  behaviour is unchanged when the server search is unreachable. The
  server caches in Postgres (`search_cache` table, created on first
  use; in-memory only in local dev without a database), keyed by
  kind + normalised query, never caching failures or empty search
  results. TTLs: price-flavoured search queries 30 minutes (no
  stale-price risk), general search 6 hours, critic scores 7 days,
  barcode resolutions 30 days (not-found 1 day). Both apps share the
  database, so they share the cache.
- **Deletion tombstones (7):** deleting a wine records
  `{id, deletedAt}` (`cellarTombstones` in the envelope, pruned
  after 90 days, capped at 500). `mergeSnapshots` union-merges
  tombstones and aliases alongside wines: a wine whose newest copy
  comes from a snapshot saved before its tombstone is dropped, so a
  deleted wine cannot reappear from another device's older copy; a
  copy saved after the deletion (re-added, or edited on a device
  that had not seen the deletion yet) survives. The union-merge
  rescue for non-deleted wines is unchanged.
- **Complete backups (8):** Export backup writes version 2 —
  `{app, version, exportedAt, wines, tombstones, aliases, extras}`
  (extras: recEnrichment, watchAuto, recDismissed and any
  serverExtras such as the price-watch summary) — and Import restores
  all of it; version-1 exports and bare wine arrays still import
  exactly as before. The phone app adds `GET /api/cron/backup`,
  authenticated by `Authorization: Bearer <CRON_SECRET>` or the
  cellar auth cookie, returning the same export JSON as a download,
  so a weekly Muse scheduled job can fetch it and email it to Craig
  via his connected Gmail. No new service or API key is involved.
- Verification: see the commit message / task report for the jsdom
  and unit test results (picker render + selection, ranking order +
  vintage flag, fuzzy Errazuriz typo, alias learn/apply, cache hit
  with a mocked store, tombstone merge vs union rescue, old-backup
  import). Not verified on a real phone/iPad.

## Robustness fixes (14 Dec 2026 extensive test)

Craig asked for an extensive test of both apps. Three test streams
(server/API, client jsdom 133 assertions x2, UI/layout) found and
this change fixes, in both apps unless stated: failed server load no
longer overwrites the cellar with a device copy/seed (sync suppressed
until a load succeeds, retry on reconnect); sync PUTs serialised with
retry/backoff and 409 reload-merge; server rejects stale snapshots
(409), validates wine objects, keeps last-10 snapshot history in
Postgres; price-watch cron (phone) re-reads and merges only price
fields so edits during the run survive; auth rate-limiting (8 fails /
10 min per IP) + timing-safe compares + Origin check on mutations;
fetch-blob SSRF guard (private hosts, manual https redirects,
streaming cap, magic-byte sniff); /api/fetch inner-URL validation and
port restriction; streaming size caps in fetchText; middleware body
size raised to 50 MB; all-null scores no longer cached 7 days;
drinkers cached 1 day; barcode miss not cached on upstream failure,
not-wine cached; cache keys hashed (no collisions), currency price
detection fixed; null JSON bodies no longer 500; malformed cookie no
longer 500; generic upstream error messages; security headers;
login open-redirect fixed, network-failure wedge fixed, Suspense
fallback + title; real manifest.webmanifest (cream theme) and iPad
icon files added (were 404 live); data-URL icons dropped (~40-90 KB
smaller HTML); OCR parser junk checks run on raw lines ("Product of
Italy" no longer becomes the wine name) and browser-chrome vocabulary
rejected; import/load core sanitisation (ids, qty, list); match
picker requires a name match; tombstone/alias caps keep newest;
per-wine updatedAt so unrelated saves don't resurrect deletions;
edit-save rollback; cellar search accent/token aware; ascending
sorts put missing last; drink button hidden at qty 0; search
debounced and feature sections only re-render when wines change;
enrichment burst deferred to idle; dialog focus trap/restore; card
title wrap, sort-select CSS, 44px tap targets, lazy thumbnails;
fmtDate validation, Damerau transpositions, strict barcode digits,
vintage validation.

## Scan & search speed/errors (14 Dec 2026)

Craig reported bottle scanning/searching slow with errors. Measured
locally before: healthy search 1.7-3.8s but a 429 cost fixed 3s
sleeps + retries on both engines (worst case 106s, past the 60s
function limit); scores 17-22s all-null; drinkers 10-16s re-run
every refresh; Auto-fill 4-5 sequential searches before scores;
label OCR created/destroyed a Tesseract worker per pass on up to
4.6MP interpolated PNGs.

Server: 9s search attempts, no blind retry on 429/4xx (other engine
instead), max 3 concurrent upstream searches per instance (the app
was rate-limiting itself), typed upstream errors + honest "search is
busy" message, browser-like headers + optional JINA_API_KEY env,
results capped/trimmed; scores stagger 300ms + 22s per-source
deadline (partial return), all-null cached 12h not 7 days (found =
actual score, not sourceUrl — a rate-limited lookup had locked in
"No score published" for a week); drinkers 3 queries not 4, parallel
page fetches, empty cached 12h; empty search cached 1h; cache L1
memory + 1.5s DB-read timeout + non-blocking writes; barcode OFF
fields= + 404=missing, web hit must mention the barcode digits and
not be a homepage (invented code previously resolved to a retailer
homepage, cached 30 days), web hits cached 7 days.

Client: one warm Tesseract worker reused across passes, preloaded
when the photo chooser opens, 35s pass timeout, CDN load timeout +
fail-fast (no 3x retry then blaming the label), OCR prep capped at
2.2MP, parse-based early stop after a plausible read with
vintage/grape/region, TextDetector-empty falls through to Tesseract;
lookup queries parallel (800ms delay dropped), scores/drinkers start
at lookup start not after image mining, picker candidate queries
parallel, Auto-fill seq guard; searchWeb 22s server timeout and an
OK-but-empty result no longer triggers the slow direct chain;
direct fallback 10s/no 429 retry; timed fetches for
scores/drinkers/barcode; barcode native detection reschedules after
a bad checksum, ZXing hints (EAN/UPC + TRY_HARDER) + camera-denial
message, double-tap guard.

Measured after (local): search exact 1.9s, typo 3.7s, cache ~10ms;
scores Errazuriz 4.6s then 10ms; drinkers 1.5s then 6ms; invented
barcode correctly not-found; Jam Shed barcode 0.5s. Remaining limit:
anonymous Jina/Brave per-IP rate limits (429s observed under load);
a free JINA_API_KEY set in both Vercel projects would raise them.

## Label OCR accuracy (14 Dec 2026, Estevez misread)

Craig scanned Estevez Pinot Noir Reserva, Valle de Casablanca 2025
and got producer "Frees", name "Pinot Nor Reserva Valle de Cas".
Root causes: the 2.2MP prep cap downscaled a 12MP phone photo 2.4x,
shrinking small label print below OCR legibility; and the speed
round's parse-based early stop accepted the garbled-but-plausible
first pass (a vintage was found), so the band-crop pass — which
reads small-in-frame bottles far better — never ran. Also
relevance() rejected every search result when the garbled producer
was absent, poisoning the lookup.

Fixes (`scripts/patch-ocr-accuracy.py`, both apps): prep cap raised
to 4.6MP + high-quality smoothing; pass order whole -> band ->
whole-Otsu -> band-Otsu; early stop only on a clean parse (plausible
+ vintage/grape/region + no corrections/suspicious tokens, thin
grape-only parses never stop); OCR token post-correction against
grape/region/label vocabulary (NOR->NOIR, CAS->CASABLANCA in valley
context; producer names like Baron/Prima/Catena untouched);
merged-lines parse candidate across passes; region alias phrases
stripped from the name (bare Frascati/Chianti/Rioja kept); producer
miss is a relevance penalty, not a rejection, when the name matches;
producer-free candidate queries (name+vintage, grape+region+vintage)
and lookup second query drops the producer.

Verified: parser harness reproduces Craig's exact garbled parse
before (plausible, would early-stop) and after (Pinot Noir Reserva,
Casablanca Valley, Pinot Noir, corrections=2, suspicious=true so
extra passes run); 12 parser cases pass incl. Prima Luna, Errazuriz,
Baron de Ley, San Marzano, gibberish rejected. Real tesseract.js
A/B on synthetic small-in-frame labels: whole-photo passes garble/
drop text, band pass reads Estevez/Errazuriz/Prima Luna cleanly.
Relevance: Estevez result vs garbled producer now scores 9 (was -1).
Remaining limits: a producer garbled beyond vocabulary recognition
("Frees") can only be fixed by a better OCR pass or Craig editing
it — search now succeeds despite it; curved-label truncation of
non-vocabulary words remains possible.

## Label OCR fragments (14 Dec 2026, Estevez re-scan)

Craig re-scanned the Estevez after the accuracy fix and got a hard
failure: "I could make out: ail RESER · VALLE DE CASABLANCA" and the
app gave up. Causes: the photo was shrunk to the stored 900px before
OCR, starving a small-in-frame dark label; the whole-photo PSM6 pass
floods the parse with background junk; passes were chosen by raw
word score and the merged-lines candidate let junk poison the parse;
an implausible parse discarded usable fragments instead of searching.

Fixes (`scripts/patch-ocr-fragments.py`, both apps): OCR reads a
separate 1800px copy (stored photo stays 900px, never saved/synced);
pass order band -> band inverted+sharpened (light-on-dark) -> whole
-> band-Otsu; passes chosen by parse quality; merged candidate only
from strong lines and only when measurably better; RESER -> RESERVA
prefix correction (reserva/reserve tie resolved to Reserva) and lone
3-letter fragment lines ("ail") dropped; candidateFromResult region
fields fixed (hit is an object, was hit[0]). Fragment fallback: an
implausible parse with grape/region/reserva/vintage signals pre-fills
vintage/region/country/grapes/style and runs the match picker with
fragment queries ("Reserva Valle de Casablanca wine") instead of
giving up — in the add form, main Scan and shop scan. Only no usable
fragments, or search finding nothing, shows "didn't read clearly".
Shop re-read button bug fixed (passed the result object as text).

Verified: jsdom 34/34 across both apps (Craig's exact fragments parse
to RESERVA + Casablanca Valley, fragment identity + queries built,
Estevez candidate ranks 50 for fragments, wrong wine rejected, clean
Estevez/Prima Luna/Errazuriz plausible, gibberish no fragment).
Tesseract.js harness on synthetic small-in-frame tilted/blurred
labels: at 900px whole-photo PSM6 floods junk and band reads are
partial; at 1800px band + inverted/sharpened reads Estevez,
Errazuriz and Prima Luna cleanly incl. vintage. Confirming test is
Craig re-scanning the Estevez bottle.

## Label OCR grape context (14 Dec 2026, Estevez re-scan 3)

Craig re-scanned the Estevez after the fragment fix: no longer a
hard failure, but producer "Ping", name "Noir Reserva", searching
"Ping Noir Reserva 2025". PINOT had been OCR'd as "Ping" — edit
distance 2 from Pinot, beyond the vocabulary corrector's distance-1
limit for short words — the grape split across lines, ESTEVEZ was
not in the winning pass, and the parser took the first line as the
producer.

Fixes (`scripts/patch-ocr-grape.py`, both apps): grape-context
correction over the whole text including line breaks — a token
beside Noir/Blanc/Grigio/Sauvignon/Franc/etc. within edit distance
2 of the grape's first word with a shared 3-letter prefix is
corrected (Ping/Pino/Pinof Noir -> Pinot Noir, Sauvignom Blanc,
Cabernrt Sauvignon/Franc, Chenim Blanc); single-word grapes
corrected on one edit with Reserva/Crianza/Estate context beside
them (Malbce, Chardonnau, Tempranilo, Shirax). Producer names are
protected outright, Pingus above all (a real producer, never
Pinot), plus Baron/Prima/Catena/Marzano/Estevez/Errazuriz. Parser:
a grape split across candidate lines is merged into one name line;
a grape-led first line is the name, never the producer (also fixes
"Chardonnay / Reserva" -> producer Chardonnay); a later
single-token line is promoted to producer (merged candidate appends
in pass order, so ESTEVEZ can land after the grape lines); a short
all-caps line is kept despite low word confidence (small producer
print). Merged-pass parse quality values a producer at 12 (was 5)
and the merged read needs only a +2 margin, so a producer only one
pass read is not discarded. candidateQueries runs a
corrected-grape phrasing early ("Pinot Noir Reserva 2025 wine",
with region when read) within the picker's first three queries.
Also fixed: editDistance transposition used the wrong row, so
"malbce"->"malbec" cost 2; fragment region phrase no longer builds
"Valle de Ribera del Duero"; no "Rioja Reserva Rioja" query.

Verified (parser harness, both apps identical): Craig's three
failures — (a) Frees/Pinot Nor Reserva Valle de Cas -> Pinot Noir
Reserva, Casablanca Valley, grape queries in first three;
(b) ail/RESER/VALLE DE CASABLANCA -> fragment identity, Reserva
Valle de Casablanca queries; (c) Ping/Noir Reserva/2025 -> producer
blank, name Pinot Noir Reserva, grapes Pinot Noir, first query
"Pinot Noir Reserva 2025 wine", Estevez candidate ranks first
(65 vs 52 for a literal Ping candidate). Clean Estevez/Errazuriz/
Prima Luna unchanged; Pingus/Baron de Ley/San Marzano/Catena
protected; gibberish and "Product of Italy" still implausible;
low-confidence ESTEVEZ line kept as producer; full-page JS syntax
checked. No live cellar writes. Confirming test is Craig
re-scanning the Estevez bottle.

## UI-chrome OCR rejection + image relevance (14 Dec 2026, Estevez re-scan 4)

Craig re-scanned the Estevez and got producer "Take photo", name
"Remove photo label photo Lakes the bottle easy la...", vintage
2025, and an "official image" from takeoffwipe.com. The OCR input
contained a screenshot of the add form (its buttons/help text,
"makes" misread as "Lakes"); real-word UI lines passed the
plausibility gate, auto-fill searched the nonsense, and the image
scorer counted generic words (photo/label/bottle/easy) as identity
evidence, so a label-removing wipe passed as the bottle shot.

Fixes (`scripts/patch-ocr-ui-chrome.py`, both apps): UI/browser
chrome lines dropped before vocabulary correction (correction had
turned the field label "Vintage" into the grape "Pinotage") and
from the merged-lines candidate; sentence-like names and UI
verb-phrase producers implausible; mostly-UI reads flagged
screenshotLike — real fragments still go to the match picker,
otherwise Craig is told it looks like a screenshot. Auto-fill,
lookupWine and image search refuse implausible identities; a fresh
photo clears UI nonsense (and any image pulled for it) and
re-reads. Official image needs distinctive evidence: producer or
distinctive name words in title/URL/host, and with a known
producer an unrelated host must name the producer (trusted
producer/retailer og/JSON-LD images with opaque filenames kept);
wide shots penalised harder. Web-title candidates and shop OCR
line buttons reject UI/sentence text.

Verified (jsdom harness, both apps, 31/31): Craig's four failures
— (a) Frees/Pinot Nor, (b) fragments, (c) Ping/Noir, (d) UI
chrome + takeoffwipe image rejected, lookup/image search refuse
the nonsense identity; screenshot+bottle text now parses cleanly
as Estevez Pinot Noir Reserva; clean Estevez/Errazuriz/Prima Luna
unchanged, Pingus protected, Aldi/Vivino/small-retailer bottle
images still accepted. No live cellar writes.
