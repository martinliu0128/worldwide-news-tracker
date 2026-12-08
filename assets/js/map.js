import {
  CATEGORIES, CAT, WORLD_50M, IMAGERY, IMAGERY_MAX_ZOOM, IMAGERY_CREDIT, dtg, age, coord, esc, loadJSON, articleHref, startClock, reducedMotion,
} from "./common.js";
import { initMarkets } from "./markets.js";

const L = window.L;
const topojson = window.topojson;


const $ = (id) => document.getElementById(id);
const els = {
  plot: $("plot"), crosshair: $("crosshair"), intel: $("intel"),
  fields: $("fields"), reports: $("reports"), period: $("period"), count: $("count"),
  countLabel: $("count-label"), status: $("status"), readout: $("readout"), sources: $("sources"),
};

const MIN_GAP = 34;      // px kept between reticles on screen
let lastPointer = "mouse"; // "touch" when the last press came from a finger

const state = {
  all: [], date: "", latestDate: "", field: null,  // one field at a time; none until chosen
  pinned: null, current: null, firstPlot: true,
};

let map, markerLayer;
const markers = new Map(); // story id -> { marker, ox, oy }

/* ------------------------------------------------------------ boot */

async function init() {
  startClock($("clock"));
  initMarkets($("markets-btn"), $("markets-panel"));
  readURL();
  buildFieldButtons();
  bindControls();
  setupMap();

  const index = await loadJSON("data/index.json").catch(() => ({ dates: [] }));
  buildPeriodSelect(index.dates || []);
  loadBorders();
  await loadStories();
}

function readURL() {
  const p = new URLSearchParams(location.search);
  state.date = p.get("d") || "";
  const f = p.get("f");
  state.field = CAT[f] ? f : null;
}

function writeURL() {
  const p = new URLSearchParams();
  if (state.date) p.set("d", state.date);
  if (state.field) p.set("f", state.field);
  const qs = p.toString();
  history.replaceState(null, "", qs ? `?${qs}` : location.pathname);
}

async function loadStories() {
  setStatus("Loading reports…");
  const url = state.date ? `data/archive/${state.date}.json` : "data/latest.json";
  try {
    const data = await loadJSON(url);
    state.all = (data.items || []).filter((s) => s.location && CAT[s.category]);
    state.generated = data.generated_at;
    state.perField = data.per_field;
    state.editionDate = data.date;
    state.firstPlot = true;
    hideIntel(true);
    render();
  } catch (err) {
    state.all = [];
    render();
    setStatus(`Reports could not be loaded (${err.message}). Run scripts/fetch_news.py to create the data files, then reload.`);
  }
}

/* ------------------------------------------------------------ controls */

const fmtDate = (d) => new Date(`${d}T12:00:00Z`).toLocaleDateString("en-GB", {
  weekday: "short", day: "numeric", month: "short", year: "numeric", timeZone: "UTC",
});

function buildPeriodSelect(dates) {
  const [latest, ...older] = dates;
  state.latestDate = latest || "";
  els.period.innerHTML =
    `<option value="">${latest ? `Today's edition, ${fmtDate(latest)}` : "Today's edition"}</option>` +
    older.map((d) => `<option value="${d}">${fmtDate(d)}</option>`).join("");
  if (state.date === latest || !older.includes(state.date)) state.date = "";
  els.period.value = state.date;
}

function buildFieldButtons() {
  els.fields.innerHTML = CATEGORIES.map((c) => `
    <button type="button" class="field" data-key="${c.key}" aria-pressed="false">
      <span class="field__mark" aria-hidden="true"></span>
      <span class="field__label">${c.label}</span>
      <span class="field__count" data-count="${c.key}">0</span>
    </button>`).join("");
}

function bindControls() {
  els.fields.addEventListener("click", (e) => {
    const btn = e.target.closest(".field");
    if (!btn) return;
    const key = btn.dataset.key;
    state.field = state.field === key ? null : key;  // choosing it again clears the map
    state.firstPlot = true;                          // each new field gets the lock-on sequence
    hideIntel(true);
    writeURL();
    render();
  });
  els.period.addEventListener("change", () => {
    state.date = els.period.value;
    writeURL();
    loadStories();
  });
  $("zoom-in").addEventListener("click", () => map.zoomIn(1));
  $("zoom-out").addEventListener("click", () => map.zoomOut(1));
  $("zoom-reset").addEventListener("click", () => resetView(true));
  document.addEventListener("keydown", (e) => { if (e.key === "Escape") hideIntel(true); });
}

/* ------------------------------------------------------------ map */

/** Zoom at which the world fills the panel: full width, and 80°N–60°S in height. */
function fitZoom() {
  const { width, height } = els.plot.getBoundingClientRect();
  const byWidth = Math.log2(width / 256);
  const byHeight = Math.log2(height / (256 * 0.6));
  return Math.max(byWidth, byHeight);
}

function resetView(animate = false) {
  const z = fitZoom();
  map.setMinZoom(z);
  const narrow = els.plot.getBoundingClientRect().width < 640;
  map.setView(narrow ? [22, 18] : [18, 8], z, { animate });
}

function setupMap() {
  map = L.map("map", {
    zoomControl: false,
    attributionControl: true,
    zoomSnap: 0.25,
    zoomDelta: 1,
    wheelPxPerZoomLevel: 90,
    maxZoom: IMAGERY_MAX_ZOOM + 1,
    maxBounds: [[-80, -180], [85, 180]],
    maxBoundsViscosity: 1,
    worldCopyJump: false,
  });
  map.attributionControl.setPrefix('<a href="https://leafletjs.com">Leaflet</a>');

  let tileErrors = 0;
  L.tileLayer(IMAGERY, {
    maxNativeZoom: IMAGERY_MAX_ZOOM,
    maxZoom: IMAGERY_MAX_ZOOM + 1,
    noWrap: true,
    bounds: [[-85.05, -180], [85.05, 180]],
    className: "imagery",
    attribution: IMAGERY_CREDIT,
  }).on("tileerror", () => {
    if (++tileErrors === 6) setStatus("Satellite imagery is not loading. Points and filters still work.");
  }).addTo(map);

  // Latitude/longitude grid every 15°, equator dashed.
  const grid = [];
  for (let lat = -75; lat <= 75; lat += 15) grid.push([[lat, -180], [lat, 180]]);
  for (let lon = -180; lon <= 180; lon += 15) grid.push([[-85, lon], [85, lon]]);
  L.polyline(grid, { className: "grid-line", interactive: false }).addTo(map);
  L.polyline([[0, -180], [0, 180]], { className: "grid-line grid-line--equator", interactive: false }).addTo(map);

  markerLayer = L.layerGroup().addTo(map);
  resetView();

  map.on("move zoom", () => { if (state.current) placeIntel(state.current); });
  map.on("movestart", () => { if (!state.pinned) hideIntel(); });
  map.on("zoomstart", () => els.crosshair.classList.add("is-moving"));
  map.on("zoomend", () => { els.crosshair.classList.remove("is-moving"); layoutMarkers(); });
  map.on("mousemove", (e) => { els.readout.textContent = `Cursor ${coord(e.latlng.lat, e.latlng.lng)}`; });
  map.on("click", () => hideIntel(true));

  new ResizeObserver(() => {
    map.invalidateSize();
    const z = fitZoom();
    map.setMinZoom(z);
    if (map.getZoom() < z) map.setZoom(z);
    layoutMarkers();
  }).observe(els.plot);
}

async function loadBorders() {
  try {
    const world = await loadJSON(WORLD_50M);
    const borders = topojson.mesh(world, world.objects.countries, (a, b) => a !== b);
    L.geoJSON(borders, { className: "border-line", interactive: false }).addTo(map);
  } catch { /* imagery alone still shows the coastlines */ }
}

/* ------------------------------------------------------------ render */

function filtered() {
  return state.field ? state.all.filter((s) => s.category === state.field) : [];
}

function render() {
  const shown = filtered();

  for (const btn of els.fields.querySelectorAll(".field")) {
    btn.setAttribute("aria-pressed", String(btn.dataset.key === state.field));
  }
  for (const c of CATEGORIES) {
    els.fields.querySelector(`[data-count="${c.key}"]`).textContent =
      state.all.filter((s) => s.category === c.key).length;
  }

  const total = state.all.length;
  els.count.textContent = state.field ? shown.length : total;
  els.countLabel.textContent = state.field
    ? `in ${CAT[state.field].label}`
    : "reports today";

  const sources = [...new Set(state.all.flatMap((s) => [s.source, ...(s.coverage || []).map((c) => c.source)]))].sort();
  els.sources.textContent = sources.length
    ? `The ${state.perField || 20} most important reports per field, drawn from ${sources.join(", ")}. Updated ${state.generated ? dtg(state.generated) : "recently"}.`
    : "No sources loaded.";

  if (!total) setStatus(state.date ? "No edition was published for this day." : "Today's edition has not been published yet.");
  else if (!state.field) setStatus(`Choose a field to plot its ${state.perField || 20} most important reports.`);
  else if (!shown.length) setStatus(`No ${CAT[state.field].label.toLowerCase()} reports made this edition. Choose another field.`);
  else setStatus("");

  renderList(shown);
  plot(shown);
}

function rankLabel(s) {
  return s.rank ? `${CAT[s.category].label}, no. ${s.rank}` : CAT[s.category].label;
}

function renderList(shown) {
  const now = Date.now();
  if (!state.field) {
    els.reports.innerHTML = `<li class="reports__empty">Choose a field above. Its reports are listed here, most important first.</li>`;
    return;
  }
  els.reports.innerHTML = shown.map((s) => `
    <li>
      <a class="report" href="${articleHref(s, state.editionDate)}" data-id="${s.id}">
        <span class="report__rank" aria-hidden="true">${String(s.rank || "").padStart(2, "0")}</span>
        <span class="report__time"><time datetime="${s.published}">${dtg(s.published)}</time> <span>${age(s.published, now)}</span></span>
        <span class="report__title">${esc(s.title)}</span>
        <span class="report__place">${esc(placeName(s.location))}${s.coverage?.length ? ` <span class="report__field">${s.coverage.length + 1} outlets</span>` : ""}</span>
      </a>
    </li>`).join("");
}

function placeName(loc) {
  return loc.name === loc.country ? loc.country : `${loc.name}, ${loc.country}`;
}

function plot(shown) {
  markerLayer.clearLayers();
  markers.clear();
  const animate = state.firstPlot && !reducedMotion();
  state.firstPlot = false;

  shown.forEach((s, order) => {
    const lead = s.rank && s.rank <= 3;
    const classes = ["marker", lead && "marker--lead", s.location.precision === "region" && "marker--approx",
      animate && "is-plotting"].filter(Boolean).join(" ");
    const icon = L.divIcon({
      className: classes,
      html: `<span class="marker__origin"></span><span class="marker__leader"></span>` +
            `<span class="marker__body"><span class="reticle"><span class="reticle__pip"></span></span>` +
            `<span class="marker__rank">${String(s.rank || "").padStart(2, "0")}</span></span>`,
      iconSize: [30, 30],
      iconAnchor: [15, 15],
    });
    const marker = L.marker([s.location.lat, s.location.lon], {
      icon, keyboard: true, zIndexOffset: 1000 - order,
    });
    const entry = { marker, story: s, ox: 0, oy: 0 };
    marker.on("add", () => {
      const el = marker.getElement();
      // Most important reports land first in the load sequence.
      if (animate) el.style.setProperty("--delay", `${Math.round((order / Math.max(1, shown.length)) * 1100)}ms`);
      el.setAttribute("role", "link");
      el.setAttribute("aria-label", `${rankLabel(s)}: ${s.title}. ${placeName(s.location)}.`);
      const body = el.querySelector(".marker__body");
      // Hovering with a mouse shows the brief; a click opens the full report.
      body.addEventListener("pointerenter", (e) => { if (e.pointerType !== "touch") showIntel(s); });
      body.addEventListener("pointerleave", (e) => { if (e.pointerType !== "touch" && !state.pinned) hideIntel(); });
      body.addEventListener("pointerdown", (e) => { lastPointer = e.pointerType; });
      el.addEventListener("focus", () => showIntel(s));
      el.addEventListener("blur", () => { if (!state.pinned) hideIntel(); });
    });
    marker.on("click", (e) => {
      L.DomEvent.stopPropagation(e);
      // A finger has no hover, so the first tap shows the brief and the second opens it.
      if (lastPointer === "touch" && state.pinned !== s.id) {
        state.pinned = s.id;
        showIntel(s, true);
        return;
      }
      location.href = articleHref(s, state.editionDate);
    });
    marker.addTo(markerLayer);
    markers.set(s.id, entry);
  });

  layoutMarkers();
  if (animate) {
    setTimeout(() => {
      for (const { marker } of markers.values()) marker.getElement()?.classList.remove("is-plotting");
    }, 2200);
  }
}

/**
 * Pushes markers apart on screen until none overlap, so reports that sit at
 * (nearly) the same place stay separately hoverable at every zoom. A leader
 * line runs from each moved marker back to its true location.
 */
function layoutMarkers() {
  const pts = [...markers.values()].map((m, i) => {
    const p = map.latLngToLayerPoint(m.marker.getLatLng());
    return { m, i, x0: p.x, y0: p.y, x: p.x, y: p.y };
  });
  for (let iter = 0; iter < 120; iter++) {
    let moved = false;
    for (let a = 0; a < pts.length; a++) {
      for (let b = a + 1; b < pts.length; b++) {
        const A = pts[a], B = pts[b];
        let dx = B.x - A.x, dy = B.y - A.y;
        let d = Math.hypot(dx, dy);
        if (d >= MIN_GAP) continue;
        if (d < 0.5) { // identical points: start them off in different directions
          const ang = (B.i * 2.39996) % (2 * Math.PI);
          dx = Math.cos(ang); dy = Math.sin(ang); d = 1;
        }
        const push = (MIN_GAP - d) / 2 + 0.5;
        const ux = dx / d, uy = dy / d;
        A.x -= ux * push; A.y -= uy * push;
        B.x += ux * push; B.y += uy * push;
        moved = true;
      }
    }
    if (!moved) break;
  }
  for (const p of pts) {
    p.m.ox = p.x - p.x0;
    p.m.oy = p.y - p.y0;
    const el = p.m.marker.getElement();
    if (!el) continue;
    const dist = Math.hypot(p.m.ox, p.m.oy);
    el.querySelector(".marker__body").style.transform = `translate(${p.m.ox.toFixed(1)}px, ${p.m.oy.toFixed(1)}px)`;
    el.classList.toggle("is-offset", dist > 3);
    const leader = el.querySelector(".marker__leader");
    leader.style.width = `${dist.toFixed(1)}px`;
    leader.style.transform = `rotate(${Math.atan2(p.m.oy, p.m.ox)}rad)`;
  }
  if (state.current) placeIntel(state.current);
}

/* ------------------------------------------------------------ intel card */

function showIntel(story, pinnedByTouch = false) {
  if (state.current?.id === story.id && !els.intel.hidden && !pinnedByTouch) return;
  state.current = story;
  for (const [id, { marker }] of markers) marker.getElement()?.classList.toggle("is-active", id === story.id);
  for (const a of els.reports.querySelectorAll(".report")) a.classList.toggle("is-active", a.dataset.id === story.id);

  const more = (story.coverage || []).length;
  const img = story.image
    ? `<figure class="intel__img"><img src="${esc(story.image)}" alt="" referrerpolicy="no-referrer" onerror="this.parentNode.classList.add('is-missing');this.remove()"></figure>`
    : `<figure class="intel__img is-missing"></figure>`;
  els.intel.innerHTML = `
    ${img}
    <div class="intel__body">
      <p class="intel__field"><span class="intel__rank">${String(story.rank || "").padStart(2, "0")}</span>${rankLabel(story)}</p>
      <h3 class="intel__title">${esc(story.title)}</h3>
      <p class="intel__summary">${esc(story.summary || "No summary was published with this report.")}</p>
      <dl class="intel__meta">
        <div><dt>Location</dt><dd>${esc(placeName(story.location))}</dd></div>
        <div><dt>Filed</dt><dd class="mono">${dtg(story.published)}</dd></div>
        <div><dt>Source</dt><dd>${esc(story.source)}${more ? ` <span class="intel__more">+${more}</span>` : ""}</dd></div>
      </dl>
      ${pinnedByTouch
        ? `<a class="intel__open" href="${articleHref(story, state.editionDate)}">Open the full report</a>`
        : `<p class="intel__hint">Click the point to open the full report</p>`}
    </div>`;
  els.intel.classList.toggle("is-pinned", pinnedByTouch);
  els.intel.hidden = false;
  els.crosshair.classList.add("is-on");
  placeIntel(story);
}

function placeIntel(story) {
  const m = markers.get(story.id);
  if (!m) return;
  const p = map.latLngToContainerPoint(m.marker.getLatLng());
  const x = p.x + m.ox, y = p.y + m.oy;
  const { width, height } = els.plot.getBoundingClientRect();
  els.crosshair.style.setProperty("--x", `${x}px`);
  els.crosshair.style.setProperty("--y", `${y}px`);

  const cw = els.intel.offsetWidth, ch = els.intel.offsetHeight, gap = 24;
  let left = x + gap;
  if (left + cw > width - 12) left = x - gap - cw;
  if (left < 12) left = Math.max(12, Math.min(width - cw - 12, x - cw / 2));
  const top = Math.max(12, Math.min(height - ch - 12, y - ch / 2));
  els.intel.style.transform = `translate(${Math.round(left)}px, ${Math.round(top)}px)`;
}

function hideIntel(unpin = false) {
  if (unpin) state.pinned = null;
  state.current = null;
  els.intel.hidden = true;
  els.crosshair.classList.remove("is-on");
  for (const { marker } of markers.values()) marker.getElement()?.classList.remove("is-active");
  for (const a of els.reports.querySelectorAll(".report.is-active")) a.classList.remove("is-active");
}

/* list ↔ map linking */
els.reports.addEventListener("mouseover", (e) => {
  const a = e.target.closest(".report");
  if (!a) return;
  const story = state.all.find((s) => s.id === a.dataset.id);
  if (story) showIntel(story);
});
els.reports.addEventListener("mouseleave", () => { if (!state.pinned) hideIntel(); });
els.reports.addEventListener("focusin", (e) => {
  const a = e.target.closest(".report");
  const story = a && state.all.find((s) => s.id === a.dataset.id);
  if (story) showIntel(story);
});

function setStatus(msg) {
  els.status.textContent = msg;
  els.status.hidden = !msg;
}

init();
