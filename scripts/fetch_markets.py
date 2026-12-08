"""Daily capital-market snapshot for the Markets menu.

Usage:  python scripts/fetch_markets.py     (stdlib only, no API keys)

Writes data/markets.json. Every figure records its source and the date it
refers to, so the page can say exactly how fresh it is. Each item tries its
sources in order and falls back when one fails; a figure no source returns
is written as unavailable instead of stopping the run.
"""

from __future__ import annotations

import csv
import io
import json
import sys
import urllib.request
from datetime import datetime, timedelta, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "data" / "markets.json"
UA = "Mozilla/5.0 (compatible; worldwide-news-tracker/1.0)"


def get(url: str, attempts: int = 2) -> str:
    req = urllib.request.Request(url, headers={"User-Agent": UA, "Accept": "*/*"})
    for attempt in range(attempts):
        try:
            with urllib.request.urlopen(req, timeout=40) as resp:
                return resp.read().decode("utf-8", "ignore")
        except Exception:
            if attempt == attempts - 1:
                raise
    raise RuntimeError("unreachable")


# ---------------------------------------------------------------- sources
# Each returns (latest value, previous value, as-of date "YYYY-MM-DD").

def fred_obs(series: str, days: int):
    """Recent observations of a St. Louis Fed FRED series via its public CSV (no key).
    Asking only for recent dates keeps the download small; full histories time out."""
    start = (datetime.now(timezone.utc) - timedelta(days=days)).strftime("%Y-%m-%d")
    text = get(f"https://fred.stlouisfed.org/graph/fredgraph.csv?id={series}&cosd={start}")
    rows = list(csv.reader(io.StringIO(text)))[1:]
    return [(d, float(v)) for d, v in rows if v not in ("", ".")]


def fred(series: str):
    obs = fred_obs(series, 45)
    (d1, v1), (_, v0) = obs[-1], obs[-2]
    return v1, v0, d1


def fred_yoy(series: str):
    """Year-on-year % change of a monthly index (e.g. CPI)."""
    obs = fred_obs(series, 460)
    yoy = lambda i: (obs[i][1] / obs[i - 12][1] - 1) * 100  # noqa: E731
    return yoy(-1), yoy(-2), obs[-1][0]


def nyfed_effr():
    """Effective federal funds rate from the New York Fed's markets API (no key)."""
    rates = json.loads(get("https://markets.newyorkfed.org/api/rates/unsecured/effr/last/2.json"))["refRates"]
    rates.sort(key=lambda r: r["effectiveDate"])
    return rates[-1]["percentRate"], rates[-2]["percentRate"], rates[-1]["effectiveDate"]


def treasury_10y():
    """10-year par yield from the US Treasury's daily yield-curve file (no key)."""
    year = datetime.now(timezone.utc).year
    text = get("https://home.treasury.gov/resource-center/data-chart-center/interest-rates/"
               f"daily-treasury-rates.csv/{year}/all?type=daily_treasury_yield_curve"
               f"&field_tdr_date_value={year}&page&_format=csv")
    rows = list(csv.DictReader(io.StringIO(text)))
    rows.sort(key=lambda r: datetime.strptime(r["Date"], "%m/%d/%Y"))
    last, prev = rows[-1], rows[-2]
    as_of = datetime.strptime(last["Date"], "%m/%d/%Y").strftime("%Y-%m-%d")
    return float(last["10 Yr"]), float(prev["10 Yr"]), as_of


def bls_cpi_yoy():
    """Headline CPI-U inflation, year on year, from the BLS public API (no key)."""
    data = json.loads(get("https://api.bls.gov/publicAPI/v1/timeseries/data/CUUR0000SA0"))
    obs = {}
    for d in data["Results"]["series"][0]["data"]:
        if not d["period"].startswith("M") or d["period"] == "M13":
            continue
        try:
            obs[(int(d["year"]), int(d["period"][1:]))] = float(d["value"])
        except ValueError:  # BLS marks months it did not publish with "-"
            continue
    # Months whose year-earlier value is also known, newest first.
    usable = sorted((k for k in obs if (k[0] - 1, k[1]) in obs), reverse=True)

    def yoy(k):
        return (obs[k] / obs[(k[0] - 1, k[1])] - 1) * 100

    (y, m), prev = usable[0], usable[1]
    return yoy((y, m)), yoy(prev), f"{y}-{m:02d}"


def yahoo(symbol: str):
    """Daily closes from Yahoo Finance's chart endpoint (unofficial, no key)."""
    data = json.loads(get(f"https://query1.finance.yahoo.com/v8/finance/chart/{symbol}?range=10d&interval=1d"))
    res = data["chart"]["result"][0]
    closes = res["indicators"]["quote"][0]["close"]
    pts = [(t, c) for t, c in zip(res["timestamp"], closes) if c is not None]
    (t1, v1), (_, v0) = pts[-1], pts[-2]
    return v1, v0, datetime.fromtimestamp(t1, timezone.utc).strftime("%Y-%m-%d")


def frankfurter(to: str):
    """ECB reference rates via the Frankfurter API: units of `to` per 1 USD."""
    start = (datetime.now(timezone.utc) - timedelta(days=10)).strftime("%Y-%m-%d")
    data = json.loads(get(f"https://api.frankfurter.app/{start}..?from=USD&to={to}"))
    days = sorted(data["rates"])
    return data["rates"][days[-1]][to], data["rates"][days[-2]][to], days[-1]


def coingecko(coin: str):
    data = json.loads(get(f"https://api.coingecko.com/api/v3/simple/price?ids={coin}&vs_currencies=usd&include_24hr_change=true"))
    price, pct = data[coin]["usd"], data[coin]["usd_24h_change"]
    return price, price / (1 + pct / 100), datetime.now(timezone.utc).strftime("%Y-%m-%d")


# ---------------------------------------------------------------- what we show

# kind: "price" shows % change; "rate" shows the change in percentage points.
ITEMS = [
    ("usd_cny", "Currencies", "USD to CNY", "price", 4, "¥ per $1",
     [("ECB via Frankfurter", lambda: frankfurter("CNY")), ("Yahoo Finance", lambda: yahoo("CNY=X"))]),
    ("usd_eur", "Currencies", "USD to EUR", "price", 4, "€ per $1",
     [("ECB via Frankfurter", lambda: frankfurter("EUR")), ("Yahoo Finance", lambda: yahoo("EUR=X"))]),
    ("fed_funds", "Rates & inflation", "US federal funds rate", "rate", 2, "% effective",
     [("New York Fed", nyfed_effr), ("FRED, DFF", lambda: fred("DFF"))]),
    ("ust_10y", "Rates & inflation", "US 10-year Treasury yield", "rate", 2, "%",
     [("US Treasury", treasury_10y), ("FRED, DGS10", lambda: fred("DGS10")), ("Yahoo Finance", lambda: yahoo("%5ETNX"))]),
    ("us_cpi", "Rates & inflation", "US inflation (CPI)", "rate", 1, "% year on year",
     [("US Bureau of Labor Statistics", bls_cpi_yoy), ("FRED, CPIAUCSL", lambda: fred_yoy("CPIAUCSL"))]),
    ("sp500", "Equities", "S&P 500", "price", 2, "index",
     [("Yahoo Finance", lambda: yahoo("%5EGSPC")), ("FRED, SP500", lambda: fred("SP500"))]),
    ("wti", "Commodities", "Crude oil, WTI", "price", 2, "$ per barrel",
     [("Yahoo Finance", lambda: yahoo("CL%3DF")), ("FRED, DCOILWTICO", lambda: fred("DCOILWTICO"))]),
    ("brent", "Commodities", "Crude oil, Brent", "price", 2, "$ per barrel",
     [("Yahoo Finance", lambda: yahoo("BZ%3DF")), ("FRED, DCOILBRENTEU", lambda: fred("DCOILBRENTEU"))]),
    ("gold", "Commodities", "Gold", "price", 2, "$ per troy ounce",
     [("Yahoo Finance, COMEX", lambda: yahoo("GC%3DF")), ("CoinGecko, PAX Gold", lambda: coingecko("pax-gold"))]),
    ("btc", "Crypto", "Bitcoin", "price", 2, "$",
     [("Yahoo Finance", lambda: yahoo("BTC-USD")), ("CoinGecko", lambda: coingecko("bitcoin")),
      ("FRED, CBBTCUSD", lambda: fred("CBBTCUSD"))]),
]


def main():
    now = datetime.now(timezone.utc)
    items = []
    for key, group, label, kind, decimals, unit, sources in ITEMS:
        entry = {"key": key, "group": group, "label": label, "kind": kind, "decimals": decimals, "unit": unit}
        for source, fetch in sources:
            try:
                value, previous, as_of = fetch()
            except Exception as exc:  # try the next source
                print(f"  ! {label} from {source}: {exc}", file=sys.stderr)
                continue
            change = value - previous
            entry.update({
                "value": round(value, 6),
                "change": round(change, 6),
                "change_pct": round(change / previous * 100, 4) if previous else None,
                "as_of": as_of,
                "source": source,
            })
            break
        else:
            entry["value"] = None
        items.append(entry)
        shown = "unavailable" if entry["value"] is None else f"{entry['value']:,.{decimals}f} ({entry['source']}, {entry['as_of']})"
        print(f"  {label:<28} {shown}")

    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(json.dumps({"generated_at": now.strftime("%Y-%m-%dT%H:%M:%SZ"), "items": items},
                              ensure_ascii=False, indent=1), encoding="utf-8")
    missing = sum(1 for i in items if i["value"] is None)
    print(f"Wrote {len(items) - missing} of {len(items)} market figures to data/markets.json")


if __name__ == "__main__":
    main()
