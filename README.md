# Wine Cellar — server version

Craig McCallum's wine dashboard, rebuilt as a server app for Vercel
(free Hobby tier). It is the same dashboard that ran as a static page on
GitHub Pages, with the same look and every feature — but now the cellar
lives in a database instead of one phone's browser, lookups run on the
server, and the wishlist price watch checks prices every morning while
the app is closed.

## What it is

- **Frontend:** the existing single-file dashboard (`public/index.html`,
  warm tasting-notebook design — linen background, burgundy accents,
  serif bottle names), served as-is. It was patched minimally — see
  `PATCHES.md` — so it reads/writes the server instead of browser
  storage, and calls server proxies for its lookups.
- **Backend:** Next.js 15 App Router (thin shell around that page).
- **Database:** Vercel Postgres (Neon-backed), one row holding the whole
  cellar snapshot as JSONB — wines, drink log, wishlist, prices,
  recommendation cache and tasting timeline together, so a backup import
  is a single write.
- **Privacy:** a single-password gate. No accounts, no public browsing.
  The password comes from the `WINE_APP_PASSWORD` env var and is never
  in the code.

## Features (all carried over from the GitHub Pages version)

Scan a bottle by photo or camera roll (label reading, HEIC → JPEG),
add by hand with search-as-you-type suggestions, auto-pull of name /
producer / vintage / region / country / grapes / style plus blend
percentages, alcohol, ageing, food pairing, critic & community scores
and tasting notes with source links, official bottle image pull, drink
log with ratings out of 10, cellar / wishlist / finished lists,
where-bought field, Scan in the shop (lookup without adding),
restaurant wine-list scanner with mark-up verdicts, serving notes
(temperature / decanting), "What should I open tonight?" picker,
cellar value with web price updates, wishlist price watch, "Bottles
you may like" recommendations from a taste profile built on Craig's
ratings (each pick's best UK price is fetched with a hard 15s deadline
per pick, so a slow search falls back honestly instead of spinning),
tasting history timeline, search & filters, export / import
backup. Page order: stats, scan/add, search & filters, bottles, then
the feature sections, Backup at the bottom. The seed bottle is the
Errazuriz Reserva Estate Malbec 2024.

## Deploy on Vercel (dashboard import — no CLI needed)

1. In Vercel, **Add New → Project → Import** this repo
   (`craigmc89/wine-cellar-app`). Framework preset: Next.js. Leave the
   build settings as detected (`npm run build`, output handled by Next).
2. **Environment variables** (Settings → Environment Variables,
   all environments):
   - `WINE_APP_PASSWORD` — the password that opens the cellar. Pick
     something only Craig knows. **Required.** If it is not set, the
     app shows a setup message instead of the login form.
   - `POSTGRES_URL` — set automatically when you create the database
     (step 3). Do not type it by hand.
   - `CRON_SECRET` — Vercel generates this automatically when the
     project is deployed with a cron in `vercel.json`. Do not type it
     by hand.
3. **Database:** in the Vercel dashboard, **Storage → Create Database
   → Postgres**. Pick the free Hobby plan (256 MB storage, ~60 compute
   hours/month — far more than this app uses). Connect it to this
   project; Vercel injects `POSTGRES_URL` and friends itself. No
   tables to create by hand: the app creates `cellar_state` on first
   use, and every write replaces the single `main` row.
4. **Deploy.** The first deploy builds in a couple of minutes.
5. Open the Vercel URL, enter the password, and the cellar opens.

No credit card is needed at any point: Vercel Hobby and Vercel
Postgres Hobby are both free tiers, and the app uses no paid service.

## Import the existing cellar (from the GitHub Pages version)

1. Open the old site (https://craigmc89.github.io/Wine-cellar/) and
   use its **Backup → Export backup** button to download the backup
   JSON. That file holds every wine, photo, drink log entry and rating.
2. Open the new app, scroll to **Backup** at the bottom and use
   **Import backup** with that file. The whole cellar — including the
   Errazuriz bottle and any photos/ratings — is written to the
   database in one go. (If the new app already has wines, the import
   replaces them; import first, before adding anything new.)

## Scores from trusted sources

Each wine's page has a "Scores from trusted sources" section, filled by
`POST /api/scores` (`lib/search-server.js` → `lookupWineScores`).
For every wine it checks six sources — CellarTracker (community
average), Decanter, Wine Spectator, Wine Enthusiast, James Suckling
and Wine-Searcher (aggregated critic score) — each on its own /100
scale, with a link to the source page. A source with no published score
for that wine shows "No score published" rather than a guess. A score
is only accepted when the result or page names the exact wine
(producer + wine name, vintage matched when given) and the number sits
next to "points" or the source's own score wording, so a price or a
neighbouring wine's score is never taken. Vivino and other
login-walled sources are deliberately not queried.

Scores are picked up by the normal auto-pull (scan / add by hand /
Scan in the shop / Refresh) and saved on the wine (`w.scores`, with
`w.scoresAt`), so they persist in the database. Each wine's page also
has a **Refresh scores** button that re-runs just the score lookup.
The existing findings (ratings + tasting notes with source links)
still work alongside them.

## What drinkers say

When every trusted critic score for a wine comes back "No score
published", the wine's page shows a "What drinkers say" section
instead of leaving the scores area blank. It pulls community &
customer reviews from `POST /api/drinkers`: retailer customer
reviews (Majestic, Waitrose Cellar, The Wine Society, Laithwaites
and similar UK shops), CellarTracker community tasting notes, and —
best-effort only, from search snippets — Vivino ratings. Each entry
shows the source, a star rating where one exists, a short review
quote and a link to the source, clearly labelled as drinker reviews
so they are never confused with critic scores. A review is only
shown when its page names the exact wine, and a rating must sit next
to "out of 5" / "/5" / "stars" wording; if nothing is found the
section says so honestly. **Refresh scores** refreshes both the
critic scores and the drinker reviews in one tap, and the auto-pull
picks them up too. Results save on the wine (`w.drinkerReviews`,
`w.drinkerReviewsAt`).

`vercel.json` registers one cron job: `0 7 * * *` → 
`/api/cron/price-watch`, every day at 07:00 UTC. It checks up to 6
wishlist bottles per run (oldest-checked first), updates each bottle's
current UK price and price history, and flags bottles below their
target price. The run summary is saved with the cellar and shown in
the app.

Vercel Hobby allows up to 100 cron jobs, each at most once a day, so
this daily schedule is within the free tier. The cron route only
accepts requests carrying `Authorization: Bearer <CRON_SECRET>` and
is exempt from the password gate for that reason.

## Environment variables (summary)

| Variable | Where it comes from | Required |
| --- | --- | --- |
| `WINE_APP_PASSWORD` | Set by hand in Vercel | Yes |
| `POSTGRES_URL` | Auto-injected by Vercel Postgres | Yes (set up in step 3) |
| `CRON_SECRET` | Auto-generated by Vercel | No (set by hand only for local cron testing) |

## API routes

| Route | What it does |
| --- | --- |
| `GET/PUT /api/state` | Read / replace the whole cellar envelope (auth cookie required). |
| `POST /api/auth` | Check the password, set the `wc_auth` cookie (30 days). `DELETE` signs out. |
| `POST /api/search` | Server-side web search (DuckDuckGo via Jina Reader, Brave fallback) — the same search the phone used to run, now from the server so it is not rate-limited per phone. |
| `POST /api/scores` | Score lookup across trusted sources only — CellarTracker (community), Decanter, Wine Spectator, Wine Enthusiast, James Suckling, Wine-Searcher. One entry per source, `score: null` when nothing is published. Vivino and other login-walled sources are deliberately not queried. |
| `POST /api/drinkers` | "What drinkers say": community & customer reviews for a wine — retailer customer reviews, CellarTracker community tasting notes, and best-effort Vivino ratings from search snippets. Shown on the wine's page only when every trusted critic score is empty. Empty array when nothing is found — never a guess. |
| `GET /api/fetch?url=…` | Server text proxy for lookup pages (allowlisted hosts, 5 MB cap). |
| `GET /api/fetch-blob?url=…` | Server image proxy, returns a base64 data URL (image only, 2.5 KB–12 MB). |
| `GET /api/cron/price-watch` | Daily wishlist price check (CRON_SECRET Bearer token). |
| `POST /api/barcode` | Resolve a bottle barcode (EAN-8 / UPC-A / EAN-13) to a wine identity via Open Food Facts, with a web-search fallback. Returns the wine or an honest miss (`not-wine` / `not-found` / `invalid`) — never a guess. |

All routes except `/login`, `/api/auth` and `/api/cron/*` require the
auth cookie; the middleware redirects to `/login` without one.

## Barcode scanner, price chart, premium polish

- **Scan barcode** (button next to Scan in the shop): reads the
  barcode on the back of the bottle with the phone camera — the
  browser's own BarcodeDetector where it exists, otherwise ZXing
  (loaded lazily from the same CDN as the label reader). A photo of
  the barcode or typing the digits works instead, and camera denial
  is handled gracefully. The barcode is resolved by `/api/barcode`
  and the add form opens prefilled; the usual auto-fill then pulls
  details, scores, the official image and price. Nothing is saved
  until Craig taps Save wine.
- **Price history chart:** each wine's page now shows a line chart of
  its real recorded prices (from price checks and the daily cron),
  with the price paid and, for wishlist wines, the target price as
  dashed lines. With fewer than two recorded prices there is no
  chart — just an honest note. No points are ever invented.
- **Premium polish:** the same dark cellar-journal design, refined —
  consistent spacing, clearer hierarchy (gold rules under section
  headings, small-caps fact labels), readable type on a phone,
  subtle depth on cards and sheets, and polished button states.
  Layout order and every feature are unchanged.
- **Label scanner (fixed 11 Dec 2026):** the photo scan now reads
  the label in up to three OCR passes (whole photo, Otsu-binarised,
  bottle-band crop at PSM 11) and keeps the best-scoring read, then
  parses defensively (junk tokens and fragments dropped,
  low-confidence hallucinations removed, descriptor lines kept out
  of the name). The web lookup only fires when the read is
  plausible; otherwise the form stays blank and Craig is shown what
  was made out and asked to type the name. Applied by
  `scripts/patch-labelscan.py`; see `PATCHES.md`.
- **Warm tasting-notebook restyle:** replaces the dark cellar-journal
  look throughout (including the login page) with a linen notebook:
  #F7F4EE background, #FFFDF9 cards, deep burgundy #6E2133 primary,
  Fraunces serif bottle names, Inter UI, flat 12px cards, pill filter
  chips, 3:4 thumbnails. Wine rows show only photo (or monogram),
  vintage + name, producer · region, and a right-aligned rating with
  a tiny style dot. The quick-log form puts photo, name, vintage,
  rating, flavours and a short note up front, with grape / region /
  price / venue / count behind a "More details" disclosure. Optional
  flavour chips and 1–5 steppers (acidity, tannin, body) on the
  add/edit form and the log-a-drink form, saved with the entry. Empty
  state: "Log the bottle on your table" with one button. No feature
  was removed — everything that used to show on a card is still on
  the wine's own page. Applied by `scripts/patch-notebook.py`
  (snippets in `scripts/snippets/`); see `PATCHES.md`.
- **Professional redesign (tabs + floating scan):** the same notebook
  look, now with a bottom tab bar — Cellar, Scan, Tonight, Wishlist,
  More — instead of one long scrolling page, a floating burgundy scan
  button, consistent bottle cards with the rating as a pill badge,
  one type/spacing scale, loading skeletons while prices and scores
  are checked, a burgundy launch splash, and a proper app icon
  (favicon, apple-touch-icon, 192/512 PNGs) for the home screen.
  Nothing was removed: every section lives under one of the tabs.
  Applied by `scripts/patch-professional.py`; see `PATCHES.md`.
- **Design improvements, round 2:** bottle-page hero (big photo,
  large serif vintage, rating with filled glasses), catalogue photo
  treatment (one cream backdrop + gentle shadow on every bottle
  photo), stats visuals (bottles by style as bars, average rating
  as a gauge), card quick actions (log a drink / wishlist toggle
  without opening the detail page), tasting history as a journal,
  ratings as filled wine glasses with the number alongside, and a
  sort control (rating, vintage, price, date added) next to the
  search. Applied by `scripts/patch-design2.py`; see `PATCHES.md`.
- **Re-add a favourite:** a sixth button in the "Scan & add" grid
  (clean 3×2 grid) opens a sheet of finished bottles, most recently
  finished first; tapping one adds a bottle back into the cellar.
  Applied by `scripts/patch-readd.py`; see `PATCHES.md`.
- **Merge on load:** opening the app union-merges the server cellar
  with the on-device copies by wine id (newest copy of each wine
  wins), then pushes the merged cellar back up — a fuller on-device
  cellar can never be overwritten by a thinner server copy.
  Applied by `scripts/patch-merge.py`; see `PATCHES.md`.




- **Smarter search, tombstones, complete backups:** identifying a
  wine for the add/edit form shows a ranked match picker (top 3–5
  candidates from several search phrasings, vintage mismatches
  flagged) instead of silently auto-picking; fuzzy matching tolerates
  typos and misread labels, and producer/name corrections are
  remembered as synced aliases. Web search goes through the server's
  Postgres-backed cache (price queries 30 minutes, general search
  6 hours, scores 7 days, barcodes 30 days) with the direct route as
  fallback. Deleted wines leave tombstones (90 days) so they cannot
  reappear from another device's older copy. Backup export is now
  complete (wines, tombstones, aliases, extras; old exports still
  import). Applied by `scripts/patch-search2.py`; see `PATCHES.md`.

## Run locally

```bash
npm install
cp .env.example .env.local   # fill in WINE_APP_PASSWORD
npm run dev                  # http://localhost:3000
```

Without `POSTGRES_URL`, local dev keeps the cellar in a file under the
OS temp dir (`wine-cellar-dev-state.json`) — dev only. In production
(`NODE_ENV=production`) a missing database is a loud 503, never a
silent fallback. To test the cron locally, set `CRON_SECRET` in
`.env.local` and call it with
`Authorization: Bearer <CRON_SECRET>`.

## Why Next.js as a thin shell (architecture note)

Rewriting the 6,100-line dashboard as React components risked losing
features and changing the design Craig already uses. The dashboard
stays intact as `public/index.html`; Next.js provides only the shell
(password gate, API routes, cron, Postgres). The patch script that
produced the served page is `scripts/patch-frontend.py` — re-run it
against a newer `index.html` from the GitHub Pages version to
regenerate `public/index.html`.

## Verified

`npm run build` passes (Next.js 15.5.29). Verified against a local
production build and dev server on 2026-12-11: password gate redirects
and rejects wrong passwords; state round-trip (PUT then GET returns the
seed Errazuriz + wishlist wine); server search returns real results
(Errazuriz official page first); image proxy returns base64 images
direct and via weserv; cron rejects unauthenticated calls and, with the
secret, priced a wishlist Catena Malbec 2023 at £17.03 and saved the
price history. Score lookup verified locally 2026-12-11 via
`POST /api/scores`: Château Margaux 2015 returned CellarTracker
97.3/100 (31 community reviews) and Wine-Searcher 98/100 (critic
score); Errazuriz Reserva Estate Malbec 2024 returned no score from
any of the six sources, confirmed honest by a general web search
showing no published critic score for that vintage. Drinker lookup
verified locally 2026-12-11 via `POST /api/drinkers`: Château
Margaux 2015 returned one genuine CellarTracker community note,
Catena Malbec 2023 returned one genuine community note, and
Errazuriz Reserva Estate Malbec 2024 returned no reviews, confirmed
honest by a general web search showing no published drinker reviews
for that wine. Not verified in a real browser: the in-app photo
capture / OCR flow and the backup import click-through — they use the
same code paths as the GitHub Pages version, but nobody has tapped
them in this build yet.

## Limits worth knowing

- The cellar is one JSONB row (50 MB cap). Photos are downscaled on
  capture, so a personal cellar is nowhere near that.
- The cron checks at most 6 wishlist wines a day, so a very long
  wishlist takes several days to cycle through.
- Web lookups depend on public search (DuckDuckGo / Brave) and on
  producer & retailer pages being reachable; a bot-walled page falls
  back to the next source, and if nothing is published the app says so
  rather than guessing.
