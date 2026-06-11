# Design Document: Book Scraper Portfolio

## Overview

The Book Scraper Portfolio is a two-module Python application connected by a single CSV file.
`scraper.py` crawls [books.toscrape.com](http://books.toscrape.com), normalises the extracted
data, and writes it to `books.csv`. `dashboard.py` loads that file at startup and presents an
interactive Streamlit UI where users filter books by star rating and price range.

The modules share **no runtime state and no imports of each other**. `books.csv` is the only
contract between them. This design keeps each module independently runnable, testable, and
replaceable.

---

## Architecture

```
┌─────────────────────────────────────────────────────────┐
│                     scraper.py                          │
│                                                         │
│  fetch_page()  ──►  parse_book()  ──►  write_csv()      │
│       │                  │                  │           │
│  pagination loop    normalise fields    pandas.to_csv   │
└──────────────────────────┬──────────────────────────────┘
                           │  writes
                           ▼
                       books.csv
                  (title, price, rating, availability)
                           │
                           │  reads
┌──────────────────────────┴──────────────────────────────┐
│                    dashboard.py                         │
│                                                         │
│  load_data()  ──►  apply_filters()  ──►  render_ui()    │
│       │                  │                  │           │
│  pandas.read_csv    conjunctive filter   st.dataframe  │
└─────────────────────────────────────────────────────────┘
```

### Data Flow

1. User runs `python scraper.py`.
2. `scraper.py` fetches paginated catalogue pages one at a time, following each "next" link.
3. For each page, every book article element is parsed into a typed `Book` record.
4. After all pages are exhausted, all valid `Book` records are written to `books.csv`.
5. User runs `streamlit run dashboard.py`.
6. `dashboard.py` reads `books.csv` once on startup via `pandas.read_csv`.
7. User interacts with rating multi-select and price slider; Streamlit re-runs the script on
   every interaction, applying filters to the in-memory DataFrame and re-rendering the table
   and metric.

---

## Components and Interfaces

### `scraper.py` — Public Functions

| Function | Signature | Responsibility |
|---|---|---|
| `fetch_page` | `(url: str, session: requests.Session, retries: int = 3) -> BeautifulSoup \| None` | GET a single URL with retry logic; returns parsed HTML or `None` on terminal failure |
| `get_next_url` | `(soup: BeautifulSoup, base_url: str) -> str \| None` | Extract the "next" page URL from a catalogue page; returns `None` when absent |
| `parse_price` | `(raw: str) -> float \| None` | Strip `£` and whitespace, cast to `float`; returns `None` on parse failure |
| `parse_rating` | `(raw: str) -> int \| None` | Map word label to integer (One→1 … Five→5); returns `None` for unknown labels |
| `parse_availability` | `(raw: str) -> bool` | Return `True` iff the string contains `"In stock"` |
| `parse_book` | `(article: Tag) -> Book \| None` | Orchestrate field extraction; returns `None` if any required field is missing/invalid |
| `scrape_all` | `(start_url: str, session: requests.Session) -> list[Book]` | Pagination loop; collect and return all valid `Book` records |
| `write_csv` | `(books: list[Book], path: str) -> None` | Serialise records to CSV via pandas; raises `SystemExit` on write failure |
| `main` | `() -> None` | Entry point: create session, call `scrape_all`, call `write_csv`, log summary |

### `dashboard.py` — Public Functions

| Function | Signature | Responsibility |
|---|---|---|
| `load_data` | `(path: str) -> pd.DataFrame` | Read CSV; raises `FileNotFoundError` on missing file; returns empty `DataFrame` for empty CSV |
| `apply_rating_filter` | `(df: pd.DataFrame, ratings: list[int]) -> pd.DataFrame` | Return rows where `rating` is in `ratings`; return `df` unchanged if `ratings` is empty |
| `apply_price_filter` | `(df: pd.DataFrame, min_price: float, max_price: float) -> pd.DataFrame` | Return rows where `min_price <= price <= max_price` (inclusive) |
| `apply_filters` | `(df: pd.DataFrame, ratings: list[int], min_price: float, max_price: float) -> pd.DataFrame` | Compose `apply_rating_filter` then `apply_price_filter` conjunctively |
| `format_display_df` | `(df: pd.DataFrame) -> pd.DataFrame` | Return display copy: price as `"£XX.XX"`, availability as `"In stock"`/`"Out of stock"` |
| `render_sidebar` | `(df: pd.DataFrame) -> tuple[list[int], float, float]` | Render sidebar widgets; return selected ratings and price bounds |
| `main` | `() -> None` | Streamlit entry point: load data, render sidebar, apply filters, render table and metric |

---

## Data Models

### `Book` — typed record (dataclass)

```python
from dataclasses import dataclass

@dataclass
class Book:
    title: str          # Raw title string from <h3><a> element
    price: float        # Normalised GBP price, e.g. 51.77
    rating: int         # Integer 1–5
    availability: bool  # True = In stock
```

### CSV Schema

The CSV written by `scraper.py` and consumed by `dashboard.py`:

| Column | Type in CSV | Python type after load | Notes |
|---|---|---|---|
| `title` | string | `str` | Unquoted if no commas; pandas handles quoting |
| `price` | decimal | `float` | Two decimal places, no currency symbol |
| `rating` | integer | `int` | 1–5 |
| `availability` | `True`/`False` | `bool` | pandas reads these as Python bools |

Header row: `title,price,rating,availability`

### Constants

**`scraper.py`**
```python
BASE_URL: str = "https://books.toscrape.com/catalogue/"
START_URL: str = "https://books.toscrape.com/catalogue/page-1.html"
OUTPUT_CSV_PATH: str = "books.csv"
MAX_RETRIES: int = 3
RATING_MAP: dict[str, int] = {
    "One": 1, "Two": 2, "Three": 3, "Four": 4, "Five": 5
}
```

**`dashboard.py`**
```python
CSV_PATH: str = "books.csv"
RATING_OPTIONS: list[int] = [1, 2, 3, 4, 5]
PRICE_MIN_BOUND: float = 0.0
```

---

## `scraper.py` Detailed Design

### Pagination Loop

`scrape_all` starts at `START_URL` and advances by calling `get_next_url` on each parsed page.
The loop terminates when `get_next_url` returns `None` (no `<li class="next">` element found).

```
current_url = START_URL
while current_url:
    soup = fetch_page(current_url, session)
    if soup is None:
        break
    for article in soup.select("article.product_pod"):
        book = parse_book(article)
        if book:
            books.append(book)
    current_url = get_next_url(soup, BASE_URL)
```

### Retry Logic

`fetch_page` wraps each `session.get` in a `try/except` block. On `requests.HTTPError` (4xx/5xx)
or `requests.ConnectionError`/`requests.Timeout`, it increments a retry counter and sleeps
briefly before retrying. After `MAX_RETRIES` consecutive failures it logs an error and returns
`None`.

```
for attempt in range(1, MAX_RETRIES + 1):
    try:
        response = session.get(url, timeout=10)
        response.raise_for_status()
        return BeautifulSoup(response.text, "html.parser")
    except requests.HTTPError as exc:
        logger.warning("HTTP error %s for %s (attempt %d/%d)", exc, url, attempt, MAX_RETRIES)
    except (requests.ConnectionError, requests.Timeout) as exc:
        logger.warning("Network error for %s (attempt %d/%d): %s", url, attempt, MAX_RETRIES, exc)
logger.error("Failed to fetch %s after %d retries", url, MAX_RETRIES)
return None
```

### Parse Functions

- **`parse_price`**: `re.sub(r"[^\d.]", "", raw)` then `float(...)`, wrapped in `try/except ValueError`.
- **`parse_rating`**: `RATING_MAP.get(raw.strip())` — returns `None` for unknown labels.
- **`parse_availability`**: `"In stock" in raw` — simple substring check, case-sensitive.
- **`parse_book`**: Calls all three parse functions. If any returns `None`, logs a warning
  identifying which field(s) are missing and returns `None` to the caller, which skips the record.

### CSV Write

`write_csv` converts `list[Book]` to a `pd.DataFrame` then calls `df.to_csv(path, index=False)`,
wrapped in `try/except (OSError, PermissionError)`. On failure it logs the error and calls
`sys.exit(1)`.

---

## `dashboard.py` Detailed Design

### Data Loading

`load_data` calls `pd.read_csv(path)` inside a `try/except FileNotFoundError`. If the file does
not exist, it re-raises, letting `main` catch it and render `st.error(...)`. After loading, the
function returns the raw `DataFrame` with columns cast to their correct types:
`price` → `float`, `rating` → `int`, `availability` → `bool`.

### Filter Widgets (Sidebar)

`render_sidebar` renders two controls:

1. **Multi-select** (`st.multiselect`): options `[1, 2, 3, 4, 5]`, default empty list (no filter).
2. **Range slider** (`st.slider`): `min_value=PRICE_MIN_BOUND`, `max_value=float(df["price"].max())`,
   default `(PRICE_MIN_BOUND, df["price"].max())` to initialise to the full dataset range.

Both widgets return their current values directly; Streamlit's reactive execution model ensures
the page re-renders on every change without an explicit reload.

### Filter Logic (pandas)

```python
def apply_rating_filter(df: pd.DataFrame, ratings: list[int]) -> pd.DataFrame:
    if not ratings:
        return df
    return df[df["rating"].isin(ratings)]

def apply_price_filter(
    df: pd.DataFrame, min_price: float, max_price: float
) -> pd.DataFrame:
    return df[(df["price"] >= min_price) & (df["price"] <= max_price)]

def apply_filters(
    df: pd.DataFrame,
    ratings: list[int],
    min_price: float,
    max_price: float,
) -> pd.DataFrame:
    df = apply_rating_filter(df, ratings)
    df = apply_price_filter(df, min_price, max_price)
    return df
```

No manual Python loops — all filtering uses vectorised pandas boolean indexing.

### Display

`format_display_df` creates a display copy of the filtered DataFrame:
- `price` → formatted as `f"£{price:.2f}"`
- `availability` → `"In stock"` if `True`, `"Out of stock"` if `False`

`main` calls `st.dataframe(format_display_df(filtered_df))` and
`st.metric("Books shown", len(filtered_df))`.

### Error and Empty States

| Condition | Handling |
|---|---|
| `books.csv` not found | `st.error("books.csv not found. Run scraper.py first.")` |
| `books.csv` empty (zero rows) | `st.info("No book records found. Re-run the scraper to populate data.")` |
| All books filtered out | Table displays empty; metric shows `0` |

---

## Error Handling

| Layer | Error Type | Handling |
|---|---|---|
| `fetch_page` | `requests.HTTPError` (4xx/5xx) | Retry up to `MAX_RETRIES`; log warning each attempt; return `None` after exhaustion |
| `fetch_page` | `requests.ConnectionError`, `requests.Timeout` | Same retry path as above |
| `parse_price` | `ValueError` (malformed price string) | Return `None`; caller skips the book and logs warning |
| `parse_book` | Any `None` field | Log warning identifying missing fields; return `None` |
| `write_csv` | `OSError`, `PermissionError` | Log error; `sys.exit(1)` |
| `load_data` | `FileNotFoundError` | Propagate to `main`; render `st.error` |
| `load_data` | Empty DataFrame | Return empty DataFrame; `main` renders `st.info` |

All exceptions are caught **specifically** (no bare `except:` clauses). The `logging` module is
configured at module level:

```python
logger = logging.getLogger(__name__)
logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(name)s: %(message)s")
```

---

## Correctness Properties

*A property is a characteristic or behavior that should hold true across all valid executions of
a system — essentially, a formal statement about what the system should do. Properties serve as
the bridge between human-readable specifications and machine-verifiable correctness guarantees.*

### Property 1: Pagination traversal completeness

*For any* sequence of N mock pages (each page containing a "next" link except the last),
`scrape_all` SHALL visit exactly N pages and then terminate.

**Validates: Requirements 1.1**

---

### Property 2: Book field extraction and skip-on-missing

*For any* valid book listing HTML containing all four required fields, `parse_book` SHALL return
a `Book` with those exact field values; and *for any* listing HTML with one or more fields absent,
`parse_book` SHALL return `None`.

**Validates: Requirements 1.2, 1.4**

---

### Property 3: Price string round-trip

*For any* non-negative float price value `p`, formatting it as `f"£{p:.2f}"` and then parsing
with `parse_price` SHALL return a float equal to `p` (within floating-point tolerance).

**Validates: Requirements 2.1**

---

### Property 4: Availability normalisation

*For any* arbitrary string `s`, `parse_availability(s)` SHALL return `True` if and only if
`"In stock"` is a substring of `s`, and `False` otherwise.

**Validates: Requirements 2.3**

---

### Property 5: CSV serialisation round-trip

*For any* list of valid `Book` records, serialising the list to a CSV file and then deserialising
it with `load_data` SHALL produce a DataFrame whose rows are equal (in field values and count) to
the original records.

**Validates: Requirements 2.4, 3.1, 3.2**

---

### Property 6: Display formatting preserves data

*For any* DataFrame of loaded book records, `format_display_df` SHALL produce a DataFrame where
every price cell matches `r"^£\d+\.\d{2}$"` and every availability cell is either `"In stock"`
or `"Out of stock"`.

**Validates: Requirements 4.2**

---

### Property 7: Summary metric equals filtered row count

*For any* DataFrame and any combination of rating selection and price range, the integer value
used as the summary metric SHALL equal `len(apply_filters(df, ratings, min_price, max_price))`.

**Validates: Requirements 4.5, 5.4, 6.5**

---

### Property 8: Rating filter correctness

*For any* DataFrame and any non-empty subset `S` of `{1, 2, 3, 4, 5}`,
`apply_rating_filter(df, S)` SHALL return only rows where `rating ∈ S`; and when `S` is empty,
the result SHALL equal the original DataFrame.

**Validates: Requirements 5.2, 5.3**

---

### Property 9: Price filter correctness

*For any* DataFrame and any bounds `[lo, hi]` with `0 ≤ lo ≤ hi`,
`apply_price_filter(df, lo, hi)` SHALL return only rows where `lo ≤ price ≤ hi` (inclusive).

**Validates: Requirements 6.2**

---

### Property 10: Slider bounds derived from dataset

*For any* DataFrame with at least one row, the computed slider maximum SHALL equal
`df["price"].max()` and the minimum bound SHALL equal `PRICE_MIN_BOUND` (0.0).

**Validates: Requirements 6.1, 6.3**

---

### Property 11: Conjunctive filter equivalence

*For any* DataFrame, any rating subset, and any price range, applying both filters conjunctively
via `apply_filters` SHALL produce a result identical to applying the rating filter first and then
the price filter (and identical to the reverse order, since the filters are independent).

**Validates: Requirements 6.4**

---

## Testing Strategy

### Dual-Layer Approach

| Layer | Tool | Purpose |
|---|---|---|
| Unit / property tests | `pytest` + `hypothesis` | Pure functions, data models, filter logic |
| Integration tests | `pytest` + `pytest-tmp-path` | Full CSV write→read pipeline, `main()` flows |
| Smoke tests | `pytest` (single example) | File-not-found handling, empty CSV, exit codes |

### Property-Based Testing with Hypothesis

The project uses **[Hypothesis](https://hypothesis.readthedocs.io/)** as the PBT library.
Each property test is configured with `@settings(max_examples=100)` (minimum).

Tag format in test comments: `Feature: book-scraper-portfolio, Property {N}: {property_text}`

**Generators needed:**

```python
from hypothesis import given, settings, strategies as st
from hypothesis.strategies import composite

# Random valid Book record
@composite
def book_strategy(draw) -> Book:
    title = draw(st.text(min_size=1, max_size=200))
    price = draw(st.floats(min_value=0.0, max_value=9999.99, allow_nan=False).map(
        lambda p: round(p, 2)
    ))
    rating = draw(st.integers(min_value=1, max_value=5))
    availability = draw(st.booleans())
    return Book(title=title, price=price, rating=rating, availability=availability)

# Random list of Book records
books_strategy = st.lists(book_strategy(), min_size=1, max_size=500)

# Random rating subset
rating_subset = st.lists(st.integers(min_value=1, max_value=5), max_size=5, unique=True)

# Random price range
@composite
def price_range_strategy(draw, max_price: float):
    lo = draw(st.floats(min_value=0.0, max_value=max_price, allow_nan=False))
    hi = draw(st.floats(min_value=lo, max_value=max_price, allow_nan=False))
    return lo, hi
```

**Property test map:**

| Property | Test function | Key assertion |
|---|---|---|
| P1 Pagination | `test_pagination_visits_all_pages` | `len(visited_urls) == N` |
| P2 Field extraction | `test_parse_book_extracts_all_fields` | All fields match; None on missing |
| P3 Price round-trip | `test_parse_price_round_trip` | `parse_price(f"£{p:.2f}") ≈ p` |
| P4 Availability | `test_parse_availability_iff_in_stock` | Result ↔ `"In stock" in s` |
| P5 CSV round-trip | `test_csv_serialisation_round_trip` | Loaded df rows == original books |
| P6 Display format | `test_format_display_df_formatting` | Price regex + availability strings |
| P7 Metric count | `test_summary_metric_equals_filtered_len` | `metric == len(filtered_df)` |
| P8 Rating filter | `test_apply_rating_filter_correctness` | All rows have `rating ∈ S`; empty→unchanged |
| P9 Price filter | `test_apply_price_filter_correctness` | All rows have `lo ≤ price ≤ hi` |
| P10 Slider bounds | `test_slider_bounds_derived_from_dataset` | `max == df.price.max()`, `min == 0.0` |
| P11 Conjunctive filter | `test_conjunctive_filter_equivalence` | `apply_filters == rate_then_price` |

### Unit Tests (Example-Based)

- `test_parse_rating_all_labels`: All five label→int mappings explicitly.
- `test_parse_price_invalid_strings`: Empty string, `"abc"`, `"£"`, returns `None`.
- `test_fetch_page_retries_three_times`: Mock returns 500 three times; assert 3 calls, `None` returned.
- `test_write_csv_creates_header`: Write one book; assert first CSV line is `title,price,rating,availability`.
- `test_write_csv_overwrites_existing`: Write records A, then records B; assert file contains only B.
- `test_write_csv_permission_error`: Mock `open` to raise `PermissionError`; assert `SystemExit(1)`.
- `test_load_data_file_not_found`: Non-existent path raises `FileNotFoundError`.
- `test_load_data_empty_csv`: Header-only CSV returns empty DataFrame.

### Test File Structure

```
tests/
├── test_scraper.py       # scraper.py unit + property tests
├── test_dashboard.py     # dashboard.py unit + property tests
└── conftest.py           # shared fixtures (tmp_path CSV helpers, session mocks)
```

---

## Project File Structure

```
Competitor Price Tracker/
├── scraper.py            # Fetch → parse → normalise → write pipeline
├── dashboard.py          # Load CSV → filter → display Streamlit app
├── requirements.txt      # Pinned dependencies (requests, bs4, pandas, streamlit, hypothesis, pytest)
├── books.csv             # Generated output — not committed to VCS
├── tests/
│   ├── conftest.py       # Shared fixtures
│   ├── test_scraper.py   # Scraper unit + property tests
│   └── test_dashboard.py # Dashboard unit + property tests
└── .kiro/
    ├── specs/
    │   └── book-scraper-portfolio/
    │       ├── requirements.md
    │       ├── design.md
    │       └── tasks.md
    └── steering/
        ├── product.md
        ├── tech.md
        └── structure.md
```
