import {
  CAT, IMAGERY, IMAGERY_MAX_ZOOM, IMAGERY_CREDIT, PRECISION, dtg, age, coord, esc, fileNo, loadJSON, articleHref, startClock, distanceKm,
} from "./common.js";
import { initMarkets } from "./markets.js";

const L = window.L;
const main = document.getElementById("file");

startClock(document.getElementById("clock"));
initMarkets(document.getElementById("markets-btn"), document.getElementById("markets-panel"));

async function init() {
  const p = new URLSearchParams(location.search);
  const id = p.get("id");
  const date = p.get("d");

  let pool = [];
  let story = null;
  let edition = date;
  for (const url of [date && `data/archive/${date}.json`, "data/latest.json"].filter(Boolean)) {
    try {
      const data = await loadJSON(url);
      pool = data.items || [];
      edition = data.date || date;
      story = pool.find((s) => s.id === id);
      if (story) break;
    } catch { /* try the next file */ }
  }

  if (!story) return renderMissing();
  render(story, pool, edition);
}

function placeName(loc) {
  return loc.name === loc.country ? loc.country : `${loc.name}, ${loc.country}`;
}

function paragraphs(text) {
  return String(text || "").split(/\n\s*\n/).map((t) => t.trim()).filter(Boolean)
    .map((t) => `<p>${esc(t)}</p>`).join("");
}

function render(story, pool, edition) {
  const c = CAT[story.category] || { label: story.category, color: "#BFD4E0" };
  const loc = story.location;
  const db = story.debrief;
  document.title = `${story.title} · Worldwide News Tracker`;
  main.style.setProperty("--c", c.color);

  const coverage = story.coverage || [];
  const nearby = pool
    .filter((s) => s.id !== story.id && s.location)
    .map((s) => ({ s, km: distanceKm(loc, s.location) }))
    .sort((a, b) => a.km - b.km)
    .slice(0, 5);

  const image = story.image
    ? `<img src="${esc(story.image)}" alt="" referrerpolicy="no-referrer" onerror="this.replaceWith(Object.assign(document.createElement('div'),{className:'is-missing'}))">`
    : `<div class="is-missing"></div>`;

  // Every outlet's own account of the event, earliest first.
  const accounts = [
    { source: story.source, title: story.title, url: story.url, summary: story.summary, published: story.published },
    ...coverage,
  ].sort((a, b) => (a.published || "").localeCompare(b.published || ""));
  const times = accounts.map((a) => a.published).filter(Boolean).sort();

  const reported = coverage.length
    ? `<section aria-labelledby="h-accounts"><h2 id="h-accounts">How ${accounts.length} outlets reported it</h2>
         <ol class="accounts">${accounts.map((a) => `
           <li class="account">
             <p class="account__meta"><span class="account__source">${esc(a.source)}</span>${a.published ? ` <time datetime="${a.published}">${dtg(a.published)}</time>` : ""}</p>
             <h3 class="account__title"><a href="${esc(a.url)}" target="_blank" rel="noopener">${esc(a.title)}</a></h3>
             ${a.summary ? `<p class="account__summary">${esc(a.summary)}</p>` : ""}
           </li>`).join("")}
         </ol></section>`
    : `<section aria-labelledby="h-accounts"><h2 id="h-accounts">Coverage</h2>
         <p>${esc(story.source)} was the only outlet in today's sources to carry this story. It ranked on how prominently ${esc(story.source)} placed it.</p></section>`;

  const facts = `
    <section aria-labelledby="h-facts"><h2 id="h-facts">Report details</h2>
      <dl class="factsheet">
        <div><dt>Field</dt><dd>${esc(c.label)}${story.rank ? `, ranked ${story.rank} of today's ${esc(c.label.toLowerCase())} reports` : ""}</dd></div>
        <div><dt>First reported</dt><dd><time datetime="${times[0] || story.published}">${dtg(times[0] || story.published)}</time></dd></div>
        ${times.length > 1 ? `<div><dt>Latest update</dt><dd><time datetime="${times[times.length - 1]}">${dtg(times[times.length - 1])}</time></dd></div>` : ""}
        <div><dt>Outlets</dt><dd>${accounts.map((a) => esc(a.source)).join(", ")}</dd></div>
        <div><dt>Location</dt><dd>${esc(placeName(loc))}, ${coord(loc.lat, loc.lon)}<small>${esc(PRECISION[loc.precision] || "")}</small></dd></div>
        <div><dt>Edition</dt><dd>${esc(edition || story.published.slice(0, 10))}</dd></div>
      </dl>
    </section>`;

  const body = db
    ? `<section aria-labelledby="h-brief"><h2 id="h-brief">Debrief</h2>${paragraphs(db.brief)}</section>
       <section aria-labelledby="h-points"><h2 id="h-points">Key points</h2>
         <ol class="points">${db.key_points.map((k) => `<li>${esc(k)}</li>`).join("")}</ol></section>
       <section aria-labelledby="h-bg"><h2 id="h-bg">Background</h2>${paragraphs(db.background)}</section>
       ${reported}${facts}`
    : `<section aria-labelledby="h-brief"><h2 id="h-brief">Summary</h2>
         ${paragraphs(story.summary || "The publisher filed this report without a summary.")}
       </section>
       ${reported}${facts}`;

  main.innerHTML = `
    <nav class="file__nav" aria-label="File navigation">
      <a class="backlink" href="./" id="back">
        <svg viewBox="0 0 14 14" aria-hidden="true"><path d="M9 2L4 7l5 5" /></svg>Back to the map
      </a>
      <p class="file__no">File <span class="mono">${fileNo(story)}</span></p>
    </nav>

    <header class="file__head">
      <p class="file__field"><span class="field__swatch" aria-hidden="true" style="--c:${c.color}"></span>${esc(c.label)}${story.rank ? `, no. ${story.rank} today` : ""}</p>
      <h1 class="file__title">${esc(story.title)}</h1>
      <dl class="file__facts">
        <div><dt>Location</dt><dd>${esc(placeName(loc))}<small>${esc(PRECISION[loc.precision] || "")}</small></dd></div>
        <div><dt>Filed</dt><dd><time datetime="${story.published}">${dtg(story.published)}</time><small>${age(story.published)}</small></dd></div>
        <div><dt>Source</dt><dd>${esc(story.source)}${coverage.length ? `<small>and ${coverage.length} other outlet${coverage.length > 1 ? "s" : ""}</small>` : ""}</dd></div>
        <div><dt>Coordinates</dt><dd class="mono">${coord(loc.lat, loc.lon)}</dd></div>
      </dl>
    </header>

    <div class="file__grid">
      <article class="debrief">
        <figure class="evidence"><div class="evidence__frame">${image}</div>
          <figcaption>Image: ${esc(story.source)}</figcaption>
        </figure>
        ${body}
        <a class="source-link" href="${esc(story.url)}" target="_blank" rel="noopener">Read the full story at ${esc(story.source)}</a>
      </article>

      <aside class="sidebar" aria-label="Location and related reports">
        <section class="locator" aria-labelledby="h-loc">
          <h2 id="h-loc">Location</h2>
          <div class="locator__map"><div id="locator-map" role="img" aria-label="Satellite view centred on ${esc(placeName(loc))}"></div><span class="locator__cross" aria-hidden="true"></span></div>
          <p class="locator__fix"><span class="mono">${coord(loc.lat, loc.lon)}</span><span>${esc(PRECISION[loc.precision] || "")}</span></p>
        </section>
        ${nearby.length ? `
        <section aria-labelledby="h-near">
          <h2 id="h-near">Nearest other reports</h2>
          <ul class="nearby">${nearby.map(({ s, km }) => `
            <li><a href="${articleHref(s, edition)}" style="--c:${(CAT[s.category] || c).color}">
              <span class="nearby__title">${esc(s.title)}</span>
              <span class="nearby__meta">${esc(placeName(s.location))}, ${km < 1 ? "same location" : `${Math.round(km).toLocaleString("en-GB")} km away`}</span>
            </a></li>`).join("")}
          </ul>
        </section>` : ""}
      </aside>
    </div>`;

  // Return to the map with its filters intact when we came from it.
  document.getElementById("back").addEventListener("click", (e) => {
    try {
      const ref = new URL(document.referrer);
      if (ref.origin === location.origin && !ref.pathname.endsWith("article.html")) {
        e.preventDefault();
        history.back();
      }
    } catch { /* no referrer: follow the link */ }
  });

  drawLocator(loc);
}

function drawLocator(loc) {
  // A fixed satellite inset: closer in for city-level fixes, wider for regions.
  const zoom = { city: 4, verified: 4, country: 3, region: 2 }[loc.precision] ?? 4;
  const inset = L.map("locator-map", {
    center: [loc.lat, loc.lon], zoom,
    zoomControl: false, dragging: false, scrollWheelZoom: false, doubleClickZoom: false,
    touchZoom: false, boxZoom: false, keyboard: false, attributionControl: true,
  });
  inset.attributionControl.setPrefix(false);
  L.tileLayer(IMAGERY, {
    maxNativeZoom: IMAGERY_MAX_ZOOM, noWrap: true, className: "imagery", attribution: IMAGERY_CREDIT,
  }).addTo(inset);
  L.marker([loc.lat, loc.lon], {
    interactive: false,
    icon: L.divIcon({
      className: `marker marker--lead is-active${loc.precision === "region" ? " marker--approx" : ""}`,
      html: `<span class="reticle"><span class="reticle__pip"></span></span>`,
      iconSize: [30, 30], iconAnchor: [15, 15],
    }),
  }).addTo(inset);
}

function renderMissing() {
  main.innerHTML = `
    <div class="missing-file">
      <h1>This report is no longer on file</h1>
      <p>Reports stay in the daily archive by the date they were filed. The link may be from a day that is no longer kept, or it may be mistyped.</p>
      <p><a class="source-link" href="./">Back to the map</a></p>
    </div>`;
}

init();
