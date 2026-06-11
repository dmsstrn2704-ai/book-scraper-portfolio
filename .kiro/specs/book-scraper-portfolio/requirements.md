# Requirements Document

## Introduction

The Book Scraper Portfolio is a Python-based application that scrapes book data from [books.toscrape.com](http://books.toscrape.com), persists the results to a CSV file, and presents the data through an interactive Streamlit dashboard. The dashboard enables users to explore the book catalog by filtering on star rating and price range.

## Glossary

- **Scraper**: The component responsible for fetching and parsing HTML from books.toscrape.com.
- **Book**: A data record consisting of title, price, star rating, and availability status.
- **Rating**: A numeric star rating between 1 and 5 (inclusive), derived from the text labels "One", "Two", "Three", "Four", "Five" on the source website.
- **Price**: A floating-point value in GBP representing the listed price of a book, e.g. 51.77.
- **Availability**: A boolean-equivalent status indicating whether a book is "In stock" or not.
- **CSV File**: A comma-separated values file that stores all scraped Book records persistently.
- **Dashboard**: The Streamlit web application that loads the CSV File and provides an interactive browsing interface.
- **Filter**: A user-adjustable control in the Dashboard that narrows the displayed books by Rating or Price.

---

## Requirements

### Requirement 1: Scrape All Books from Source Website

**User Story:** As a developer, I want to scrape all books from books.toscrape.com, so that I have a complete dataset to display in the portfolio dashboard.

#### Acceptance Criteria

1. WHEN the Scraper is executed, THE Scraper SHALL traverse all paginated pages of books.toscrape.com until no further "next" page link is found.
2. WHEN a book listing is encountered, THE Scraper SHALL extract the book's title, price, rating, and availability from the listing HTML.
3. WHEN the source website returns an HTTP error response (4xx or 5xx), THE Scraper SHALL log the error with the affected URL and retry the request up to 3 times before marking the page as failed.
4. IF a book listing is missing one or more required fields (title, price, rating, or availability), THEN THE Scraper SHALL skip that listing and log a warning identifying the missing fields.
5. WHEN all pages have been processed, THE Scraper SHALL report the total number of books successfully scraped.

---

### Requirement 2: Parse and Normalise Book Data

**User Story:** As a developer, I want scraped book data to be parsed into consistent, typed records, so that the data is reliable and can be filtered correctly in the dashboard.

#### Acceptance Criteria

1. WHEN a price string is extracted from a book listing (e.g. "£51.77"), THE Scraper SHALL parse the string into a floating-point number by stripping currency symbols and whitespace.
2. WHEN a rating label is extracted from a book listing (e.g. "Three"), THE Scraper SHALL convert the label to its corresponding integer value (One=1, Two=2, Three=3, Four=4, Five=5).
3. WHEN an availability string is extracted from a book listing, THE Scraper SHALL normalise the value to a boolean: `True` if the string contains "In stock", `False` otherwise.
4. FOR ALL valid Book records parsed from the source website, parsing then serialising to CSV then deserialising from CSV SHALL produce a Book record with identical field values (round-trip property).
5. IF a price string cannot be parsed into a floating-point number, THEN THE Scraper SHALL skip the affected Book and log an error describing the malformed value.

---

### Requirement 3: Save Scraped Data to CSV

**User Story:** As a developer, I want scraped books saved to a CSV file, so that the data persists between runs and can be loaded by the dashboard without re-scraping.

#### Acceptance Criteria

1. WHEN the Scraper finishes scraping all pages, THE Scraper SHALL write all successfully parsed Book records to a CSV file at a configurable output path.
2. THE CSV File SHALL contain a header row with the column names: `title`, `price`, `rating`, `availability`.
3. WHEN the output CSV file already exists, THE Scraper SHALL overwrite it with the latest scraped data.
4. IF the Scraper is unable to write to the specified output path (e.g. permission error), THEN THE Scraper SHALL log a descriptive error and exit with a non-zero status code.

---

### Requirement 4: Display Books in the Dashboard

**User Story:** As a portfolio viewer, I want to see all scraped books displayed in a browser dashboard, so that I can browse the full catalog at a glance.

#### Acceptance Criteria

1. WHEN the Dashboard is launched, THE Dashboard SHALL load book records from the CSV File and display them in a tabular view.
2. THE Dashboard SHALL display the following columns for each book: title, price (formatted as "£XX.XX"), rating (numeric stars), and availability (human-readable text "In stock" or "Out of stock").
3. WHEN the CSV File is not found at the expected path, THE Dashboard SHALL display a descriptive error message instructing the user to run the Scraper first.
4. WHEN the CSV File contains zero book records, THE Dashboard SHALL display an informational message indicating no data is available.
5. THE Dashboard SHALL display a summary metric showing the total number of books currently visible after filters are applied.

---

### Requirement 5: Filter Books by Star Rating

**User Story:** As a portfolio viewer, I want to filter books by their star rating, so that I can quickly find highly rated books.

#### Acceptance Criteria

1. THE Dashboard SHALL provide a multi-select control that allows the user to select one or more rating values (1 through 5) to include in the displayed results.
2. WHEN one or more rating values are selected, THE Dashboard SHALL display only books whose rating matches one of the selected values.
3. WHEN no rating values are selected, THE Dashboard SHALL display books of all ratings.
4. WHEN the rating Filter is changed, THE Dashboard SHALL update the displayed book table and the summary metric without requiring a page reload.

---

### Requirement 6: Filter Books by Price Range

**User Story:** As a portfolio viewer, I want to filter books by a price range, so that I can find books within my budget.

#### Acceptance Criteria

1. THE Dashboard SHALL provide a range slider control with a minimum bound of £0.00 and a maximum bound equal to the highest price in the loaded dataset.
2. WHEN the price range slider is adjusted, THE Dashboard SHALL display only books whose price falls within the selected minimum and maximum values (inclusive).
3. WHEN the dataset is loaded, THE Dashboard SHALL initialise the price range slider to span the full price range of the dataset (minimum to maximum price).
4. WHEN both the rating Filter and the price range Filter are active simultaneously, THE Dashboard SHALL apply both filters conjunctively, showing only books that satisfy both conditions.
5. WHEN the price range Filter is changed, THE Dashboard SHALL update the displayed book table and the summary metric without requiring a page reload.
