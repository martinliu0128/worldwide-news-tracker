"""Fetch today's world news from public RSS feeds and write map-ready JSON.

Usage:  python scripts/fetch_news.py            (stdlib only)
        ANTHROPIC_API_KEY=... python scripts/fetch_news.py --enrich
                                                (adds a detailed debrief per story)

Each run builds one daily edition: the stories of the last 24 hours, with
duplicates across outlets merged, ranked by importance, keeping the top
TOP_PER_FIELD in each field.

Outputs (relative to repo root):
  data/latest.json               the newest edition
  data/archive/YYYY-MM-DD.json   the edition built on that UTC date
  data/index.json                list of edition dates
"""

from __future__ import annotations

import argparse
import hashlib
import html
import json
import re
import sys
import urllib.request
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timedelta, timezone
from email.utils import parsedate_to_datetime
from pathlib import Path
from xml.etree import ElementTree as ET

sys.path.insert(0, str(Path(__file__).resolve().parent))
from gazetteer import PLACES, REGIONS  # noqa: E402

ROOT = Path(__file__).resolve().parent.parent
DATA = ROOT / "data"
ARCHIVE = DATA / "archive"
UA = "Mozilla/5.0 (compatible; worldwide-news-tracker/1.0)"
WINDOW_HOURS = 24
TOP_PER_FIELD = 10
DIGEST_PREFIXES = ("FirstFT", "Morning briefing", "Evening briefing", "The week in", "Week in review")

CATEGORIES = ["politics", "conflict", "economy", "technology", "society", "science", "environment"]

# (url, source name, category hint or None, region hint or None)
FEEDS = [
    ("https://feeds.bbci.co.uk/news/world/rss.xml", "BBC News", None, None),
    ("https://feeds.bbci.co.uk/news/world/africa/rss.xml", "BBC News", None, "africa"),
    ("https://feeds.bbci.co.uk/news/world/asia/rss.xml", "BBC News", None, "asia"),
    ("https://feeds.bbci.co.uk/news/world/europe/rss.xml", "BBC News", None, "europe"),
    ("https://feeds.bbci.co.uk/news/world/latin_america/rss.xml", "BBC News", None, "latin_america"),
    ("https://feeds.bbci.co.uk/news/world/middle_east/rss.xml", "BBC News", None, "middle_east"),
    ("https://feeds.bbci.co.uk/news/world/us_and_canada/rss.xml", "BBC News", None, "us_canada"),
    ("https://feeds.bbci.co.uk/news/business/rss.xml", "BBC News", "economy", "uk"),
    ("https://feeds.bbci.co.uk/news/technology/rss.xml", "BBC News", "technology", "uk"),
    ("https://feeds.bbci.co.uk/news/science_and_environment/rss.xml", "BBC News", "science", "uk"),
    ("https://feeds.bbci.co.uk/news/health/rss.xml", "BBC News", "science", "uk"),
    ("https://www.theguardian.com/world/rss", "The Guardian", None, None),
    ("https://www.theguardian.com/business/rss", "The Guardian", "economy", "uk"),
    ("https://www.theguardian.com/technology/rss", "The Guardian", "technology", "uk"),
    ("https://www.theguardian.com/environment/rss", "The Guardian", "environment", "uk"),
    ("https://www.theguardian.com/science/rss", "The Guardian", "science", "uk"),
    ("https://www.aljazeera.com/xml/rss/all.xml", "Al Jazeera", None, None),
    ("https://feeds.npr.org/1004/rss.xml", "NPR", None, None),
    ("https://www.france24.com/en/rss", "France 24", None, None),
    # Financial Times public RSS: headline and standfirst only, no login.
    ("https://www.ft.com/world?format=rss", "Financial Times", None, None),
    ("https://www.ft.com/global-economy?format=rss", "Financial Times", "economy", None),
    ("https://www.ft.com/technology?format=rss", "Financial Times", "technology", None),
    ("https://techcrunch.com/feed/", "TechCrunch", "technology", "silicon_valley"),
]

KEYWORDS = {
    "conflict": "war wars military troops missile missiles airstrike airstrikes air strike drone drones bomb bombing "
                "shelling ceasefire truce killed army soldiers rebels militants militant invasion frontline "
                "artillery hostage hostages insurgents weapons armed gunmen fighting offensive militia jihadist "
                "jihadists combat warship navy defence defense nuclear strikes",
    "economy": "economy economic market markets stocks shares inflation interest rate rates central bank gdp "
               "trade tariff tariffs bank banks oil prices recession jobs unemployment investors earnings "
               "profit profits company firms deal billion currency debt budget tax taxes wages exports",
    "technology": "ai artificial intelligence tech technology software app apps chip chips semiconductor cyber "
                  "hack hackers hacking data apple google microsoft meta openai nvidia anthropic robot robots "
                  "smartphone internet startup crypto bitcoin satellite online digital platform",
    "science": "science scientists study research space nasa health disease virus vaccine cancer hospital "
               "hospitals medical drug drugs outbreak doctors patients mpox ebola covid astronomers",
    "environment": "climate emissions flood floods flooding wildfire wildfires storm hurricane typhoon cyclone "
                   "earthquake drought heatwave pollution carbon environment environmental species wildlife "
                   "glacier volcano cop30 deforestation",
    "politics": "election elections vote votes voters president prime minister minister parliament government "
                "party opposition sanctions diplomat diplomatic summit talks policy law coalition senate "
                "lawmakers referendum campaign leader leaders impeachment",
    "society": "protest protests police crime school schools education migrants refugees women rights religion "
               "culture celebrity sport football film music family trial murder festival church court "
               "students children workers strike union",
}
KEYWORD_SETS = {cat: set(words.split()) for cat, words in KEYWORDS.items()}

NS = {
    "media": "http://search.yahoo.com/mrss/",
    "content": "http://purl.org/rss/1.0/modules/content/",
    "atom": "http://www.w3.org/2005/Atom",
    "dc": "http://purl.org/dc/elements/1.1/",
}


# ---------------------------------------------------------------- helpers

def http_get(url: str, timeout: int = 20) -> bytes:
    req = urllib.request.Request(url, headers={"User-Agent": UA, "Accept": "*/*"})
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        return resp.read()


def clean_text(raw: str | None) -> str:
    if not raw:
        return ""
    text = re.sub(r"<[^>]+>", " ", raw)
    text = html.unescape(text)
    text = re.sub(r"\s+", " ", text).strip()
    return re.sub(r"\s*Continue reading\W*$", "", text)  # Guardian feed boilerplate


def parse_date(raw: str | None) -> datetime | None:
    if not raw:
        return None
    raw = raw.strip()
    try:
        dt = parsedate_to_datetime(raw)
    except (TypeError, ValueError):
        try:
            dt = datetime.fromisoformat(raw.replace("Z", "+00:00"))
        except ValueError:
            return None
    if dt.tzinfo is None:
        dt = dt.replace(tzinfo=timezone.utc)
    return dt.astimezone(timezone.utc)


def upgrade_image(url: str) -> str:
    # BBC thumbnails are served at 240px; the same CDN path serves larger sizes.
    return re.sub(r"(ichef\.bbci\.co\.uk/[^/]+/[^/]+/)240/", r"\g<1>800/", url)


def find_image(item: ET.Element) -> str | None:
    best, best_w = None, -1
    for tag in ("media:content", "media:thumbnail"):
        for el in item.findall(tag, NS):
            url = el.get("url")
            if not url:
                continue
            if el.get("medium") not in (None, "image") and not re.search(r"\.(jpe?g|png|webp)", url, re.I):
                continue
            w = int(el.get("width") or 0)
            if w > best_w:
                best, best_w = url, w
    for el in item.findall("media:group/media:content", NS):
        url = el.get("url")
        w = int(el.get("width") or 0)
        if url and w > best_w:
            best, best_w = url, w
    if not best:
        enc = item.find("enclosure")
        if enc is not None and (enc.get("type") or "").startswith("image"):
            best = enc.get("url")
    if not best:
        body = (item.findtext("content:encoded", namespaces=NS) or "") + (item.findtext("description") or "")
        m = re.search(r'<img[^>]+src="([^"]+)"', body)
        if m:
            best = html.unescape(m.group(1))
    return upgrade_image(best) if best else None


def parse_feed(xml_bytes: bytes):
    root = ET.fromstring(xml_bytes)
    items = root.findall(".//item")
    if items:
        for it in items:
            yield {
                "title": clean_text(it.findtext("title")),
                "url": (it.findtext("link") or "").strip(),
                "summary": clean_text(it.findtext("description")),
                "published": parse_date(it.findtext("pubDate") or it.findtext("dc:date", namespaces=NS)),
                "image": find_image(it),
            }
        return
    for entry in root.findall("atom:entry", NS):
        link = entry.find("atom:link[@rel='alternate']", NS)
        if link is None:  # Elements without children are falsy, so no `or` here
            link = entry.find("atom:link", NS)
        yield {
            "title": clean_text(entry.findtext("atom:title", namespaces=NS)),
            "url": link.get("href") if link is not None else "",
            "summary": clean_text(entry.findtext("atom:summary", namespaces=NS)
                                  or entry.findtext("atom:content", namespaces=NS)),
            "published": parse_date(entry.findtext("atom:updated", namespaces=NS)
                                    or entry.findtext("atom:published", namespaces=NS)),
            "image": find_image(entry),
        }


# ---------------------------------------------------------------- classification

def tokens(text: str) -> list[str]:
    return re.findall(r"[a-z0-9]+", text.lower())


def classify(title: str, summary: str, hint: str | None) -> str:
    scores = {c: 0.0 for c in CATEGORIES}
    for weight, text in ((2.0, title), (1.0, summary)):
        toks = tokens(text)
        bigrams = {f"{a} {b}" for a, b in zip(toks, toks[1:])}
        for cat, words in KEYWORD_SETS.items():
            scores[cat] += weight * sum(1 for t in toks if t in words)
        # Two-word phrases that a single token would misread.
        if bigrams & {"prime minister", "white house"}:
            scores["politics"] += weight
        if bigrams & {"interest rates", "central bank", "stock market", "oil prices"}:
            scores["economy"] += weight
        if bigrams & {"artificial intelligence"}:
            scores["technology"] += weight
        if bigrams & {"climate change", "global warming"}:
            scores["environment"] += weight
    if hint:
        scores[hint] += 2.5
    best = max(scores, key=scores.get)
    if scores[best] == 0:
        return hint or "society"
    return best


# ---------------------------------------------------------------- geolocation

def _build_matchers():
    entries = []
    for place in PLACES:
        for name in place["names"]:
            entries.append((name, place))
    entries.sort(key=lambda e: -len(e[0]))  # longest first, so "Papua New Guinea" beats "Guinea"
    return [(re.compile(r"(?<![\w'])" + re.escape(name) + r"(?![\w-])"), place) for name, place in entries]


MATCHERS = _build_matchers()
ACTOR_COUNTRIES = {"United States", "United Kingdom"}  # often the actor, rarely the scene


def find_places(text: str):
    taken = [False] * len(text)
    found = []
    for rx, place in MATCHERS:
        for m in rx.finditer(text):
            if any(taken[m.start():m.end()]):
                continue
            for i in range(m.start(), m.end()):
                taken[i] = True
            found.append((m.start(), place))
    found.sort(key=lambda f: f[0])
    return [p for _, p in found]


def locate(title: str, summary: str, region: str | None):
    country_score: dict[str, float] = {}
    city_score: dict[str, float] = {}
    first_seen: dict[str, int] = {}
    places_by_name = {}
    order = 0
    for weight, text in ((3.0, title), (1.0, summary)):
        for place in find_places(text):
            c = place["country"]
            # A named city or strait says where it happened more than a country mention does.
            country_score[c] = country_score.get(c, 0) + weight * (1.3 if place["kind"] == "city" else 1.0)
            first_seen.setdefault(c, order)
            order += 1
            if place["kind"] == "city":
                city_score[place["name"]] = city_score.get(place["name"], 0) + weight
                places_by_name[place["name"]] = place
            else:
                places_by_name.setdefault("country:" + c, place)
    if not country_score:
        if region and region in REGIONS:
            name, lat, lon = REGIONS[region]
            return {"name": name, "country": name, "lat": lat, "lon": lon, "precision": "region"}
        return None

    def rank(c):
        bias = -0.5 if c in ACTOR_COUNTRIES and len(country_score) > 1 else 0
        return (country_score[c] + bias, -first_seen[c])

    country = max(country_score, key=rank)
    cities = [n for n in city_score if places_by_name[n]["country"] == country]
    if cities:
        place = places_by_name[max(cities, key=city_score.get)]
        precision = "city"
    else:
        place = places_by_name.get("country:" + country)
        if place is None:  # only a sub-national place matched; fall back to its point
            place = next(p for p in PLACES if p["country"] == country)
        precision = "country"
    return {
        "name": place["name"],
        "country": place["country"],
        "lat": place["lat"],
        "lon": place["lon"],
        "precision": precision,
    }


# ---------------------------------------------------------------- images

OG_RX = re.compile(
    r'<meta[^>]+(?:property|name)=["\'](?:og:image|twitter:image)["\'][^>]*content=["\']([^"\']+)["\']'
    r'|<meta[^>]+content=["\']([^"\']+)["\'][^>]*(?:property|name)=["\'](?:og:image|twitter:image)["\']',
    re.I,
)


def fetch_og_image(url: str) -> str | None:
    try:
        page = http_get(url, timeout=12)[:300_000].decode("utf-8", "ignore")
    except Exception:
        return None
    m = OG_RX.search(page)
    if not m:
        return None
    return html.unescape(m.group(1) or m.group(2))


# ---------------------------------------------------------------- pipeline

def story_id(url: str) -> str:
    return hashlib.sha1(url.encode()).hexdigest()[:10]


def feed_weight(source: str, hint: str | None, region: str | None) -> float:
    """How much a slot near the top of this feed says about importance."""
    if source == "TechCrunch":
        return 0.6   # trade press: important in tech, rarely world news
    if region:
        return 0.75  # regional desks run local stories near the top
    if hint:
        return 0.85  # section front pages
    return 1.0       # world front pages


def collect(now: datetime) -> list[dict]:
    """Every located story from the last WINDOW_HOURS, one entry per URL."""
    cutoff = now - timedelta(hours=WINDOW_HOURS)
    by_url: dict[str, dict] = {}
    by_title: dict[str, str] = {}

    def load(feed):
        url, source, hint, region = feed
        try:
            return feed, list(parse_feed(http_get(url)))
        except Exception as exc:  # a dead feed must not sink the run
            print(f"  ! {source} {url}: {exc}", file=sys.stderr)
            return feed, []

    with ThreadPoolExecutor(max_workers=8) as pool:
        results = list(pool.map(load, FEEDS))

    for (url, source, hint, region), items in results:
        kept = 0
        weight = feed_weight(source, hint, region)
        for i, it in enumerate(items):
            if not it["title"] or not it["url"] or not it["published"]:
                continue
            if it["title"].startswith(DIGEST_PREFIXES):  # multi-topic roundups, not one event
                continue
            if it["published"] < cutoff or it["published"] > now + timedelta(hours=1):
                continue
            clean_url = it["url"].split("?")[0] if "bbc." in it["url"] else it["url"]
            prominence = weight * (1 - i / max(1, len(items)))  # top of a front page = 1.0
            title_key = f"{source}|{' '.join(tokens(it['title']))}"
            if title_key in by_title:  # same headline under a second URL
                clean_url = by_title[title_key]
            if clean_url in by_url:  # the same article on several of one outlet's feeds
                seen = by_url[clean_url]
                seen["feed_hits"] += 1
                seen["prominence"] = max(seen["prominence"], prominence)
                seen["image"] = seen["image"] or it["image"]
                continue
            loc = locate(it["title"], it["summary"], region)
            if not loc:
                continue
            by_url[clean_url] = {
                "id": story_id(clean_url),
                "title": it["title"],
                "summary": it["summary"],
                "url": clean_url,
                "source": source,
                "published": it["published"].strftime("%Y-%m-%dT%H:%M:%SZ"),
                "category": classify(it["title"], it["summary"], hint),
                "image": it["image"],
                "location": loc,
                "feed_hits": 1,
                "prominence": prominence,
                "weight": weight,
            }
            by_title[title_key] = clean_url
            kept += 1
        print(f"  {source:<15} {kept:>3} kept / {len(items):>3} in {url}")
    return list(by_url.values())


# ---------------------------------------------------------------- ranking

STOP = set("""
about above after again against amid among around because been before being below between both
could does doing down during each every from further have having here into itself just more most
other over says said same should some such than that their them then there these they this those
through under until very what when where which while will with would year years week weeks today
live latest news report reports first people world government official officials
""".split())


def stems(text: str) -> set[str]:
    return {t[:6] for t in tokens(text) if len(t) >= 4 and t not in STOP}


def same_story(a: dict, b: dict) -> bool:
    """Two outlets' takes on one event: shared headline terms and the same country."""
    if a["source"] == b["source"]:
        return False
    if a["location"]["country"] != b["location"]["country"] and "region" not in (
            a["location"]["precision"], b["location"]["precision"]):
        return False
    full_a, full_b = a["_t"] | a["_s"], b["_t"] | b["_s"]
    both = len(full_a & full_b)
    headlines = len(a["_t"] & b["_t"])
    title_shared = len((a["_t"] & full_b) | (b["_t"] & full_a))
    return (headlines >= 2 and both >= 3) or (title_shared >= 3 and both >= 5)


def cluster(stories: list[dict]) -> list[list[dict]]:
    for s in stories:
        s["_t"], s["_s"] = stems(s["title"]), stems(s["summary"])
    parent = list(range(len(stories)))

    def find(i):
        while parent[i] != i:
            parent[i] = parent[parent[i]]
            i = parent[i]
        return i

    for i in range(len(stories)):
        for j in range(i + 1, len(stories)):
            if same_story(stories[i], stories[j]):
                parent[find(i)] = find(j)
    groups: dict[int, list[dict]] = {}
    for i, s in enumerate(stories):
        groups.setdefault(find(i), []).append(s)
    return list(groups.values())


def merge(group: list[dict], now: datetime) -> dict:
    """One entry per event, scored by how widely and how prominently it ran."""
    lead = max(group, key=lambda s: (s["weight"], bool(s["image"]), s["prominence"]))
    sources = {s["source"] for s in group}
    hits = sum(s["feed_hits"] for s in group)
    newest = max(s["published"] for s in group)
    hours_old = (now - datetime.fromisoformat(newest.replace("Z", "+00:00"))).total_seconds() / 3600
    score = (
        2.0 * (len(sources) - 1)                 # picked up by other outlets
        + 0.4 * (hits - 1)                       # run on several of an outlet's pages
        + 1.5 * max(s["prominence"] for s in group)
        + 0.5 * max(0.0, 1 - hours_old / WINDOW_HOURS)
    )

    votes: dict[str, int] = {}
    for s in group:
        votes[s["category"]] = votes.get(s["category"], 0) + 1
    category = max(votes, key=lambda c: (votes[c], c == lead["category"]))

    location = lead["location"]
    precise = [s["location"] for s in group
               if s["location"]["precision"] == "city" and s["location"]["country"] == location["country"]]
    if location["precision"] != "city" and precise:
        location = precise[0]

    seen = {lead["source"]}
    coverage = []
    for s in sorted(group, key=lambda s: -s["prominence"]):
        if s["source"] not in seen:
            seen.add(s["source"])
            coverage.append({"source": s["source"], "title": s["title"], "url": s["url"],
                             "summary": s["summary"], "published": s["published"]})

    return {
        "id": lead["id"],
        "title": lead["title"],
        "summary": lead["summary"] or next((s["summary"] for s in group if s["summary"]), ""),
        "url": lead["url"],
        "source": lead["source"],
        "published": min(s["published"] for s in group),
        "category": category,
        "image": lead["image"] or next((s["image"] for s in group if s["image"]), None),
        "location": location,
        "score": round(score, 3),
        "coverage": coverage,
    }


def select_top(events: list[dict], per_field: int) -> list[dict]:
    chosen = []
    for cat in CATEGORIES:
        ranked = sorted((e for e in events if e["category"] == cat), key=lambda e: -e["score"])
        for rank, e in enumerate(ranked[:per_field], 1):
            e["rank"] = rank
            chosen.append(e)
    return chosen


# ---------------------------------------------------------------- output

def read_json(path: Path, default):
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except (FileNotFoundError, json.JSONDecodeError):
        return default


def write_json(path: Path, data):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(data, ensure_ascii=False, indent=1), encoding="utf-8")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--enrich", action="store_true", help="add Claude-written debriefs (needs ANTHROPIC_API_KEY)")
    ap.add_argument("--max-enrich", type=int, default=len(CATEGORIES) * TOP_PER_FIELD,
                    help="cap on new debriefs per run")
    args = ap.parse_args()

    now = datetime.now(timezone.utc)
    stamp = now.strftime("%Y-%m-%dT%H:%M:%SZ")
    edition = now.strftime("%Y-%m-%d")
    print(f"Building the {edition} edition at {now:%H:%M}Z")

    stories = collect(now)
    events = [merge(g, now) for g in cluster(stories)]
    top = select_top(events, TOP_PER_FIELD)
    print(f"  {len(stories)} stories, {len(events)} distinct events, {len(top)} selected")

    missing = [s for s in top if not s["image"]]
    if missing:
        print(f"  looking up preview images for {len(missing)} stories")
        with ThreadPoolExecutor(max_workers=8) as pool:
            for story, img in zip(missing, pool.map(lambda s: fetch_og_image(s["url"]), missing)):
                story["image"] = img

    # A second run on the same day keeps the debriefs already written.
    previous = {s["id"]: s for s in read_json(ARCHIVE / f"{edition}.json", {"items": []})["items"]}
    for story in top:
        old = previous.get(story["id"], {})
        if "debrief" in old:
            story["debrief"] = old["debrief"]
            story["location"] = old.get("location", story["location"])

    if args.enrich:
        from enrich import enrich_stories  # optional dependency: anthropic
        pending = [s for s in top if "debrief" not in s]
        enrich_stories(pending[: args.max_enrich])

    top.sort(key=lambda s: -s["score"])
    payload = {"date": edition, "generated_at": stamp, "window_hours": WINDOW_HOURS,
               "per_field": TOP_PER_FIELD, "items": top}
    write_json(ARCHIVE / f"{edition}.json", payload)
    write_json(DATA / "latest.json", payload)
    dates = sorted({p.stem for p in ARCHIVE.glob("*.json")}, reverse=True)
    write_json(DATA / "index.json", {"dates": dates})

    counts = {c: sum(1 for s in top if s["category"] == c) for c in CATEGORIES}
    print(f"Wrote {len(top)} stories to data/latest.json: {counts}")


if __name__ == "__main__":
    main()
