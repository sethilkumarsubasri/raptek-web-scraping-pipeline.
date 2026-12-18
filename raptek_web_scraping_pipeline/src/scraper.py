"""Polite Books to Scrape ETL pipeline."""
from __future__ import annotations

import argparse
import csv
import json
import logging
import random
import re
import statistics
import time
from datetime import datetime, timezone
from pathlib import Path
from urllib.parse import urljoin, urlparse

import requests
from bs4 import BeautifulSoup

BASE_URL = "https://books.toscrape.com/"
RATING_MAP = {"One": 1, "Two": 2, "Three": 3, "Four": 4, "Five": 5}
HEADERS = {
    "User-Agent": "RaptekInternshipScraper/1.0 (+educational project; polite rate-limited crawler)",
    "Accept": "text/html,application/xhtml+xml",
    "Accept-Language": "en-US,en;q=0.9",
}

logging.basicConfig(level=logging.INFO, format="%(asctime)s | %(levelname)s | %(message)s")
log = logging.getLogger("raptek_scraper")


class ScraperError(RuntimeError):
    """Raised when a page cannot be fetched or parsed safely."""


class RateLimitedSession:
    """Requests session with a delay and exponential retry for transient failures."""

    def __init__(self, delay: float = 1.0, retries: int = 3, timeout: int = 20):
        self.delay = max(0.0, delay)
        self.retries = max(0, retries)
        self.timeout = timeout
        self.session = requests.Session()
        self.session.headers.update(HEADERS)
        self._last_request = 0.0

    def get(self, url: str) -> requests.Response:
        parsed = urlparse(url)
        if parsed.scheme != "https" or parsed.netloc != "books.toscrape.com":
            raise ScraperError(f"Blocked URL outside approved target: {url}")

        for attempt in range(self.retries + 1):
            wait = self.delay - (time.monotonic() - self._last_request)
            if wait > 0:
                time.sleep(wait)
            try:
                response = self.session.get(url, timeout=self.timeout)
                self._last_request = time.monotonic()
                if response.status_code == 429 or response.status_code >= 500:
                    if attempt < self.retries:
                        retry_after = response.headers.get("Retry-After")
                        pause = float(retry_after) if retry_after and retry_after.isdigit() else 2 ** attempt
                        log.warning("HTTP %s; retrying in %ss", response.status_code, pause)
                        time.sleep(pause + random.uniform(0, 0.25))
                        continue
                response.raise_for_status()
                return response
            except requests.RequestException as exc:
                if attempt >= self.retries:
                    raise ScraperError(f"Request failed after {self.retries + 1} attempts: {url}") from exc
                pause = 2 ** attempt + random.uniform(0, 0.25)
                log.warning("Request error; retrying in %.2fs: %s", pause, exc)
                time.sleep(pause)
        raise ScraperError(f"Unable to fetch {url}")


def parse_book_cards(html: str, page_url: str) -> list[dict]:
    """Convert one catalogue page's HTML into normalized book records."""
    soup = BeautifulSoup(html, "html.parser")
    records = []
    for card in soup.select("article.product_pod"):
        title_node = card.select_one("h3 a")
        price_node = card.select_one("p.price_color")
        stock_node = card.select_one("p.instock.availability")
        rating_node = card.select_one("p.star-rating")
        if not title_node or not price_node:
            log.warning("Skipping incomplete product card on %s", page_url)
            continue

        title = title_node.get("title") or title_node.get_text(" ", strip=True)
        price_text = price_node.get_text(" ", strip=True).replace("Â", "")
        match = re.search(r"[\d]+(?:\.\d{1,2})?", price_text.replace(",", ""))
        if not match:
            log.warning("Skipping book with unparseable price: %s", title)
            continue

        rating_class = next(
            (name for name in (rating_node.get("class", []) if rating_node else [])
             if name in RATING_MAP),
            None,
        )
        href = title_node.get("href", "")
        records.append({
            "title": title.strip(),
            "price_gbp": float(match.group()),
            "rating": RATING_MAP.get(rating_class),
            "availability": stock_node.get_text(" ", strip=True) if stock_node else "Unknown",
            "product_url": urljoin(page_url, href),
            "source_page": page_url,
        })
    return records


def scrape_catalogue(max_pages: int | None = None, delay: float = 1.0) -> list[dict]:
    client = RateLimitedSession(delay=delay)
    current_url = BASE_URL
    all_books: list[dict] = []
    visited: set[str] = set()
    page_count = 0

    while current_url and current_url not in visited:
        if max_pages is not None and page_count >= max_pages:
            break
        visited.add(current_url)
        log.info("Fetching catalogue page %d: %s", page_count + 1, current_url)
        response = client.get(current_url)
        page_books = parse_book_cards(response.text, current_url)
        all_books.extend(page_books)
        page_count += 1

        soup = BeautifulSoup(response.text, "html.parser")
        next_link = soup.select_one("li.next a")
        current_url = urljoin(current_url, next_link["href"]) if next_link and next_link.get("href") else ""

    log.info("Collected %d books from %d catalogue pages", len(all_books), page_count)
    return all_books


def write_outputs(records: list[dict], output_dir: Path) -> dict:
    output_dir.mkdir(parents=True, exist_ok=True)
    csv_path = output_dir / "books.csv"
    json_path = output_dir / "books.json"
    report_path = output_dir / "summary_report.json"

    fieldnames = ["title", "price_gbp", "rating", "availability", "product_url", "source_page"]
    with csv_path.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=fieldnames)
        writer.writeheader()
        writer.writerows(records)

    json_path.write_text(json.dumps(records, ensure_ascii=False, indent=2), encoding="utf-8")

    prices = [float(row["price_gbp"]) for row in records if row.get("price_gbp") is not None]
    ratings = [int(row["rating"]) for row in records if row.get("rating") is not None]
    in_stock = sum("in stock" in row.get("availability", "").lower() for row in records)
    report = {
        "generated_at_utc": datetime.now(timezone.utc).isoformat(),
        "total_books": len(records),
        "unique_titles": len({row["title"] for row in records}),
        "in_stock_count": in_stock,
        "out_or_unknown_stock_count": len(records) - in_stock,
        "average_price_gbp": round(statistics.mean(prices), 2) if prices else None,
        "minimum_price_gbp": round(min(prices), 2) if prices else None,
        "maximum_price_gbp": round(max(prices), 2) if prices else None,
        "average_rating": round(statistics.mean(ratings), 2) if ratings else None,
        "rating_counts": {str(n): ratings.count(n) for n in range(1, 6)},
    }
    report_path.write_text(json.dumps(report, indent=2), encoding="utf-8")
    return report


def main() -> None:
    parser = argparse.ArgumentParser(description="Scrape the Books to Scrape demo catalogue.")
    parser.add_argument("--max-pages", type=int, default=None, help="Limit pages (default: all pages).")
    parser.add_argument("--delay", type=float, default=1.0, help="Minimum seconds between requests.")
    parser.add_argument("--output-dir", type=Path, default=Path("data"))
    args = parser.parse_args()

    if args.max_pages is not None and args.max_pages < 1:
        parser.error("--max-pages must be at least 1")
    if args.delay < 0:
        parser.error("--delay cannot be negative")

    records = scrape_catalogue(max_pages=args.max_pages, delay=args.delay)
    report = write_outputs(records, args.output_dir)
    print(json.dumps(report, indent=2))


if __name__ == "__main__":
    main()
