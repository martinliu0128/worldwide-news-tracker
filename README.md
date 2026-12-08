# worldwide-news-tracker

Today's most important world news, plotted on a satellite map. Choose a field
(politics, war & conflict, economy, technology, society, science & health,
environment) to plot its 20 most important reports. Hover a point for the
summary and picture; click it for the full debrief.

## How it works

- `scripts/fetch_news.py` reads public RSS feeds (BBC News, The Guardian,
  Al Jazeera, NPR, France 24, Financial Times, TechCrunch) and builds one
  **daily edition**:
  1. collects every story from the last 24 hours and works out where it
     happens from the place names in it;
  2. merges the same event reported by different outlets;
  3. ranks events by how many outlets carried them, how near the top of each
     front page they ran, and how recent they are;
  4. keeps the **top 20 in each field** (`TOP_PER_FIELD`).
- It writes `data/latest.json` (the newest edition), `data/archive/YYYY-MM-DD.json`
  (one per day) and `data/index.json` (the list of days).
- `index.html` is the map, on NASA Blue Marble satellite imagery (public domain,
  via NASA GIBS). `article.html?id=…&d=…` is the debrief for one report, with
  the other outlets that carried it.
- `scripts/fetch_markets.py` writes `data/markets.json`, the daily snapshot
  behind the **Markets** menu: USD to CNY and EUR (ECB via Frankfurter), the
  US federal funds rate (New York Fed), the 10-year Treasury yield
  (US Treasury), US CPI inflation (BLS), the S&P 500, WTI and Brent crude,
  gold and Bitcoin (Yahoo Finance). Each figure falls back to a second source
  (FRED, CoinGecko) when the first fails. No API keys needed.
- `.github/workflows/update-news.yml` builds the edition and the market
  snapshot **once a day at 06:00 UTC** and commits them. You can also run it by
  hand from the Actions tab.

The site is static: no server, no build step.

## Run it locally

```powershell
python scripts/fetch_news.py
```

```powershell
python scripts/fetch_markets.py
```

```powershell
python -m http.server 8765
```

Then open http://localhost:8765.

## Publish with GitHub Pages

1. Push this folder to GitHub.
2. In the repository, go to Settings → Pages and set the source to
   "Deploy from a branch", branch `main`, folder `/ (root)`.
3. In Settings → Actions → General, set "Workflow permissions" to
   "Read and write permissions" so the daily job can commit the new data.

## Detailed debriefs (optional)

Without extra setup, a debrief shows the publisher's summary and links to the
full story. To have Claude write a longer debrief (several paragraphs, key
points and background) for each report and double-check its location, add a
repository secret named `ANTHROPIC_API_KEY` (Settings → Secrets and variables →
Actions). The daily job then runs `fetch_news.py --enrich`, which writes up to
140 debriefs per edition (20 per field) with `claude-opus-5-5`.

To try it locally, sign in with `ant auth login` (or set `ANTHROPIC_API_KEY`),
then:

```powershell
pip install -r requirements.txt
```

```powershell
python scripts/fetch_news.py --enrich
```

## Adding sources or places

- Feeds live in the `FEEDS` list at the top of `scripts/fetch_news.py`.
- Place names and coordinates live in `scripts/gazetteer.py`. Add a line there
  when stories about a place keep landing at the wrong point.
