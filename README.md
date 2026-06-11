# 📚 Book Scraper Portfolio

> A production-grade web scraping pipeline that scrapes 1000 books from [books.toscrape.com](http://books.toscrape.com) and displays them in an interactive Streamlit dashboard.

[![Live Demo](https://img.shields.io/badge/Live%20Demo-Streamlit-FF4B4B?style=for-the-badge&logo=streamlit&logoColor=white)](https://book-scraper-portfolio-knsct3ed8u8w7mo2tu2v4r.streamlit.app)
[![Python](https://img.shields.io/badge/Python-3.11+-3776AB?style=for-the-badge&logo=python&logoColor=white)](https://www.python.org/)
[![Tests](https://img.shields.io/badge/Tests-20%2F20%20Passing-4CAF50?style=for-the-badge&logo=pytest&logoColor=white)](./tests/)
[![Code Style](https://img.shields.io/badge/Code%20Style-Black-000000?style=for-the-badge&logo=python&logoColor=white)](https://black.readthedocs.io/)

---

## 📸 Screenshots

> _Screenshots coming soon — run the dashboard locally or visit the [live demo](https://book-scraper-portfolio-knsct3ed8u8w7mo2tu2v4r.streamlit.app) to see it in action._

---

## ✨ Features

- 🕷️ **Scrapes 1000 books automatically** across all paginated pages — no manual input required
- 🔁 **Retry logic for failed requests** — up to 3 attempts per page with detailed logging
- ⭐ **Interactive star rating filter** — multi-select from 1 to 5 stars
- 💷 **Price range slider** — filter books by budget with a dynamic min/max slider
- ✅ **20/20 tests passing** — unit tests + property-based tests with Hypothesis
- 📄 **CSV persistence** — scraped data saved to `books.csv`, dashboard loads instantly without re-scraping
- 🧹 **Clean architecture** — two independent modules communicating only via CSV

---

## 🛠️ Tech Stack

| Layer | Technology |
|---|---|
| Language | Python 3.11+ |
| Scraping | `requests` + `BeautifulSoup4` |
| Data | `pandas` |
| Dashboard | `Streamlit` |
| Testing | `pytest` + `Hypothesis` (property-based) |
| Code Style | Black, PEP 8 |

---

## 🚀 Getting Started

**1. Install dependencies**

```bash
pip install -r requirements.txt
```

**2. Run the scraper** (writes `books.csv` to the project root)

```bash
python scraper.py
```

**3. Launch the dashboard**

```bash
streamlit run dashboard.py
```

Open [http://localhost:8501](http://localhost:8501) in your browser.

---

## 🧪 Running Tests

```bash
pytest tests/ -v
```

To run with coverage:

```bash
pytest tests/ --cov --cov-report=term-missing
```

---

## 📁 Project Structure

```
Book Scraper Portfolio/
├── scraper.py          # Fetch → parse → normalise → write pipeline
├── dashboard.py        # Streamlit dashboard with filters and table
├── requirements.txt    # Pinned dependencies
├── books.csv           # Generated output (run scraper.py first)
├── tests/
│   ├── conftest.py         # Shared fixtures and Hypothesis strategies
│   ├── test_scraper.py     # Scraper unit + property tests
│   └── test_dashboard.py   # Dashboard unit + property tests
└── .kiro/
    ├── specs/              # Requirements, design, and task documents
    └── steering/           # Project conventions and standards
```

---

## 👤 Author

**Dimas Nugroho**  
GitHub: [github.com/dmsstrn2704-ai](https://github.com/dmsstrn2704-ai)

---

## 📄 License

This project is open source and available for portfolio and educational use.
