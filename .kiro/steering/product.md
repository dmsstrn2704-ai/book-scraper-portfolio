# Product Overview

**Book Scraper Portfolio** is a Python-based data pipeline and interactive dashboard application.

## What It Does

1. **Scrapes** book data (title, price, star rating, availability) from [books.toscrape.com](http://books.toscrape.com) across all paginated pages.
2. **Persists** the scraped dataset to a CSV file for reuse between runs.
3. **Visualises** the data through a Streamlit dashboard with interactive filters.

## Target Users

- Developers and portfolio reviewers who want to browse and filter the scraped book catalog.

## Core User Flows

- Run the scraper → CSV file is written with all book records.
- Launch the dashboard → books load from CSV and are displayed in a table.
- Apply rating filter (multi-select, 1–5 stars) → table narrows to matching books.
- Apply price range filter (slider, £0 to max) → table narrows further.
- Both filters apply conjunctively; a summary metric shows the visible count.
