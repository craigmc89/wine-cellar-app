# Wine Cellar — server version

Craig McCallum's wine dashboard, rebuilt as a server app for Vercel
(free Hobby tier). It is the same dashboard that ran as a static page on
GitHub Pages, with the same look and every feature — but now the cellar
lives in a database instead of one phone's browser, lookups run on the
server, and the wishlist price watch checks prices every morning while
the app is closed.

## What it is

- **Frontend:** the existing single-file dashboard (`public/index.html`,
  dark cellar-journal design, gold serif stats), served as-is. It was
  patched minimally — see `PATCHES.md` — so it reads/writes the server
  instead of browser storage, and calls server proxies for its lookups.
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
ratings, tasting history timeline, search & filters, export / import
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

## Price watch (cron)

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
| `GET /api/fetch?url=…` | Server text proxy for lookup pages (allowlisted hosts, 5 MB cap). |
| `GET /api/fetch-blob?url=…` | Server image proxy, returns a base64 data URL (image only, 2.5 KB–12 MB). |
| `GET /api/cron/price-watch` | Daily wishlist price check (CRON_SECRET Bearer token). |

All routes except `/login`, `/api/auth` and `/api/cron/*` require the
auth cookie; the middleware redirects to `/login` without one.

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
price history. Not verified in a real browser: the in-app photo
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
