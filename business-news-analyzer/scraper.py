import csv
import json
import os
import re
import time
import xml.etree.ElementTree as ET
from urllib.parse import urljoin, urlparse

import requests
from bs4 import BeautifulSoup
from transformers import pipeline

LIMIT = 30
OUT = os.getenv("OUTPUT_DIR", "output")
MODEL = "ProsusAI/finbert"

SOURCES = [
    {"name": "tribune.com.pk",
     "feed": "https://tribune.com.pk/feed/business",
     "page": "https://tribune.com.pk/business"},
    {"name": "profit.pakistantoday.com.pk",
     "feed": "https://profit.pakistantoday.com.pk/feed/",
     "page": "https://profit.pakistantoday.com.pk"},
]

HEADERS = {
    "User-Agent": "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 "
                  "(KHTML, like Gecko) Chrome/124.0 Safari/537.36",
    "Accept-Language": "en-US,en;q=0.9",
}


def clean(text):
    return re.sub(r"\s+", " ", text or "").strip()


def get(url):
    r = requests.get(url, headers=HEADERS, timeout=25)
    r.raise_for_status()
    return r


def from_feed(src):
    items = []
    root = ET.fromstring(get(src["feed"]).content)
    for it in root.iter("item"):
        title = clean(it.findtext("title"))
        link = clean(it.findtext("link"))
        desc = BeautifulSoup(it.findtext("description") or "", "html.parser").get_text(" ")
        if title and link:
            items.append({"title": title, "url": link,
                          "source": src["name"], "description": clean(desc)})
    return items


def get_description(url):
    try:
        soup = BeautifulSoup(get(url).text, "html.parser")
        meta = soup.find("meta", attrs={"name": "description"}) or \
            soup.find("meta", attrs={"property": "og:description"})
        if meta and meta.get("content"):
            return clean(meta["content"])
        p = soup.find("p")
        return clean(p.get_text(" ", strip=True)) if p else ""
    except requests.RequestException:
        return ""


def from_html(src):
    soup = BeautifulSoup(get(src["page"]).text, "html.parser")
    base = urlparse(src["page"]).netloc.replace("www.", "")
    items, seen = [], set()
    for tag in soup.select("h1 a, h2 a, h3 a, h4 a, article a"):
        title = clean(tag.get_text(" ", strip=True))
        href = tag.get("href")
        if not title or not href or len(title) < 18:
            continue
        full = urljoin(src["page"], href)
        if urlparse(full).netloc.replace("www.", "") != base or full in seen:
            continue
        if full.rstrip("/") == src["page"].rstrip("/"):
            continue
        seen.add(full)
        items.append({"title": title, "url": full,
                      "source": src["name"], "description": ""})
    return items


def collect_source(src):
    try:
        items = from_feed(src)
        if items:
            print(f"[{src['name']}] RSS feed OK: {len(items)} items")
            return items
    except Exception as exc:
        print(f"[{src['name']}] RSS failed ({exc}); trying HTML...")
    try:
        items = from_html(src)
        print(f"[{src['name']}] HTML OK: {len(items)} items")
        return items
    except Exception as exc:
        print(f"[{src['name']}] HTML failed: {exc}")
        return []


def main():
    per_source = [collect_source(s) for s in SOURCES]

    # round-robin so both websites are represented, no duplicate titles
    articles, seen = [], set()
    idx = 0
    while len(articles) < LIMIT and any(idx < len(l) for l in per_source):
        for lst in per_source:
            if idx < len(lst) and len(articles) < LIMIT:
                key = lst[idx]["title"].lower()
                if key not in seen:
                    seen.add(key)
                    articles.append(lst[idx])
        idx += 1

    if not articles:
        raise SystemExit("Koi news collect nahi hui. Internet/website access check karein.")

    for a in articles:
        if not a["description"]:
            a["description"] = get_description(a["url"])
            time.sleep(0.5)

    print(f"Collected {len(articles)} news items.")

    classifier = pipeline("text-classification", model=MODEL,
                          truncation=True, max_length=512)
    texts = [(a["title"] + ". " + a["description"]).strip() for a in articles]
    preds = classifier(texts, batch_size=4)

    counts = {"POSITIVE": 0, "NEGATIVE": 0, "NEUTRAL": 0}
    rows = []
    for a, p in zip(articles, preds):
        label = p["label"].upper()
        counts[label] = counts.get(label, 0) + 1
        rows.append({**a, "sentiment": label, "confidence": round(float(p["score"]), 4)})

    pos, neg, neu = counts["POSITIVE"], counts["NEGATIVE"], counts["NEUTRAL"]
    if pos > neg:
        outlook, why = "POSITIVE NEWS SENTIMENT", "Positive items negative se zyada hain (business/stock market ke liye favourable)."
    elif neg > pos:
        outlook, why = "NEGATIVE NEWS SENTIMENT", "Negative items positive se zyada hain (business/stock market ke liye unfavourable)."
    else:
        outlook, why = "MIXED / NEUTRAL NEWS SENTIMENT", "Positive aur negative barabar hain."

    summary = {
        "total_news": len(rows), "positive": pos, "negative": neg, "neutral": neu,
        "overall_sentiment": outlook, "interpretation": why,
        "note": "News sentiment is not a reliable standalone trading signal.",
    }

    os.makedirs(OUT, exist_ok=True)
    with open(os.path.join(OUT, "news_results.csv"), "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=rows[0].keys())
        w.writeheader()
        w.writerows(rows)
    with open(os.path.join(OUT, "summary.json"), "w", encoding="utf-8") as f:
        json.dump(summary, f, indent=2, ensure_ascii=False)

    print(json.dumps(summary, indent=2))
    print(f"Saved {OUT}/news_results.csv and {OUT}/summary.json")


if __name__ == "__main__":
    main()
