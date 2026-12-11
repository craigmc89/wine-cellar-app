import { NextResponse } from "next/server";
import { getState, putState, type StateEnvelope } from "../../../../lib/db";
import { checkWinePrice, delay, todayISO } from "../../../../lib/search-server";

export const runtime = "nodejs";
export const dynamic = "force-dynamic";
export const maxDuration = 60;

/**
 * Daily wishlist price check — GET /api/cron/price-watch
 *
 * This is the main reason the app moved to a server: the static page
 * could only check prices while it was open. This runs once a day on
 * Vercel Cron (vercel.json, 07:00 UTC) and updates the wishlist wines'
 * market prices, price history and below-target flags in the database,
 * so the results are waiting in the app next time it opens.
 *
 * Auth: Vercel sends `Authorization: Bearer <CRON_SECRET>` with every
 * cron invocation, and CRON_SECRET is generated automatically when the
 * cron deploys. Anything without it gets a 401.
 *
 * Limits: at most 6 wines per run, oldest-checked first, so a big
 * wishlist is covered across days and the run stays inside the Hobby
 * function time limit. No notifications are sent — there is no push
 * channel on the free tier; the app shows the new prices and badges.
 */
const MAX_PER_RUN = 6;

export async function GET(req: Request) {
  const secret = process.env.CRON_SECRET;
  const auth = req.headers.get("authorization") || "";
  if (!secret || auth !== `Bearer ${secret}`) {
    return NextResponse.json({ error: "Unauthorized" }, { status: 401 });
  }

  let state: StateEnvelope | null;
  try {
    state = await getState();
  } catch (e) {
    if ((e as Error).message === "DATABASE_NOT_CONFIGURED") {
      return NextResponse.json({ error: "Database not configured" }, { status: 503 });
    }
    console.error("[wine-cellar] cron state load failed:", e);
    return NextResponse.json({ error: "Could not load the cellar" }, { status: 500 });
  }
  if (!state || !Array.isArray(state.wines) || !state.wines.length) {
    return NextResponse.json({ ok: true, checked: 0, note: "Cellar is empty" });
  }

  const wishlist = (state.wines as Record<string, unknown>[])
    .filter((w) => w.list === "wishlist")
    .sort((a, b) =>
      String(a.priceCheckedAt || "").localeCompare(String(b.priceCheckedAt || ""))
    )
    .slice(0, MAX_PER_RUN);

  const results: { name: string; ok: boolean; price?: number; belowTarget?: boolean; dropped?: number }[] = [];
  for (const w of wishlist) {
    try {
      const res = await checkWinePrice(w as never);
      results.push({
        name: [w.producer, w.name, w.vintage].filter(Boolean).join(" "),
        ok: res.ok,
        price: res.price,
        belowTarget: Boolean(res.belowTarget),
        dropped: res.dropped,
      });
    } catch (e) {
      console.error("[wine-cellar] cron price check failed for", w.name, e);
      results.push({ name: String(w.name || "unknown"), ok: false });
    }
    await delay(700);
  }

  const priced = results.filter((r) => r.ok).length;
  const deals = results.filter((r) => r.belowTarget).map((r) => r.name);
  const summary = {
    ok: true,
    ranAt: todayISO(),
    checked: results.length,
    priced,
    belowTarget: deals,
    results,
  };

  try {
    await putState({
      ...state,
      savedAt: Date.now(),
      priceWatchRun: summary,
    } as StateEnvelope & { priceWatchRun: unknown });
  } catch (e) {
    console.error("[wine-cellar] cron state save failed:", e);
    return NextResponse.json({ error: "Checked prices but could not save them" }, { status: 500 });
  }
  return NextResponse.json(summary);
}
