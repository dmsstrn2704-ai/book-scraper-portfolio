"""Streamlit dashboard for the Book Scraper Portfolio.

Loads the scraped book catalogue from ``books.csv``, exposes interactive
sidebar widgets for filtering by star rating and price range, and renders
the filtered results as a table with a summary metric.

Typical usage::

    streamlit run dashboard.py
"""

# ---------------------------------------------------------------------------
# Standard library
# ---------------------------------------------------------------------------

import logging

# ---------------------------------------------------------------------------
# Third-party
# ---------------------------------------------------------------------------

import pandas as pd
import streamlit as st

# ---------------------------------------------------------------------------
# Constants
# ---------------------------------------------------------------------------

CSV_PATH: str = "books.csv"
RATING_OPTIONS: list[int] = [1, 2, 3, 4, 5]
PRICE_MIN_BOUND: float = 0.0

# ---------------------------------------------------------------------------
# Logging
# ---------------------------------------------------------------------------

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s %(levelname)s %(name)s: %(message)s",
)
logger = logging.getLogger(__name__)

# ---------------------------------------------------------------------------
# Data loading
# ---------------------------------------------------------------------------


def load_data(path: str) -> pd.DataFrame:
    """Load the book catalogue CSV into a pandas DataFrame.

    Reads the CSV at *path* and casts each column to its expected Python type:
    ``price`` → ``float``, ``rating`` → ``int``, ``availability`` → ``bool``.
    Returns an empty DataFrame (with the correct columns) when the file exists
    but contains no data rows.

    Args:
        path: File system path to the CSV file produced by ``scraper.py``.

    Returns:
        A DataFrame with columns ``title``, ``price``, ``rating``, and
        ``availability``, cast to their correct types.  The DataFrame may have
        zero rows if the CSV contains only a header line.

    Raises:
        FileNotFoundError: If no file exists at *path*.
    """
    try:
        df = pd.read_csv(path)
    except FileNotFoundError:
        logger.error("CSV file not found: %s", path)
        raise

    if df.empty:
        logger.info("CSV at %s contains no data rows; returning empty DataFrame.", path)
        return df

    df["price"] = df["price"].astype(float)
    df["rating"] = df["rating"].astype(int)
    df["availability"] = df["availability"].astype(bool)
    logger.info("Loaded %d book records from %s.", len(df), path)
    return df


# ---------------------------------------------------------------------------
# Filter functions
# ---------------------------------------------------------------------------


def apply_rating_filter(df: pd.DataFrame, ratings: list[int]) -> pd.DataFrame:
    """Filter the DataFrame to rows whose rating is in the given set.

    Returns the DataFrame unchanged when *ratings* is empty, which is
    interpreted as "no rating filter applied".

    Args:
        df: The full or previously-filtered book DataFrame.
        ratings: A list of integer star ratings (1–5) to keep.  An empty list
            means no filtering.

    Returns:
        A filtered DataFrame containing only rows where ``rating`` is in
        *ratings*, or the original *df* when *ratings* is empty.
    """
    if not ratings:
        return df
    return df[df["rating"].isin(ratings)]


def apply_price_filter(
    df: pd.DataFrame, min_price: float, max_price: float
) -> pd.DataFrame:
    """Filter the DataFrame to rows whose price falls within the given range.

    Both bounds are inclusive: rows where ``price == min_price`` or
    ``price == max_price`` are retained.  Uses vectorised pandas boolean
    indexing — no Python-level loops.

    Args:
        df: The full or previously-filtered book DataFrame.
        min_price: Lower bound of the price range (inclusive).
        max_price: Upper bound of the price range (inclusive).

    Returns:
        A filtered DataFrame containing only rows where
        ``min_price <= price <= max_price``.
    """
    return df[(df["price"] >= min_price) & (df["price"] <= max_price)]


def apply_filters(
    df: pd.DataFrame,
    ratings: list[int],
    min_price: float,
    max_price: float,
) -> pd.DataFrame:
    """Apply rating and price filters conjunctively.

    Composes :func:`apply_rating_filter` and :func:`apply_price_filter` so
    that only rows satisfying *both* criteria are returned.

    Args:
        df: The full book DataFrame loaded from CSV.
        ratings: Star rating values to retain (empty list = no filter).
        min_price: Lower bound of the price range (inclusive).
        max_price: Upper bound of the price range (inclusive).

    Returns:
        A DataFrame containing only rows that pass both the rating filter and
        the price filter.
    """
    df = apply_rating_filter(df, ratings)
    df = apply_price_filter(df, min_price, max_price)
    return df


# ---------------------------------------------------------------------------
# Display helpers
# ---------------------------------------------------------------------------


def format_display_df(df: pd.DataFrame) -> pd.DataFrame:
    """Return a display-ready copy of the DataFrame with formatted columns.

    Creates a shallow copy so the source DataFrame is never mutated.  In the
    copy, ``price`` is rendered as a GBP string (e.g. ``"£12.99"``) and
    ``availability`` is rendered as the human-readable string
    ``"In stock"`` or ``"Out of stock"``.

    Args:
        df: A book DataFrame with numeric ``price`` (float) and boolean
            ``availability`` columns.

    Returns:
        A new DataFrame where ``price`` is a string matching
        ``r"^£\\d+\\.\\d{2}$"`` and ``availability`` is either
        ``"In stock"`` or ``"Out of stock"``.
    """
    display = df.copy()
    display["price"] = display["price"].apply(lambda p: f"£{p:.2f}")
    display["availability"] = display["availability"].apply(
        lambda a: "In stock" if a else "Out of stock"
    )
    return display


# ---------------------------------------------------------------------------
# Sidebar rendering
# ---------------------------------------------------------------------------


def render_sidebar(df: pd.DataFrame) -> tuple[list[int], float, float]:
    """Render the Streamlit sidebar widgets and return the current selections.

    Renders two interactive controls inside ``st.sidebar``:

    1. A multi-select for star rating (options 1–5, default: empty list
       meaning "all ratings").
    2. A range slider for price (minimum ``PRICE_MIN_BOUND``, maximum the
       dataset's highest price, default: full range).

    Streamlit's reactive execution model re-runs this function on every user
    interaction, so the returned values always reflect the current widget state.

    Args:
        df: The loaded book DataFrame, used to derive the slider's maximum
            value from ``df["price"].max()``.

    Returns:
        A three-element tuple of ``(selected_ratings, min_price, max_price)``
        where ``selected_ratings`` is a list of chosen integer star values and
        ``min_price`` / ``max_price`` are the slider bounds chosen by the user.
    """
    selected_ratings: list[int] = st.sidebar.multiselect(
        "Star rating",
        options=RATING_OPTIONS,
        default=[],
    )
    max_price: float = float(df["price"].max())
    min_price_sel, max_price_sel = st.sidebar.slider(
        "Price range (£)",
        min_value=PRICE_MIN_BOUND,
        max_value=max_price,
        value=(PRICE_MIN_BOUND, max_price),
        step=0.01,
    )
    return selected_ratings, min_price_sel, max_price_sel


# ---------------------------------------------------------------------------
# Entry point
# ---------------------------------------------------------------------------


def main() -> None:
    """Streamlit entry point: load data, render sidebar, apply filters, display results.

    Orchestrates the full dashboard lifecycle on each Streamlit re-run:

    1. Attempts to load ``books.csv`` via :func:`load_data`.
    2. Renders ``st.error`` if the file is missing, or ``st.info`` if it has
       no data rows.
    3. Otherwise renders the sidebar, applies the selected filters, formats the
       display DataFrame, and renders the data table and summary metric.

    Returns:
        None
    """
    st.title("Book Scraper Portfolio")
    try:
        df = load_data(CSV_PATH)
    except FileNotFoundError:
        st.error("books.csv not found. Run scraper.py first.")
        return
    if df.empty:
        st.info("No book records found. Re-run the scraper to populate data.")
        return
    selected_ratings, min_price, max_price = render_sidebar(df)
    filtered_df = apply_filters(df, selected_ratings, min_price, max_price)
    st.metric("Books shown", len(filtered_df))
    st.dataframe(format_display_df(filtered_df), use_container_width=True)


if __name__ == "__main__":
    main()
