# Tech Stack

## Language
- Python 3.11+

## Core Libraries
- `requests` — HTTP requests to books.toscrape.com
- `beautifulsoup4` — HTML parsing
- `pandas` — CSV read/write and dataframe manipulation
- `streamlit` — interactive dashboard UI

## Dependency Management
- All dependencies are listed in `requirements.txt` with **pinned versions** (e.g. `requests==2.31.0`).
- No open version ranges (`>=`, `~=`) are permitted.

## Code Style & Standards
- **Type hints** on every function parameter and return value.
- **Docstrings** on every function and class (Google or NumPy style).
- **`logging` module** for all output — never use `print()`.
- **Explicit `try/except`** for all I/O and network operations; catch specific exception types.
- **PEP 8** formatting; max line length 88 chars (Black-compatible).
- **Constants** for all URLs and file paths defined at the top of each module — no hardcoding inline.
- Functions must be **small and single-purpose** (one responsibility per function).

## Common Commands

```bash
# Install dependencies
pip install -r requirements.txt

# Run the scraper (writes books.csv)
python scraper.py

# Launch the Streamlit dashboard
streamlit run dashboard.py

# Lint with flake8
flake8 scraper.py dashboard.py

# Format with Black
black scraper.py dashboard.py
```
