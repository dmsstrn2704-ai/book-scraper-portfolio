"""Shared pytest fixtures and Hypothesis strategies for the book-scraper-portfolio tests.

All fixtures and strategies are defined at module level so that any test file
can import them directly from ``conftest``.  No ``print`` calls appear here;
all diagnostic output routes through the standard ``logging`` module.

Typical usage::

    # In a test file
    from tests.conftest import book_strategy, books_strategy, rating_subset

    @given(books_strategy)
    def test_something(books):
        ...
"""

# ---------------------------------------------------------------------------
# Standard library
# ---------------------------------------------------------------------------

import logging
import pathlib
from unittest.mock import MagicMock

# ---------------------------------------------------------------------------
# Third-party
# ---------------------------------------------------------------------------

import pytest
from hypothesis import strategies as st
from hypothesis.strategies import SearchStrategy, composite

# ---------------------------------------------------------------------------
# Local
# ---------------------------------------------------------------------------

from scraper import Book

# ---------------------------------------------------------------------------
# Logging
# ---------------------------------------------------------------------------

logger = logging.getLogger(__name__)

# ---------------------------------------------------------------------------
# Hypothesis strategies
# ---------------------------------------------------------------------------


@composite
def book_strategy(draw: st.DrawFn) -> Book:
    """Generate a random valid :class:`~scraper.Book` record.

    Args:
        draw: Hypothesis draw callable injected by ``@composite``.

    Returns:
        A :class:`~scraper.Book` instance with randomly chosen, valid field values.
    """
    title: str = draw(st.text(min_size=1, max_size=200))
    price: float = draw(
        st.floats(min_value=0.0, max_value=9999.99, allow_nan=False).map(
            lambda p: round(p, 2)
        )
    )
    rating: int = draw(st.integers(min_value=1, max_value=5))
    availability: bool = draw(st.booleans())
    return Book(title=title, price=price, rating=rating, availability=availability)


# Random list of Book records — min_size=1 ensures at least one element.
books_strategy: SearchStrategy[list[Book]] = st.lists(
    book_strategy(), min_size=1, max_size=500
)

# Random subset of star ratings drawn from {1, 2, 3, 4, 5}.
rating_subset: SearchStrategy[list[int]] = st.lists(
    st.integers(min_value=1, max_value=5), max_size=5, unique=True
)


@composite
def price_range_strategy(draw: st.DrawFn, max_price: float) -> tuple[float, float]:
    """Generate a random ``[lo, hi]`` price range bounded by *max_price*.

    Both bounds are non-negative floats with ``lo <= hi <= max_price``.

    Args:
        draw: Hypothesis draw callable injected by ``@composite``.
        max_price: Upper bound for both ``lo`` and ``hi``.

    Returns:
        A ``(lo, hi)`` tuple suitable for passing to ``apply_price_filter``.
    """
    lo: float = draw(
        st.floats(min_value=0.0, max_value=max_price, allow_nan=False)
    )
    hi: float = draw(
        st.floats(min_value=lo, max_value=max_price, allow_nan=False)
    )
    return lo, hi


# ---------------------------------------------------------------------------
# Fixtures
# ---------------------------------------------------------------------------


@pytest.fixture()
def tmp_csv_path(tmp_path: pathlib.Path) -> pathlib.Path:
    """Return a :class:`~pathlib.Path` inside *tmp_path* pointing to ``books.csv``.

    The file is **not** created by this fixture — callers are responsible for
    writing to it before reading.

    Args:
        tmp_path: pytest built-in fixture that provides a temporary directory
            unique to each test invocation.

    Returns:
        A :class:`~pathlib.Path` such as ``/tmp/pytest-xxx/test_yyy/books.csv``.
    """
    csv_path: pathlib.Path = tmp_path / "books.csv"
    logger.debug("tmp_csv_path fixture resolved to %s", csv_path)
    return csv_path


@pytest.fixture()
def sample_books() -> list[Book]:
    """Return a hardcoded list of five valid :class:`~scraper.Book` instances.

    The records deliberately cover a variety of ratings, prices, and
    availability states to give tests meaningful diversity without relying on
    generated data.

    Returns:
        A list of five :class:`~scraper.Book` records.
    """
    books: list[Book] = [
        Book(
            title="A Light in the Attic",
            price=51.77,
            rating=3,
            availability=True,
        ),
        Book(
            title="Tipping the Velvet",
            price=53.74,
            rating=1,
            availability=True,
        ),
        Book(
            title="Soumission",
            price=50.10,
            rating=1,
            availability=True,
        ),
        Book(
            title="Sharp Objects",
            price=47.82,
            rating=4,
            availability=True,
        ),
        Book(
            title="Sapiens: A Brief History of Humankind",
            price=54.23,
            rating=5,
            availability=False,
        ),
    ]
    logger.debug("sample_books fixture returning %d records", len(books))
    return books


@pytest.fixture()
def mock_session() -> MagicMock:
    """Return a :class:`~unittest.mock.MagicMock` that mimics a ``requests.Session``.

    The mock exposes a ``.get`` method that itself returns a ``MagicMock``.
    Individual tests should configure ``.get.return_value`` or
    ``.get.side_effect`` to control HTTP responses.

    Returns:
        A :class:`~unittest.mock.MagicMock` whose interface mirrors
        :class:`requests.Session`.
    """
    session: MagicMock = MagicMock(spec=["get", "close", "headers", "cookies"])
    response_mock: MagicMock = MagicMock()
    response_mock.raise_for_status.return_value = None
    response_mock.text = ""
    session.get.return_value = response_mock
    logger.debug("mock_session fixture created")
    return session
