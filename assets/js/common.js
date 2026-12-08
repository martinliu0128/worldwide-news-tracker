// Shared helpers for the map and the debrief page.

// One signal colour for every field: the map shows one field at a time.
const SIGNAL = "#5ED6F2";

export const CATEGORIES = [
  { key: "politics", label: "Politics", color: SIGNAL },
  { key: "conflict", label: "War & conflict", color: SIGNAL },
  { key: "economy", label: "Economy", color: SIGNAL },
  { key: "technology", label: "Technology", color: SIGNAL },
  { key: "society", label: "Society", color: SIGNAL },
  { key: "science", label: "Science & health", color: SIGNAL },
  { key: "environment", label: "Environment", color: SIGNAL },
];

export const CAT = Object.fromEntries(CATEGORIES.map((c) => [c.key, c]));

export const WORLD_50M = "https://cdn.jsdelivr.net/npm/world-atlas@2/countries-50m.json";
export const WORLD_110M = "https://cdn.jsdelivr.net/npm/world-atlas@2/countries-110m.json";

// NASA Blue Marble satellite mosaic (public domain), served by NASA GIBS.
export const IMAGERY = "https://gibs.earthdata.nasa.gov/wmts/epsg3857/best/BlueMarble_ShadedRelief_Bathymetry/default/GoogleMapsCompatible_Level8/{z}/{y}/{x}.jpeg";
export const IMAGERY_MAX_ZOOM = 8;
export const IMAGERY_CREDIT = 'Imagery: <a href="https://earthdata.nasa.gov/gibs">NASA Blue Marble, GIBS</a>';

const MONTHS = ["JAN", "FEB", "MAR", "APR", "MAY", "JUN", "JUL", "AUG", "SEP", "OCT", "NOV", "DEC"];
const pad = (n) => String(n).padStart(2, "0");

/** Military date-time group, e.g. 080412Z DEC 26. */
export function dtg(input) {
  const d = input instanceof Date ? input : new Date(input);
  return `${pad(d.getUTCDate())}${pad(d.getUTCHours())}${pad(d.getUTCMinutes())}Z ${MONTHS[d.getUTCMonth()]} ${String(d.getUTCFullYear()).slice(2)}`;
}

/** "3 h ago" style age, for scanning the list quickly. */
export function age(input, now = Date.now()) {
  const mins = Math.max(0, Math.round((now - new Date(input).getTime()) / 60000));
  if (mins < 60) return `${mins} min ago`;
  const hrs = Math.round(mins / 60);
  if (hrs < 48) return `${hrs} h ago`;
  return `${Math.round(hrs / 24)} days ago`;
}

export function coord(lat, lon) {
  const ns = lat >= 0 ? "N" : "S";
  const ew = lon >= 0 ? "E" : "W";
  return `${Math.abs(lat).toFixed(2)}°${ns} ${Math.abs(lon).toFixed(2)}°${ew}`;
}

/** Case-file number derived from the story's time and id. */
export function fileNo(story) {
  const d = new Date(story.published);
  return `WW-${pad(d.getUTCMonth() + 1)}${pad(d.getUTCDate())}-${story.id.slice(0, 6).toUpperCase()}`;
}

export const PRECISION = {
  city: "City-level fix",
  country: "Country-level fix",
  region: "Approximate: region only",
  verified: "Verified from the article",
};

export function esc(s) {
  return String(s ?? "").replace(/[&<>"']/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" })[c]);
}

export async function loadJSON(url) {
  const res = await fetch(url, { cache: "no-cache" });
  if (!res.ok) throw new Error(`${url} answered ${res.status}`);
  return res.json();
}

export function articleHref(story, date) {
  const d = date || story.published.slice(0, 10);
  return `article.html?id=${encodeURIComponent(story.id)}&d=${d}`;
}

/** Ticks the classification-strip clock once a minute. */
export function startClock(el) {
  const tick = () => { el.textContent = dtg(new Date()); };
  tick();
  setInterval(tick, 30_000);
}

/** Great-circle distance in km. */
export function distanceKm(a, b) {
  const R = 6371, rad = Math.PI / 180;
  const dLat = (b.lat - a.lat) * rad, dLon = (b.lon - a.lon) * rad;
  const h = Math.sin(dLat / 2) ** 2 + Math.cos(a.lat * rad) * Math.cos(b.lat * rad) * Math.sin(dLon / 2) ** 2;
  return 2 * R * Math.asin(Math.sqrt(h));
}

export const reducedMotion = () => window.matchMedia("(prefers-reduced-motion: reduce)").matches;
