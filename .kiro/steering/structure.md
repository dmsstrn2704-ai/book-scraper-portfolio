# Project Structure

## Root Layout

```
Competitor Price Tracker/
├── scraper.py          # Scraping pipeline — fetch, parse, normalise, save
├── dashboard.py        # Streamlit dashboard — load CSV, filters, table display
├── requirements.txt    # Pinned dependency versions
├── books.csv           # Output of the scraper (generated, not committed)
└── .kiro/
    ├── specs/          # Spec documents (requirements, design, tasks)
    └── steering/       # AI steering rules
```

## Module Responsibilities

### `scraper.py`
- Constants: `BASE_URL`, `OUTPUT_CSV_PATH`
- Fetches all paginated pages from books.toscrape.com
- Parses each book listing into a typed record (title, price, rating, availability)
- Normalises data types: price → `float`, rating → `int`, availability → `bool`
- Writes all records to `books.csv`, overwriting any previous file
- All network and file I/O wrapped in explicit `try/except`

### `dashboard.py`
- Constants: `CSV_PATH`
- Loads `books.csv` into a pandas DataFrame on startup
- Renders a multi-select widget for star rating filter (1–5)
- Renders a range slider for price filter (£0 to dataset max)
- Applies both filters conjunctively and displays the resulting table
- Shows a summary metric (visible book count)
- Handles missing or empty CSV with descriptive error/info messages

### `requirements.txt`
- One dependency per line, all versions pinned exactly
- Includes: `requests`, `beautifulsoup4`, `pandas`, `streamlit`, and any transitive deps that need pinning

## Conventions

- **No shared state** between `scraper.py` and `dashboard.py` — they communicate only via `books.csv`.
- **No business logic in `dashboard.py`** — filtering uses pandas operations, not manual loops.
- **Logging** configured at module level with `logging.getLogger(__name__)`.
- **Constants block** at the top of each file, before imports of local modules.
