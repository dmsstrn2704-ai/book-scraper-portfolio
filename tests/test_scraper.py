"""Unit and integration tests for scraper.py."""
import logging
import pathlib
from unittest.mock import MagicMock, patch

import pytest
import requests

from scraper import (
    Book,
    parse_price,
    parse_rating,
    parse_availability,
    fetch_page,
    write_csv,
)


# --- parse_price ---

def test_parse_price_valid_gbp_string() -> None:
    """parse_price should extract the numeric value from a GBP string."""
    assert parse_price("£51.77") == pytest.approx(51.77)


def test_parse_price_invalid_strings() -> None:
    """parse_price should return None for empty, non-numeric, or symbol-only inputs."""
    assert parse_price("") is None
    assert parse_price("abc") is None
    assert parse_price("£") is None


# --- parse_rating ---

def test_parse_rating_all_labels() -> None:
    """parse_rating should map each word label One–Five to its integer equivalent."""
    assert parse_rating("One") == 1
    assert parse_rating("Two") == 2
    assert parse_rating("Three") == 3
    assert parse_rating("Four") == 4
    assert parse_rating("Five") == 5


def test_parse_rating_unknown_label() -> None:
    """parse_rating should return None for unrecognised or empty label strings."""
    assert parse_rating("Six") is None
    assert parse_rating("") is None


# --- parse_availability ---

def test_parse_availability_in_stock() -> None:
    """parse_availability should return True when 'In stock' appears in the string."""
    assert parse_availability("In stock") is True
    assert parse_availability("  In stock (22 available)") is True


def test_parse_availability_out_of_stock() -> None:
    """parse_availability should return False when 'In stock' is absent."""
    assert parse_availability("Out of stock") is False
    assert parse_availability("") is False


# --- fetch_page retries ---

def test_fetch_page_retries_three_times(mock_session: MagicMock) -> None:
    """fetch_page should retry exactly MAX_RETRIES times on HTTP errors."""
    mock_response = MagicMock()
    mock_response.raise_for_status.side_effect = requests.HTTPError("500")
    mock_session.get.return_value = mock_response

    from scraper import fetch_page, MAX_RETRIES
    result = fetch_page("https://example.com", mock_session, retries=MAX_RETRIES)

    assert result is None
    assert mock_session.get.call_count == MAX_RETRIES


# --- write_csv ---

def test_write_csv_creates_header(tmp_csv_path: pathlib.Path, sample_books: list) -> None:
    """write_csv should write a header row as the first line."""
    write_csv([sample_books[0]], str(tmp_csv_path))
    lines = tmp_csv_path.read_text(encoding="utf-8").splitlines()
    assert lines[0] == "title,price,rating,availability"


def test_write_csv_overwrites_existing(
    tmp_csv_path: pathlib.Path, sample_books: list
) -> None:
    """write_csv should overwrite an existing file with fresh data."""
    write_csv(sample_books[:2], str(tmp_csv_path))
    write_csv(sample_books[2:4], str(tmp_csv_path))
    lines = tmp_csv_path.read_text(encoding="utf-8").splitlines()
    # header + 2 data rows only (books[2] and books[3])
    assert len(lines) == 3


def test_write_csv_permission_error(sample_books: list) -> None:
    """write_csv should sys.exit(1) on PermissionError."""
    with patch("scraper.pd.DataFrame.to_csv", side_effect=PermissionError("denied")):
        with pytest.raises(SystemExit) as exc_info:
            write_csv(sample_books, "books.csv")
    assert exc_info.value.code == 1


# --- CSV round-trip integration ---

def test_csv_round_trip_integration(
    sample_books: list, tmp_csv_path: pathlib.Path
) -> None:
    """write_csv then load_data should return identical records.

    Validates: Requirements 2.4, 3.1, 3.2
    """
    from dashboard import load_data

    write_csv(sample_books, str(tmp_csv_path))
    df = load_data(str(tmp_csv_path))

    assert len(df) == len(sample_books)
    for i, book in enumerate(sample_books):
        assert df.iloc[i]["title"] == book.title
        assert abs(float(df.iloc[i]["price"]) - book.price) < 0.001
        assert int(df.iloc[i]["rating"]) == book.rating
        assert bool(df.iloc[i]["availability"]) == book.availability
