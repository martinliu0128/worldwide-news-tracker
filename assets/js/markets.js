// Markets menu: today's capital-market snapshot in a drop-down panel.
import { dtg, esc, loadJSON } from "./common.js";

const GROUPS = ["Currencies", "Rates & inflation", "Equities", "Commodities", "Crypto"];

function asOf(item) {
  if (/^\d{4}-\d{2}$/.test(item.as_of)) { // monthly figures such as CPI
    return new Date(`${item.as_of}-15T00:00:00Z`).toLocaleDateString("en-GB", { month: "short", year: "numeric", timeZone: "UTC" });
  }
  return new Date(`${item.as_of}T12:00:00Z`).toLocaleDateString("en-GB", { day: "numeric", month: "short", timeZone: "UTC" });
}

function value(item) {
  const n = item.value.toLocaleString("en-US", { minimumFractionDigits: item.decimals, maximumFractionDigits: item.decimals });
  return item.kind === "rate" ? `${n}%` : n;
}

/** Change since the previous close: % for prices, percentage points for rates. */
function change(item) {
  const raw = item.kind === "rate" ? item.change : item.change_pct;
  if (raw == null) return { text: "", dir: "flat", label: "" };
  const rounded = Number(raw.toFixed(2));
  const dir = rounded > 0 ? "up" : rounded < 0 ? "down" : "flat";
  const mag = Math.abs(rounded).toFixed(2);
  const sign = dir === "up" ? "+" : dir === "down" ? "−" : "";
  const unit = item.kind === "rate" ? " pt" : "%";
  const word = { up: "up", down: "down", flat: "unchanged" }[dir];
  return { text: `${sign}${mag}${unit}`, dir, label: dir === "flat" ? "unchanged" : `${word} ${mag}${unit === "%" ? " percent" : " percentage points"}` };
}

function row(item) {
  if (item.value == null) {
    return `<li class="mkt"><span class="mkt__label">${esc(item.label)}</span><span class="mkt__na">Not available today</span></li>`;
  }
  const c = change(item);
  return `
    <li class="mkt">
      <span class="mkt__label">${esc(item.label)}<small>${esc(item.unit)}, ${asOf(item)}</small></span>
      <span class="mkt__value">${value(item)}</span>
      <span class="mkt__change mkt__change--${c.dir}" aria-label="${c.label}">${c.dir === "up" ? "▲" : c.dir === "down" ? "▼" : "■"} ${c.text}</span>
    </li>`;
}

export async function initMarkets(button, panel) {
  let loaded = false;

  async function fill() {
    loaded = true;
    try {
      const data = await loadJSON("data/markets.json");
      const groups = GROUPS.map((g) => {
        const items = data.items.filter((i) => i.group === g);
        return items.length ? `<section class="mkts__group"><h3>${g}</h3><ul>${items.map(row).join("")}</ul></section>` : "";
      }).join("");
      const sources = [...new Set(data.items.filter((i) => i.source).map((i) => i.source.split(",")[0]))].join(", ");
      panel.innerHTML = `
        <header class="mkts__head"><h2>Markets</h2><p>Daily snapshot, updated <time datetime="${data.generated_at}">${dtg(data.generated_at)}</time></p></header>
        ${groups}
        <p class="mkts__note">Latest close or published figure at update time, not live quotes. Change is against the previous close or release. Sources: ${esc(sources)}.</p>`;
    } catch (err) {
      loaded = false;
      panel.innerHTML = `<p class="mkts__note">Market figures could not be loaded (${esc(err.message)}). Run scripts/fetch_markets.py to create them, then reload.</p>`;
    }
  }

  function open() {
    if (!loaded) fill();
    panel.hidden = false;
    button.setAttribute("aria-expanded", "true");
  }
  function close(focusButton = false) {
    panel.hidden = true;
    button.setAttribute("aria-expanded", "false");
    if (focusButton) button.focus();
  }

  button.addEventListener("click", (e) => {
    e.stopPropagation();
    panel.hidden ? open() : close();
  });
  panel.addEventListener("click", (e) => e.stopPropagation());
  document.addEventListener("click", () => { if (!panel.hidden) close(); });
  document.addEventListener("keydown", (e) => { if (e.key === "Escape" && !panel.hidden) close(true); });
}
