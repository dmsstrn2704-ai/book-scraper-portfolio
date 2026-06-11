# Implementation Plan: Book Scraper Portfolio

## Overview

Implement the two-module Python application in incremental steps: first the shared data model and
project scaffolding, then `scraper.py`, then `dashboard.py`, with property-based and unit tests
woven in after each logical unit. The two modules communicate only via `books.csv` — no imports
between them. All implementation follows Python 3.11+ with type hints, Google-style docstrings,
`logging` (no `print`), explicit `try/except`, PEP 8 / Black (88-char lines), and pinned
dependencies in `requirements.txt`.

---

## Tasks

- [x] 1. Project scaffolding and shared data model
  - [x] 1.1 Create `requirements.txt` with pinned versions for all dependencies
    - Pin `requests`, `beautifulsoup4`, `pandas`, `streamlit`, `pytest`, `hypothesis`
    - One dependency per line, exact versions (no `>=` or `~=`)
    - _Requirements: 1.1, 2.1, 3.1, 4.1_

  - [x] 1.2 Define the `Book` dataclass in `scraper.py`
    - Create `scraper.py` with the module-level logging setup and constants block
      (`BASE_URL`, `START_URL`, `OUTPUT_CSV_PATH`, `MAX_RETRIES`, `RATING_MAP`)
    - Implement the `Book` dataclass with fields: `title: str`, `price: float`,
      `rating: int`, `availability: bool`
    - Add Google-style docstrings and type hints
    - _Requirements: 1.2, 2.1, 2.2, 2.3_

  - [x] 1.3 Create `tests/conftest.py` with shared fixtures
    - Implement `tmp_csv_path` fixture using `tmp_path`
    - Implement `sample_books` fixture returning a list of valid `Book` records
    - Implement `mock_session` fixture for patching `requests.Session`
    - Add composite Hypothesis strategies: `book_strategy`, `books_strategy`,
      `rating_subset`, `price_range_strategy`
    - _Requirements: 1.2, 2.4, 3.1_

- [x] 2. Implement `scraper.py` parse functions
  - [x] 2.1 Implement `parse_price`, `parse_rating`, and `parse_availability`
    - `parse_price`: strip non-numeric chars with `re.sub`, cast to `float`,
      return `None` on `ValueError`
    - `parse_rating`: look up `RATING_MAP.get(raw.strip())`, return `None` for
      unknown labels
    - `parse_availability`: return `"In stock" in raw` (case-sensitive)
    - Type hints and docstrings on all three functions
    - _Requirements: 2.1, 2.2, 2.3, 2.5_

  - [ ]* 2.2 Write property test for `parse_price` round-trip (Property 3)
    - **Property 3: Price string round-trip**
    - For any non-negative float `p`, `parse_price(f"£{p:.2f}")` SHALL return a
      float equal to `p` within floating-point tolerance
    - Use `@given(st.floats(min_value=0.0, max_value=9999.99, allow_nan=False))`
    - `@settings(max_examples=100)`
    - **Validates: Requirements 2.1**

  - [ ]* 2.3 Write property test for `parse_availability` (Property 4)
    - **Property 4: Availability normalisation**
    - For any string `s`, result SHALL be `True` iff `"In stock"` is a substring
    - Use `@given(st.text())`
    - `@settings(max_examples=100)`
    - **Validates: Requirements 2.3**

  - [ ]* 2.4 Write unit tests for `parse_price` and `parse_rating`
    - `test_parse_rating_all_labels`: assert each of `"One"`–`"Five"` maps to 1–5
    - `test_parse_price_invalid_strings`: assert empty string, `"abc"`, `"£"` each
      return `None`
    - _Requirements: 2.1, 2.2, 2.5_

- [x] 3. Implement `parse_book` and `fetch_page`
  - [x] 3.1 Implement `parse_book`
    - Orchestrate calls to `parse_price`, `parse_rating`, `parse_availability`,
      and extract `title` from `<h3><a>` element
    - Return `None` (and log a warning with missing field names) if any required
      field is absent or returns `None`
    - Return a `Book` dataclass instance on full success
    - _Requirements: 1.2, 1.4, 2.1, 2.2, 2.3_

  - [ ]* 3.2 Write property test for `parse_book` field extraction (Property 2)
    - **Property 2: Book field extraction and skip-on-missing**
    - For any valid book listing HTML with all four fields, `parse_book` SHALL
      return a `Book` with matching field values
    - For any listing HTML with one or more fields absent, `parse_book` SHALL
      return `None`
    - Build minimal HTML fixtures parametrised with `@given`
    - `@settings(max_examples=100)`
    - **Validates: Requirements 1.2, 1.4**

  - [x] 3.3 Implement `fetch_page` with retry logic
    - Wrap `session.get` in `try/except` for `requests.HTTPError`,
      `requests.ConnectionError`, `requests.Timeout`
    - Retry up to `MAX_RETRIES` times; log a warning on each failure
    - Log an error and return `None` after all retries exhausted
    - Return `BeautifulSoup(response.text, "html.parser")` on success
    - _Requirements: 1.3_

  - [ ]* 3.4 Write unit tests for `fetch_page` retry behaviour
    - `test_fetch_page_retries_three_times`: mock session returns HTTP 500 three
      times; assert exactly 3 calls and `None` returned
    - _Requirements: 1.3_

- [x] 4. Implement `get_next_url`, `scrape_all`, and `write_csv`
  - [x] 4.1 Implement `get_next_url`
    - Locate `<li class="next"><a>` in the soup and resolve the relative href
      against `base_url`
    - Return `None` when the element is absent (last page)
    - _Requirements: 1.1_

  - [x] 4.2 Implement `scrape_all`
    - Pagination loop: start at `START_URL`, call `fetch_page`, iterate
      `article.product_pod` elements through `parse_book`, advance via
      `get_next_url`, stop when `None`
    - Collect and return all non-`None` `Book` records
    - _Requirements: 1.1, 1.5_

  - [ ]* 4.3 Write property test for pagination completeness (Property 1)
    - **Property 1: Pagination traversal completeness**
    - For any sequence of N mock pages each with a "next" link except the last,
      `scrape_all` SHALL visit exactly N pages and terminate
    - Use `@given(st.integers(min_value=1, max_value=20))` to vary N
    - Build mock page HTML in the test; patch `fetch_page` with the mock sequence
    - `@settings(max_examples=50)`
    - **Validates: Requirements 1.1**

  - [x] 4.4 Implement `write_csv`
    - Convert `list[Book]` to `pd.DataFrame` and call `df.to_csv(path, index=False)`
    - Wrap in `try/except (OSError, PermissionError)`; log the error and call
      `sys.exit(1)` on failure
    - _Requirements: 3.1, 3.2, 3.3, 3.4_

  - [ ]* 4.5 Write unit tests for `write_csv`
    - `test_write_csv_creates_header`: write one book; assert first CSV line is
      `title,price,rating,availability`
    - `test_write_csv_overwrites_existing`: write records A then records B; assert
      file contains only B
    - `test_write_csv_permission_error`: mock `open` to raise `PermissionError`;
      assert `SystemExit(1)`
    - _Requirements: 3.2, 3.3, 3.4_

- [x] 5. Implement `scraper.py` `main` and complete the scraper module
  - [x] 5.1 Implement `scraper.py` `main`
    - Create a `requests.Session`, call `scrape_all`, call `write_csv`
    - Log the total number of books successfully scraped
    - Wrap as `if __name__ == "__main__": main()`
    - _Requirements: 1.5, 3.1_

- [x] 6. Checkpoint — scraper complete
  - Ensure all scraper tests pass, ask the user if questions arise.

- [x] 7. Implement `dashboard.py` data loading and filter functions
  - [x] 7.1 Create `dashboard.py` with constants, logging, and `load_data`
    - Module-level constants: `CSV_PATH`, `RATING_OPTIONS`, `PRICE_MIN_BOUND`
    - Configure `logging.getLogger(__name__)` at module level
    - `load_data(path: str) -> pd.DataFrame`: call `pd.read_csv(path)` inside
      `try/except FileNotFoundError`, cast `price → float`, `rating → int`,
      `availability → bool`; re-raise `FileNotFoundError`; return empty DataFrame
      for header-only CSV
    - _Requirements: 4.1, 4.3, 4.4_

  - [x] 7.2 Implement `apply_rating_filter`, `apply_price_filter`, and `apply_filters`
    - `apply_rating_filter`: return `df[df["rating"].isin(ratings)]`; return `df`
      unchanged when `ratings` is empty
    - `apply_price_filter`: return rows where `min_price <= price <= max_price`
      using vectorised boolean indexing (no Python loops)
    - `apply_filters`: compose rating filter then price filter
    - Type hints and docstrings on all three
    - _Requirements: 5.2, 5.3, 6.2, 6.4_

  - [ ]* 7.3 Write property test for `apply_rating_filter` (Property 8)
    - **Property 8: Rating filter correctness**
    - For any DataFrame and any non-empty subset S of {1,2,3,4,5}, result rows
      SHALL all have `rating ∈ S`; when S is empty, result SHALL equal original df
    - Use `books_strategy` and `rating_subset` from `conftest.py`
    - `@settings(max_examples=100)`
    - **Validates: Requirements 5.2, 5.3**

  - [ ]* 7.4 Write property test for `apply_price_filter` (Property 9)
    - **Property 9: Price filter correctness**
    - For any DataFrame and any bounds `[lo, hi]` with `0 ≤ lo ≤ hi`, result rows
      SHALL all satisfy `lo ≤ price ≤ hi` (inclusive)
    - Use `books_strategy` and `price_range_strategy` from `conftest.py`
    - `@settings(max_examples=100)`
    - **Validates: Requirements 6.2**

  - [ ]* 7.5 Write property test for `apply_filters` conjunctive equivalence (Property 11)
    - **Property 11: Conjunctive filter equivalence**
    - For any DataFrame, rating subset, and price range, `apply_filters` SHALL
      produce identical results to applying rating filter first then price filter
    - `@settings(max_examples=100)`
    - **Validates: Requirements 6.4**

  - [ ]* 7.6 Write unit tests for `load_data`
    - `test_load_data_file_not_found`: non-existent path raises `FileNotFoundError`
    - `test_load_data_empty_csv`: header-only CSV returns empty DataFrame with
      correct columns
    - _Requirements: 4.3, 4.4_

- [x] 8. Implement `dashboard.py` display and sidebar functions
  - [x] 8.1 Implement `format_display_df`
    - Return a display copy: `price` formatted as `f"£{price:.2f}"`, `availability`
      as `"In stock"` / `"Out of stock"`
    - Do not mutate the input DataFrame (use `.copy()`)
    - _Requirements: 4.2_

  - [ ]* 8.2 Write property test for `format_display_df` (Property 6)
    - **Property 6: Display formatting preserves data**
    - For any DataFrame of valid book records, every price cell SHALL match
      `r"^£\d+\.\d{2}$"` and every availability cell SHALL be `"In stock"` or
      `"Out of stock"`
    - Use `books_strategy` from `conftest.py`
    - `@settings(max_examples=100)`
    - **Validates: Requirements 4.2**

  - [x] 8.3 Implement `render_sidebar`
    - Render `st.multiselect` for ratings (options 1–5, default empty list)
    - Render `st.slider` for price range (`min_value=PRICE_MIN_BOUND`,
      `max_value=float(df["price"].max())`, default full range)
    - Return `tuple[list[int], float, float]`
    - _Requirements: 5.1, 5.4, 6.1, 6.3, 6.5_

  - [ ]* 8.4 Write property test for slider bounds (Property 10)
    - **Property 10: Slider bounds derived from dataset**
    - For any DataFrame with at least one row, the computed slider maximum SHALL
      equal `df["price"].max()` and minimum SHALL equal `PRICE_MIN_BOUND` (0.0)
    - Use `books_strategy` from `conftest.py` with `min_size=1`
    - `@settings(max_examples=100)`
    - **Validates: Requirements 6.1, 6.3**

- [x] 9. Implement `dashboard.py` `main` and wire the full dashboard
  - [x] 9.1 Implement `dashboard.py` `main`
    - Load data via `load_data(CSV_PATH)` inside `try/except FileNotFoundError`;
      render `st.error` on missing file
    - Render `st.info` when the loaded DataFrame has zero rows
    - Call `render_sidebar`, `apply_filters`, `format_display_df`, `st.dataframe`,
      and `st.metric("Books shown", len(filtered_df))`
    - Wrap as `if __name__ == "__main__": main()`
    - _Requirements: 4.1, 4.3, 4.4, 4.5, 5.1, 5.2, 5.3, 5.4, 6.1, 6.2, 6.3,
      6.4, 6.5_

  - [ ]* 9.2 Write property test for summary metric count (Property 7)
    - **Property 7: Summary metric equals filtered row count**
    - For any DataFrame and any combination of rating selection and price range,
      the metric value SHALL equal
      `len(apply_filters(df, ratings, min_price, max_price))`
    - `@settings(max_examples=100)`
    - **Validates: Requirements 4.5, 5.4, 6.5**

- [x] 10. CSV round-trip integration test
  - [x] 10.1 Implement CSV serialisation round-trip integration test
    - Write a list of `Book` records using `write_csv` to a `tmp_path` file
    - Read back with `load_data`
    - Assert row count and all field values match the originals
    - _Requirements: 2.4, 3.1, 3.2_

  - [ ]* 10.2 Write property test for CSV serialisation round-trip (Property 5)
    - **Property 5: CSV serialisation round-trip**
    - For any list of valid `Book` records, serialise with `write_csv` and
      deserialise with `load_data`; the resulting DataFrame rows SHALL equal the
      original records in field values and count
    - Use `books_strategy` from `conftest.py`
    - `@settings(max_examples=50)`
    - **Validates: Requirements 2.4, 3.1, 3.2**

- [x] 11. Final checkpoint — all tests pass
  - Ensure all tests pass (`pytest tests/`), ask the user if questions arise.

---

## Notes

- Tasks marked with `*` are optional and can be skipped for a faster MVP
- Each task references specific requirements for traceability
- Checkpoints (tasks 6 and 11) ensure incremental validation
- Property tests use Hypothesis with `@settings(max_examples=100)` minimum and
  the composite strategies defined in `tests/conftest.py`
- Unit tests validate specific examples and edge cases; property tests validate
  universal correctness across all inputs
- `scraper.py` and `dashboard.py` share no imports — `books.csv` is the only
  contract between them

## Task Dependency Graph

```json
{
  "waves": [
    { "id": 0, "tasks": ["1.1", "1.2"] },
    { "id": 1, "tasks": ["1.3"] },
    { "id": 2, "tasks": ["2.1"] },
    { "id": 3, "tasks": ["2.2", "2.3", "2.4", "3.1"] },
    { "id": 4, "tasks": ["3.2", "3.3"] },
    { "id": 5, "tasks": ["3.4", "4.1"] },
    { "id": 6, "tasks": ["4.2"] },
    { "id": 7, "tasks": ["4.3", "4.4"] },
    { "id": 8, "tasks": ["4.5", "5.1"] },
    { "id": 9, "tasks": ["7.1"] },
    { "id": 10, "tasks": ["7.2"] },
    { "id": 11, "tasks": ["7.3", "7.4", "7.5", "7.6", "8.1"] },
    { "id": 12, "tasks": ["8.2", "8.3"] },
    { "id": 13, "tasks": ["8.4", "9.1"] },
    { "id": 14, "tasks": ["9.2", "10.1"] },
    { "id": 15, "tasks": ["10.2"] }
  ]
}
```
