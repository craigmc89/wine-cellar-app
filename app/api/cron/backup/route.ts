import { NextResponse } from "next/server";
import { getState } from "../../../../lib/db";
import { requestIsAuthed, safeEqual } from "../../../../lib/auth";

export const runtime = "nodejs";
export const dynamic = "force-dynamic";
export const maxDuration = 60;

/**
 * Complete cellar backup export — GET /api/cron/backup
 * (Craig's pick 8, 14 Dec 2026; phone app only, like the price-watch
 * cron, so the two apps never double-send.)
 *
 * Returns exactly what the in-app "Export backup" button downloads —
 * { app, version: 2, exportedAt, wines, tombstones, aliases, extras }
 * — as a JSON file download, so a weekly Muse scheduled job can fetch
 * it and email it to Craig through his connected Gmail. Restoring is
 * the existing Import backup button; old version-1 exports still
 * import too.
 *
 * Auth (either one):
 *   - Authorization: Bearer <CRON_SECRET> (same secret Vercel Cron
 *     sends the price-watch route), or
 *   - the cellar auth cookie (a signed-in browser fetch).
 * The middleware exempts /api/cron/* from the cookie gate, so this
 * route enforces both checks itself. Nothing is written.
 */
export async function GET(req: Request) {
  const secret = process.env.CRON_SECRET;
  const auth = req.headers.get("authorization") || "";
  const bearerOk = Boolean(secret) && safeEqual(auth, `Bearer ${secret}`);
  const cookieOk = requestIsAuthed(req.headers.get("cookie"));
  if (!bearerOk && !cookieOk) {
    return NextResponse.json({ error: "Unauthorized" }, { status: 401 });
  }

  let state: Record<string, unknown> | null;
  try {
    state = (await getState()) as Record<string, unknown> | null;
  } catch (e) {
    if ((e as Error).message === "DATABASE_NOT_CONFIGURED") {
      return NextResponse.json(
        { error: "Database not configured" },
        { status: 503 }
      );
    }
    console.error("[wine-cellar] backup state load failed:", e);
    return NextResponse.json(
      { error: "Could not load the cellar" },
      { status: 500 }
    );
  }
  if (!state || !Array.isArray(state.wines)) {
    return NextResponse.json(
      { error: "Cellar is empty — nothing to back up yet" },
      { status: 404 }
    );
  }

  const extras: Record<string, unknown> = {};
  for (const k of Object.keys(state)) {
    if (
      ["savedAt", "wines", "tombstones", "aliases"].indexOf(k) === -1
    ) {
      extras[k] = state[k];
    }
  }
  const exportedAt = new Date().toISOString();
  const payload = {
    app: "wine-cellar",
    version: 2,
    exportedAt,
    wines: state.wines,
    tombstones: Array.isArray(state.tombstones) ? state.tombstones : [],
    aliases: Array.isArray(state.aliases) ? state.aliases : [],
    extras,
  };
  const filename =
    "wine-cellar-backup-" + exportedAt.slice(0, 10) + ".json";
  return new NextResponse(JSON.stringify(payload, null, 2), {
    headers: {
      "Content-Type": "application/json",
      "Content-Disposition": `attachment; filename="${filename}"`,
      "Cache-Control": "no-store",
    },
  });
}
