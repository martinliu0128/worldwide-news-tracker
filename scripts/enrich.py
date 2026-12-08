"""Optional: write a detailed debrief for each story with Claude.

Runs only with `fetch_news.py --enrich` and a credential (ANTHROPIC_API_KEY, or
`ant auth login` locally). For each story it reads the article page, then asks
Claude for a structured debrief in its own words: a multi-paragraph account,
key points, background, and a checked location and category.
"""

from __future__ import annotations

import json
import sys
from concurrent.futures import ThreadPoolExecutor
from html.parser import HTMLParser

import anthropic

from fetch_news import CATEGORIES, http_get

MODEL = "claude-opus-5-5"
MAX_ARTICLE_CHARS = 12_000

SYSTEM = (
    "You write intelligence-style debriefs of news stories for a world news map. "
    "Work only from the article text and feed summary you are given; do not add facts from elsewhere. "
    "Write in your own words rather than copying sentences from the article. "
    "If the article text is missing or thin, keep the debrief short and say what is not yet known."
)

SCHEMA = {
    "type": "object",
    "properties": {
        "brief": {
            "type": "string",
            "description": "Three or four short paragraphs separated by blank lines: what happened, who is involved, "
                           "and what happens next.",
        },
        "key_points": {"type": "array", "items": {"type": "string"},
                       "description": "Three to five one-sentence facts from the story."},
        "background": {"type": "string", "description": "One paragraph of context from the article."},
        "place": {"type": "string", "description": "The most specific place where the story happens."},
        "country": {"type": "string"},
        "lat": {"type": "number"},
        "lon": {"type": "number"},
        "category": {"type": "string", "enum": CATEGORIES},
    },
    "required": ["brief", "key_points", "background", "place", "country", "lat", "lon", "category"],
    "additionalProperties": False,
}


class _Paragraphs(HTMLParser):
    """Collects the text of <p> elements, skipping scripts, navigation and footers."""

    SKIP = {"script", "style", "nav", "footer", "header", "aside", "form"}

    def __init__(self):
        super().__init__()
        self.depth_skip = 0
        self.in_p = False
        self.buf: list[str] = []
        self.paras: list[str] = []

    def handle_starttag(self, tag, attrs):
        if tag in self.SKIP:
            self.depth_skip += 1
        elif tag == "p" and not self.depth_skip:
            self.in_p, self.buf = True, []

    def handle_endtag(self, tag):
        if tag in self.SKIP and self.depth_skip:
            self.depth_skip -= 1
        elif tag == "p" and self.in_p:
            text = " ".join("".join(self.buf).split())
            if len(text) > 60:
                self.paras.append(text)
            self.in_p = False

    def handle_data(self, data):
        if self.in_p and not self.depth_skip:
            self.buf.append(data)


def article_text(url: str) -> str:
    try:
        page = http_get(url, timeout=15).decode("utf-8", "ignore")
    except Exception:
        return ""
    parser = _Paragraphs()
    parser.feed(page)
    return "\n\n".join(parser.paras)[:MAX_ARTICLE_CHARS]


def debrief(client: anthropic.Anthropic, story: dict) -> dict | None:
    body = article_text(story["url"])
    prompt = (
        f"Headline: {story['title']}\n"
        f"Source: {story['source']}\n"
        f"Published: {story['published']}\n"
        f"Feed summary: {story['summary']}\n"
        f"Our current guess at the location: {story['location']['name']}, {story['location']['country']}\n"
        f"Categories to choose from: {', '.join(CATEGORIES)}\n\n"
        f"<article>\n{body or '(article text unavailable)'}\n</article>"
    )
    response = client.beta.messages.create(
        model=MODEL,
        max_tokens=4000,
        betas=["server-side-fallback-2026-07-01"],
        fallbacks="default",
        output_config={"effort": "low", "format": {"type": "json_schema", "schema": SCHEMA}},
        system=SYSTEM,
        messages=[{"role": "user", "content": prompt}],
    )
    if response.stop_reason != "end_turn":
        print(f"  ! debrief skipped ({response.stop_reason}): {story['title']}", file=sys.stderr)
        return None
    text = next(b.text for b in response.content if b.type == "text")
    return json.loads(text)


def enrich_stories(stories: list[dict]) -> None:
    if not stories:
        return
    client = anthropic.Anthropic()
    print(f"  writing debriefs for {len(stories)} stories with {MODEL}")

    def run(story):
        try:
            return story, debrief(client, story)
        except anthropic.APIStatusError as exc:
            print(f"  ! API error {exc.status_code} for {story['title']}: {exc.message}", file=sys.stderr)
        except anthropic.APIConnectionError as exc:
            print(f"  ! connection error for {story['title']}: {exc}", file=sys.stderr)
        except (json.JSONDecodeError, StopIteration):
            print(f"  ! unreadable debrief for {story['title']}", file=sys.stderr)
        return story, None

    with ThreadPoolExecutor(max_workers=4) as pool:
        for story, result in pool.map(run, stories):
            if not result:
                continue
            story["debrief"] = {
                "brief": result["brief"],
                "key_points": result["key_points"],
                "background": result["background"],
                "model": MODEL,
            }
            if result["category"] in CATEGORIES:
                story["category"] = result["category"]
            lat, lon = result["lat"], result["lon"]
            if -90 <= lat <= 90 and -180 <= lon <= 180:
                story["location"] = {
                    "name": result["place"],
                    "country": result["country"],
                    "lat": round(lat, 3),
                    "lon": round(lon, 3),
                    "precision": "verified",
                }
