/**
 * Server-side port of the dashboard's web-search and price logic.
 *
 * The functions below are the same logic as the GitHub Pages dashboard
 * (public/index.html), moved server-side so lookups run from Vercel
 * instead of from the phone: no CORS proxies, no per-phone rate limits,
 * and the daily cron can check wishlist prices while the app is closed.
 * Only the search + price-extraction subset is ported — details, tasting
 * notes and images are still extracted in the browser from these same
 * search results; the cron only needs prices.
 */
import { parse as parseHtml } from "node-html-parser";

export function fold(s) {
  return String(s || "")
    .normalize("NFD")
    .replace(/[̀-ͯ]/g, "")
    .toLowerCase()
    .replace(/&/g, " and ")
    .replace(/[^a-z0-9]+/g, " ")
    .trim();
}

export function hasPhrase(hayFolded, phrase) {
  const p = fold(phrase);
  if (!p) return false;
  return (" " + hayFolded + " ").indexOf(" " + p + " ") !== -1;
}

export function cleanText(s) {
  return String(s || "")
    .replace(/\*\*/g, " ")
    .replace(/\\([*_`])/g, "$1")
    .replace(/\s+/g, " ")
    .trim();
}

export function safeUrl(v) {
  if (typeof v !== "string") return null;
  try {
    const u = new URL(v.trim());
    if (u.protocol !== "https:" && u.protocol !== "http:") return null;
    return u.href;
  } catch {
    return null;
  }
}

export function hostOf(url) {
  try {
    return new URL(url).hostname.replace(/^www\./, "").toLowerCase();
  } catch {
    return "";
  }
}

export function sourceName(url, fallback) {
  let host = "";
  try {
    host = new URL(url).hostname.replace(/^www\./, "");
  } catch {}
  const known = {
    "cellartracker.com": "CellarTracker",
    "vivino.com": "Vivino",
    "wine-searcher.com": "Wine-Searcher",
    "decanter.com": "Decanter",
    "wine.com": "Wine.com",
    "winespectator.com": "Wine Spectator",
    "wineenthusiast.com": "Wine Enthusiast",
    "jamessuckling.com": "James Suckling",
    "robertparker.com": "Robert Parker Wine Advocate",
    "vinous.com": "Vinous",
    "jancisrobinson.com": "Jancis Robinson",
    "timatkin.com": "Tim Atkin",
    "bbr.com": "Berry Bros. & Rudd",
    "thewinecellarinsider.com": "The Wine Cellar Insider",
    "hatchmansfield.com": "Hatch Mansfield",
    "errazuriz.com": "Errázuriz",
    "tesco.com": "Tesco",
    "majestic.co.uk": "Majestic",
    "sainsburys.co.uk": "Sainsbury's",
    "waitrosecellar.com": "Waitrose Cellar",
    "laithwaites.co.uk": "Laithwaites",
    "virginwines.co.uk": "Virgin Wines",
    "nakedwines.com": "Naked Wines",
    "thewinesociety.com": "The Wine Society",
    "winedirect.co.uk": "Wine Direct",
    "threepillarswine.co.uk": "Three Pillars Wine",
    "vinvm.co.uk": "VINVM",
    "millesima.co.uk": "Millesima",
    "laywheeler.com": "Lay & Wheeler",
  };
  if (known[host]) return known[host];
  if (fallback) return cleanText(fallback);
  return host || "Source";
}

const STOP = {
  wine: 1, wines: 1, the: 1, de: 1, del: 1, di: 1, da: 1, do: 1, la: 1,
  le: 1, les: 1, du: 1, des: 1, y: 1, e: 1, and: 1, of: 1, red: 1,
  white: 1, vina: 1, bodega: 1, bodegas: 1, winery: 1, estate: 0,
};

export function tokens(s) {
  return fold(s)
    .split(" ")
    .filter((t) => t.length > 2 && !STOP[t] && !/^(19|20)\d{2}$/.test(t));
}

export function resultYears(r) {
  return (r.title + " " + r.snippet + " " + r.url).match(/\b(19|20)\d{2}\b/g) || [];
}

export function relevance(r, identity) {
  const hay = fold(r.title + " " + r.snippet + " " + r.url);
  const producerTokens = tokens(identity.producer);
  const nameTokens = tokens(identity.name);
  if (producerTokens.length) {
    const producerHit = producerTokens.some((t) => hasPhrase(hay, t));
    if (!producerHit) return -1;
  }
  if (!nameTokens.length) return -1;
  const hits = nameTokens.filter((t) => hasPhrase(hay, t)).length;
  if (nameTokens.length === 1 && hits < 1) return -1;
  if (nameTokens.length > 1 && hits < Math.ceil(nameTokens.length / 2)) return -1;
  /* A different grape in the title is a different wine (Estate Chardonnay
     is not the Estate Malbec), as is a Gran Reserva when the label isn't. */
  const knownGrapes = grapesInText((identity.grapes || "") + " " + identity.name);
  if (knownGrapes.length) {
    const titleGrapes = grapesInText(r.title);
    const foreign = titleGrapes.filter((g) => knownGrapes.indexOf(g) === -1);
    if (foreign.length && !titleGrapes.some((g) => knownGrapes.indexOf(g) !== -1))
      return -1;
  }
  if (hasPhrase(fold(r.title), "gran reserva") && !hasPhrase(fold(identity.name), "gran"))
    return -1;
  let score = hits * 2 + (producerTokens.length ? 3 : 0);
  if (identity.vintage && resultYears(r).indexOf(String(identity.vintage)) !== -1) score += 3;
  if (/cellartracker|vivino|decanter|wine-searcher|wine\.com/.test(r.url)) score += 1;
  return score;
}

const GRAPES = [
  ["Cabernet Sauvignon", "Red"], ["Cabernet Franc", "Red"], ["Merlot", "Red"], ["Malbec", "Red"],
  ["Pinot Noir", "Red"], ["Syrah", "Red"], ["Shiraz", "Red"], ["Grenache", "Red"], ["Garnacha", "Red"],
  ["Tempranillo", "Red"], ["Sangiovese", "Red"], ["Nebbiolo", "Red"], ["Barbera", "Red"],
  ["Montepulciano", "Red"], ["Primitivo", "Red"], ["Zinfandel", "Red"], ["Petit Verdot", "Red"],
  ["Mourvèdre", "Red"], ["Monastrell", "Red"], ["Carignan", "Red"], ["Cinsault", "Red"],
  ["Pinotage", "Red"], ["Carmenère", "Red"], ["Tannat", "Red"], ["Touriga Nacional", "Red"],
  ["Nero d'Avola", "Red"], ["Aglianico", "Red"], ["Corvina", "Red"], ["Gamay", "Red"],
  ["Chardonnay", "White"], ["Sauvignon Blanc", "White"], ["Riesling", "White"],
  ["Pinot Grigio", "White"], ["Pinot Gris", "White"], ["Chenin Blanc", "White"],
  ["Viognier", "White"], ["Gewürztraminer", "White"], ["Albariño", "White"],
  ["Verdejo", "White"], ["Godello", "White"], ["Grüner Veltliner", "White"],
  ["Sémillon", "White"], ["Muscat", "White"], ["Moscato", "White"], ["Prosecco", "Sparkling"],
  ["Glera", "Sparkling"], ["Vermentino", "White"], ["Fiano", "White"], ["Greco", "White"],
  ["Cortese", "White"], ["Garganega", "White"], ["Trebbiano", "White"], ["Macabeo", "White"],
  ["Xarel·lo", "White"], ["Parellada", "White"], ["Torrontés", "White"], ["Colombard", "White"],
  ["Melon de Bourgogne", "White"], ["Aligoté", "White"], ["Marsanne", "White"], ["Roussanne", "White"],
  ["Touriga Franca", "Red"], ["Tinta Roriz", "Red"], ["Negroamaro", "Red"], ["Petite Sirah", "Red"],
  ["Graciano", "Red"], ["Mazuelo", "Red"], ["Rondinella", "Red"], ["Picpoul", "White"],
  ["Assyrtiko", "White"], ["Palomino", "Fortified"], ["Pedro Ximénez", "Fortified"],
];

export function grapesInText(text) {
  const f = fold(text);
  let found = [];
  GRAPES.forEach((g) => {
    if (hasPhrase(f, g[0])) found.push(g[0]);
  });
  /* Shiraz and Syrah are the same grape; keep the spelling the text used. */
  if (found.indexOf("Syrah") !== -1 && found.indexOf("Shiraz") !== -1)
    found = found.filter((g) => g !== "Syrah");
  return found;
}

export function delay(ms) {
  return new Promise((res) => setTimeout(res, ms));
}

/** Plain fetch with a timeout, returning text. Node 18+ has global fetch. */
export async function fetchText(url, timeoutMs = 20000) {
  const ctl = new AbortController();
  const timer = setTimeout(() => ctl.abort(), timeoutMs);
  try {
    const r = await fetch(url, { signal: ctl.signal, redirect: "follow" });
    if (!r.ok) throw new Error("HTTP " + r.status);
    return await r.text();
  } finally {
    clearTimeout(timer);
  }
}

function decodeDdgUrl(href) {
  try {
    const u = new URL(href, "https://duckduckgo.com");
    const target = u.searchParams.get("uddg");
    if (target) return safeUrl(target);
    return safeUrl(u.href);
  } catch {
    return null;
  }
}

export function parseDdgMarkdown(md) {
  const results = [];
  ("\n" + String(md || ""))
    .split(/\n## \[/)
    .slice(1)
    .forEach((section) => {
      const head = section.match(/^([^\]]+)\]\(([^)]+)\)/);
      if (!head) return;
      const url = decodeDdgUrl(head[2]);
      if (!url || /duckduckgo\.com/.test(url)) return;
      const links = section.match(/\[([^\]]{20,})\]\(([^)]+)\)/g) || [];
      let snippet = "";
      links.forEach((link) => {
        const m = link.match(/^\[([^\]]+)\]\(([^)]+)\)$/);
        if (!m || m[1].indexOf("![") === 0) return;
        if (decodeDdgUrl(m[2]) === url && m[1].length > snippet.length) snippet = m[1];
      });
      results.push({ title: cleanText(head[1]), url, snippet: cleanText(snippet) });
    });
  return results;
}

export function parseBraveHtml(htmlText) {
  const results = [];
  try {
    const doc = parseHtml(htmlText);
    doc.querySelectorAll(".snippet[data-pos]").forEach((el) => {
      const titleEl = el.querySelector(".search-snippet-title");
      const citeEl = el.querySelector(".snippet-url");
      const snipEl = el.querySelector(".generic-snippet .content, .product-review, .snippet-description");
      if (!titleEl || !citeEl) return;
      const cite = cleanText(citeEl.text || "")
        .replace(/^https?:\/\/\s*/, "")
        .split("›")
        .map((p) => p.trim())
        .filter(Boolean)
        .join("/");
      const url = safeUrl("https://" + encodeURI(cite));
      if (!url) return;
      results.push({
        title: cleanText(titleEl.getAttribute("title") || titleEl.text || ""),
        url,
        snippet: snipEl ? cleanText(snipEl.text || "") : "",
      });
    });
  } catch {}
  return results;
}

/** Web search: DuckDuckGo via Jina Reader first, Brave via a CORS proxy
 *  as fallback. Both return plain text/HTML that is parsed, never executed. */
export async function searchWeb(query) {
  const ddg =
    "https://r.jina.ai/https://html.duckduckgo.com/html/?q=" + encodeURIComponent(query);
  const brave =
    "https://proxy.cors.dev/https://search.brave.com/search?q=" +
    encodeURIComponent(query) +
    "&source=web&country=gb&search_lang=en";

  async function viaDdg(retried) {
    try {
      return parseDdgMarkdown(await fetchText(ddg, 25000));
    } catch (e) {
      if (!retried) {
        await delay(3000);
        return viaDdg(true);
      }
      throw e;
    }
  }
  async function viaBrave(retried) {
    try {
      return parseBraveHtml(await fetchText(brave, 25000));
    } catch (e) {
      if (!retried) {
        await delay(3000);
        return viaBrave(true);
      }
      throw e;
    }
  }
  try {
    const results = await viaDdg(false);
    if (results.length >= 3) return results;
    try {
      const b = await viaBrave(false);
      return b.length ? b : results;
    } catch {
      return results;
    }
  } catch {
    return viaBrave(false);
  }
}

export function num(v) {
  const n = parseFloat(v);
  return isFinite(n) && n > 0 ? n : 0;
}

export function todayISO() {
  const d = new Date();
  return (
    d.getFullYear() +
    "-" +
    String(d.getMonth() + 1).padStart(2, "0") +
    "-" +
    String(d.getDate()).padStart(2, "0")
  );
}

/* Every credible £ price for this exact wine in the results, cheapest
   first, with wild outliers trimmed against the median. */
export function extractPriceOffers(results, identity) {
  const found = [];
  (results || []).forEach((r) => {
    if (relevance(r, identity) < 0) return;
    if (identity.vintage) {
      const years = resultYears(r);
      if (years.length && years.indexOf(String(identity.vintage)) === -1) return;
    }
    const text = r.title + ". " + r.snippet;
    const re = /£\s?(\d{1,4}(?:\.\d{2})?)/g;
    let m;
    while ((m = re.exec(text)) !== null) {
      const price = parseFloat(m[1]);
      if (!(price >= 4 && price <= 1500)) continue;
      const around = text.slice(Math.max(0, m.index - 60), m.index + 70).toLowerCase();
      if (/case of|per case|\/case|for (a )?case|delivery|postage|was\s*£|rrp|save\s*£|37\.5\s?cl|half bottle|magnum|150\s?cl|1\.5\s?l/.test(around)) continue;
      if (/mix (six|6)|buy (6|six|12)/.test(around)) continue;
      if (/clubcard|nectar price|member price|loyalty|when you buy|buy \d+ get|multibuy|multi-buy/.test(around)) continue;
      found.push({ price, source: sourceName(r.url), sourceUrl: r.url });
    }
  });
  if (!found.length) return null;
  found.sort((a, b) => a.price - b.price);
  function median(list) {
    const mid = Math.floor(list.length / 2);
    return list.length % 2 ? list[mid].price : (list[mid - 1].price + list[mid].price) / 2;
  }
  let med = median(found);
  const kept = found.filter((f) => f.price >= med * 0.4 && f.price <= med * 2.5);
  if (kept.length) med = median(kept);
  else return { offers: found, median: med, count: found.length };
  return { offers: kept, median: med, count: kept.length };
}

export function extractPrices(results, identity) {
  const data = extractPriceOffers(results, identity);
  if (!data) return null;
  const nearest = data.offers
    .slice()
    .sort((a, b) => Math.abs(a.price - data.median) - Math.abs(b.price - data.median))[0];
  return {
    price: Math.round(data.median * 100) / 100,
    source: nearest.source,
    sourceUrl: nearest.sourceUrl,
    count: data.count,
  };
}

/* The cheapest credible offer from a shop you can buy from, linking
   straight to that shop's page for the wine. */
export function bestPriceFromResults(results, identity) {
  const data = extractPriceOffers(results, identity);
  if (!data) return null;
  const credible = data.offers.filter((o) => o.price >= data.median * 0.55);
  const pool = credible.length ? credible : data.offers;
  const aggregator = /wine-searcher\.com|vivino\.com|cellartracker\.com|google\.|bing\.com|duckduckgo/;
  const direct = pool.filter((o) => !aggregator.test(hostOf(o.sourceUrl)))[0];
  const chosen = direct || pool[0];
  return {
    price: chosen.price,
    source: chosen.source,
    sourceUrl: chosen.sourceUrl,
    count: data.count,
    direct: !!direct,
  };
}

/**
 * Price check for one wine, mirroring the dashboard's checkWinePrice().
 * Returns { ok, price?, dropped?, belowTarget?, count?, offline? } and
 * mutates the passed wine's price fields + priceHistory the same way.
 */
export async function checkWinePrice(w) {
  const identity = {
    name: w.name,
    producer: w.producer,
    vintage: w.vintage,
    grapes: w.grapes,
    region: w.region,
    country: w.country,
  };
  const query =
    [w.producer, w.name, w.vintage].filter(Boolean).join(" ") + " wine buy price UK";
  try {
    const results = await searchWeb(query);
    const hit = extractPrices(results, identity);
    w.priceCheckedAt = todayISO();
    if (!hit) return { ok: false };
    const prev = num(w.marketPrice);
    w.marketPrice = String(hit.price);
    w.marketPriceAt = todayISO();
    w.marketPriceSource = hit.source;
    w.marketPriceUrl = hit.sourceUrl;
    w.priceHistory = w.priceHistory || [];
    const last = w.priceHistory[w.priceHistory.length - 1];
    if (!last || last.price !== hit.price || last.date !== todayISO()) {
      w.priceHistory.push({ date: todayISO(), price: hit.price, source: hit.source, sourceUrl: hit.sourceUrl });
      w.priceHistory = w.priceHistory.slice(-24);
    }
    return {
      ok: true,
      price: hit.price,
      prev,
      count: hit.count,
      dropped: prev && hit.price < prev ? prev - hit.price : 0,
      belowTarget: num(w.targetPrice) && hit.price <= num(w.targetPrice),
    };
  } catch {
    w.priceCheckedAt = todayISO();
    return { ok: false, offline: true };
  }
}
