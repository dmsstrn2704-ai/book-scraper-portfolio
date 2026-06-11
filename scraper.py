"""Book scraper for books.toscrape.com.

Fetches all paginated catalogue pages, parses each book listing into a typed
``Book`` record, normalises field values, and writes the complete dataset to a
CSV file.  All network and file I/O is wrapped in explicit ``try/except`` blocks.
No ``print`` statements are used; all output goes through the ``logging`` module.

Typical usage::

    python scraper.py
"""

# ---------------------------------------------------------------------------
# Standard library
# ---------------------------------------------------------------------------

import logging
import re
import sys
import time
from dataclasses import dataclass

# ---------------------------------------------------------------------------
# Third-party
# ---------------------------------------------------------------------------

import pandas as pd
import requests
from bs4 import BeautifulSoup, Tag

# ---------------------------------------------------------------------------
# Logging
# ---------------------------------------------------------------------------

logger = logging.getLogger(__name__)
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s %(levelname)s %(name)s: %(message)s",
)

# ---------------------------------------------------------------------------
# Constants
# ---------------------------------------------------------------------------

BASE_URL: str = "https://books.toscrape.com/catalogue/"
START_URL: str = "https://books.toscrape.com/catalogue/page-1.html"
OUTPUT_CSV_PATH: str = "books.csv"
MAX_RETRIES: int = 3
RATING_MAP: dict[str, int] = {
    "One": 1,
    "Two": 2,
    "Three": 3,
    "Four": 4,
    "Five": 5,
}

# ---------------------------------------------------------------------------
# Data model
# ---------------------------------------------------------------------------


@dataclass
class Book:
    """A single book record scraped from books.toscrape.com.

    Attributes:
        title: Raw title string extracted from the ``<h3><a>`` element.
        price: Normalised GBP price as a floating-point number, e.g. ``51.77``.
        rating: Integer star rating in the range 1–5 (inclusive).
        availability: ``True`` if the book is in stock, ``False`` otherwise.
    """

    title: str
    price: float
    rating: int
    availability: bool


# ---------------------------------------------------------------------------
# Stubs — implemented in later tasks
# ---------------------------------------------------------------------------


def parse_price(raw: str) -> float | None:
    """Strip currency symbols and parse a price string to a float.

    Args:
        raw: Raw price string from the page, e.g. ``"£51.77"``.

    Returns:
        The parsed price as a ``float``, or ``None`` if the string cannot be
        converted.
    """
    cleaned = re.sub(r"[^\d.]", "", raw)
    try:
        return float(cleaned)
    except ValueError:
        logger.error("Cannot parse price from raw string: %r", raw)
        return None


def parse_rating(raw: str) -> int | None:
    """Map a word-form rating label to its integer equivalent.

    Args:
        raw: Rating class name extracted from the HTML, e.g. ``"Three"``.

    Returns:
        An integer in the range 1–5, or ``None`` for unrecognised labels.
    """
    return RATING_MAP.get(raw.strip())


def parse_availability(raw: str) -> bool:
    """Normalise an availability string to a boolean.

    Args:
        raw: Availability text from the page, e.g. ``"In stock"``.

    Returns:
        ``True`` if ``"In stock"`` is a substring of *raw*, ``False`` otherwise.
    """
    return "In stock" in raw


def parse_book(article: Tag) -> Book | None:
    """Extract and normalise a single book record from an article element.

    Orchestrates calls to :func:`parse_price`, :func:`parse_rating`, and
    :func:`parse_availability` to build a complete :class:`Book` record.  If
    any required field is absent in the HTML or its parse helper returns
    ``None``, the missing field names are logged as a warning and ``None`` is
    returned so the caller can skip the record.

    Args:
        article: A ``<article class="product_pod">`` BeautifulSoup ``Tag``.

    Returns:
        A populated :class:`Book` instance, or ``None`` if any required field
        is absent or cannot be parsed.
    """
    missing: list[str] = []

    # --- title ---
    title: str | None = None
    try:
        h3_a = article.select_one("h3 a")
        if h3_a is not None:
            title = h3_a.get("title") or h3_a.get_text(strip=True) or None
    except Exception:
        pass
    if not title:
        missing.append("title")

    # --- price ---
    price: float | None = None
    try:
        price_tag = article.select_one("p.price_color")
        if price_tag is not None:
            price = parse_price(price_tag.get_text(strip=True))
    except Exception:
        pass
    if price is None:
        missing.append("price")

    # --- rating ---
    rating: int | None = None
    try:
        rating_tag = article.select_one("p.star-rating")
        if rating_tag is not None:
            classes: list[str] = rating_tag.get("class", [])
            # classes is e.g. ["star-rating", "Three"]
            raw_rating = classes[1] if len(classes) >= 2 else None
            if raw_rating is not None:
                rating = parse_rating(raw_rating)
    except Exception:
        pass
    if rating is None:
        missing.append("rating")

    # --- availability ---
    availability: bool | None = None
    try:
        avail_tag = article.select_one("p.availability")
        if avail_tag is not None:
            availability = parse_availability(avail_tag.get_text(strip=True))
    except Exception:
        pass
    if availability is None:
        missing.append("availability")

    if missing:
        logger.warning(
            "Skipping book record — missing or unparseable field(s): %s",
            ", ".join(missing),
        )
        return None

    return Book(
        title=title,  # type: ignore[arg-type]  # guarded by missing check
        price=price,  # type: ignore[arg-type]
        rating=rating,  # type: ignore[arg-type]
        availability=availability,  # type: ignore[arg-type]
    )


def fetch_page(
    url: str,
    session: requests.Session,
    retries: int = MAX_RETRIES,
) -> BeautifulSoup | None:
    """Fetch a single catalogue page with automatic retry logic.

    Args:
        url: The full URL of the page to fetch.
        session: An active :class:`requests.Session` to reuse connections.
        retries: Maximum number of attempts before giving up.

    Returns:
        A :class:`~bs4.BeautifulSoup` instance of the parsed HTML, or ``None``
        if all attempts fail.
    """
    for attempt in range(1, retries + 1):
        try:
            response = session.get(url, timeout=10)
            response.raise_for_status()
            return BeautifulSoup(response.text, "html.parser")
        except requests.HTTPError as exc:
            logger.warning(
                "HTTP error %s for %s (attempt %d/%d)",
                exc,
                url,
                attempt,
                retries,
            )
        except (requests.ConnectionError, requests.Timeout) as exc:
            logger.warning(
                "Network error for %s (attempt %d/%d): %s",
                url,
                attempt,
                retries,
                exc,
            )
        if attempt < retries:
            time.sleep(1)
    logger.error("Failed to fetch %s after %d retries", url, retries)
    return None


def get_next_url(soup: BeautifulSoup, base_url: str) -> str | None:
    """Extract the URL of the next catalogue page from a parsed page.

    Args:
        soup: Parsed HTML of the current catalogue page.
        base_url: Base URL prepended to the relative href, e.g.
            ``"https://books.toscrape.com/catalogue/"``.

    Returns:
        The absolute URL of the next page, or ``None`` when no next link exists.
    """
    next_li = soup.select_one("li.next a")
    if next_li is None:
        return None
    href = next_li.get("href", "")
    return base_url + href


def scrape_all(
    start_url: str,
    session: requests.Session,
) -> list[Book]:
    """Traverse all catalogue pages and collect every valid book record.

    Args:
        start_url: URL of the first catalogue page.
        session: An active :class:`requests.Session`.

    Returns:
        A list of :class:`Book` instances, one per successfully parsed listing.
    """
    books: list[Book] = []
    current_url: str | None = start_url
    while current_url:
        logger.info("Scraping page: %s", current_url)
        soup = fetch_page(current_url, session)
        if soup is None:
            break
        for article in soup.select("article.product_pod"):
            book = parse_book(article)
            if book:
                books.append(book)
        current_url = get_next_url(soup, BASE_URL)
    return books


def write_csv(books: list[Book], path: str) -> None:
    """Serialise a list of book records to a CSV file.

    Args:
        books: The book records to persist.
        path: Output file path (created or overwritten).

    Raises:
        SystemExit: With exit code ``1`` if the file cannot be written due to
            an ``OSError`` or ``PermissionError``.
    """
    df = pd.DataFrame([vars(b) for b in books])
    try:
        df.to_csv(path, index=False)
        logger.info("Wrote %d book records to %s", len(books), path)
    except (OSError, PermissionError) as exc:
        logger.error("Failed to write CSV to %s: %s", path, exc)
        sys.exit(1)


def main() -> None:
    """Entry point: run the full scrape pipeline and write output to CSV."""
    with requests.Session() as session:
        books = scrape_all(START_URL, session)
    logger.info("Scraped %d books in total.", len(books))
    write_csv(books, OUTPUT_CSV_PATH)


if __name__ == "__main__":
    main()
