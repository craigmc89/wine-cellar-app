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

## Verification of the patched page

- Inline JS parses (`new Function` check) and every adapter function
  is present.
- Errazuriz seed bottle present; feature markers present: stats,
  scan / shop / wine-list buttons, wine grid, "What should I open
  tonight?", recommendations, timeline, cellar value, price watch,
  backup, Tesseract OCR, grape list, bottle-image hosts.
- Served page is 415,288 bytes (original 410,299 + adapter).
