"""Unit tests for dashboard.py."""
import pathlib

import pandas as pd
import pytest

from dashboard import (
    load_data,
    apply_rating_filter,
    apply_price_filter,
    apply_filters,
    format_display_df,
)


# --- load_data ---

def test_load_data_file_not_found() -> None:
    """load_data should raise FileNotFoundError for a missing file."""
    with pytest.raises(FileNotFoundError):
        load_data("/nonexistent/path/books.csv")


def test_load_data_empty_csv(tmp_path: pathlib.Path) -> None:
    """load_data should return an empty DataFrame for a header-only CSV."""
    csv_path = tmp_path / "books.csv"
    csv_path.write_text("title,price,rating,availability\n", encoding="utf-8")
    df = load_data(str(csv_path))
    assert df.empty
    assert list(df.columns) == ["title", "price", "rating", "availability"]


def test_load_data_casts_types(tmp_path: pathlib.Path) -> None:
    """load_data should cast price→float, rating→int, availability→bool."""
    csv_path = tmp_path / "books.csv"
    csv_path.write_text(
        "title,price,rating,availability\nTest Book,12.99,3,True\n",
        encoding="utf-8",
    )
    df = load_data(str(csv_path))
    assert df["price"].dtype == float
    assert df["rating"].dtype == int
    assert df["availability"].dtype == bool


# --- apply_rating_filter ---

def test_apply_rating_filter_empty_returns_all() -> None:
    """apply_rating_filter with an empty list should return all rows unchanged."""
    df = pd.DataFrame({"rating": [1, 2, 3, 4, 5]})
    result = apply_rating_filter(df, [])
    assert len(result) == 5


def test_apply_rating_filter_subset() -> None:
    """apply_rating_filter should return only rows whose rating is in the given set."""
    df = pd.DataFrame({"rating": [1, 2, 3, 4, 5]})
    result = apply_rating_filter(df, [3, 5])
    assert set(result["rating"].tolist()) == {3, 5}


# --- apply_price_filter ---

def test_apply_price_filter_inclusive_bounds() -> None:
    """apply_price_filter should include rows at exactly the min and max bounds."""
    df = pd.DataFrame({"price": [10.0, 20.0, 30.0, 40.0]})
    result = apply_price_filter(df, 20.0, 30.0)
    assert result["price"].tolist() == [20.0, 30.0]


# --- format_display_df ---

def test_format_display_df_price_format() -> None:
    """format_display_df should render price as a GBP string with two decimal places."""
    df = pd.DataFrame({
        "title": ["Book A"],
        "price": [12.5],
        "rating": [3],
        "availability": [True],
    })
    result = format_display_df(df)
    assert result.iloc[0]["price"] == "£12.50"


def test_format_display_df_availability_strings() -> None:
    """format_display_df should convert bool availability to 'In stock'/'Out of stock'."""
    df = pd.DataFrame({
        "title": ["A", "B"],
        "price": [10.0, 20.0],
        "rating": [1, 2],
        "availability": [True, False],
    })
    result = format_display_df(df)
    assert result.iloc[0]["availability"] == "In stock"
    assert result.iloc[1]["availability"] == "Out of stock"


def test_format_display_df_does_not_mutate_input() -> None:
    """format_display_df should not mutate the input DataFrame."""
    df = pd.DataFrame({
        "title": ["Book A"],
        "price": [12.5],
        "rating": [3],
        "availability": [True],
    })
    original_price = df.iloc[0]["price"]
    format_display_df(df)
    assert df.iloc[0]["price"] == original_price
