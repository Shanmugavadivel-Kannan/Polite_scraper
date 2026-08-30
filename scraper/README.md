# FlyRank Internship — Assignment A9

## The Polite Scraper

A small, polite web-scraping pipeline built with Python.

The scraper collects book information from the **Books to Scrape** practice website, caches downloaded HTML, validates extracted records, handles individual page failures without stopping the complete run, and writes structured JSON output.

---

## 1. Target Classification

### Target

**Books to Scrape**

URL:

`https://books.toscrape.com/`

Books to Scrape is a practice sandbox intended for learning and practicing web scraping.

### Scope

This project intentionally processes only the first **3 catalogue pages**.

Expected scope:

* 3 catalogue pages
* 20 books per catalogue page
* 60 book detail pages
* 60 unique book records

The scraper discovers product URLs from the catalogue pages and then processes each product detail page independently.

### robots.txt Check

The requested URL:

`https://books.toscrape.com/robots.txt`

returned:

`404 Not Found`

No `robots.txt` file was found at that location.

A missing `robots.txt` file is not treated as permission to scrape other websites.

### Responsible Use

This project is intended for the assignment target only.

The scraper should not be reused against another website without first checking that website's robots rules, terms, access policies, and applicable requirements.

---

## 2. Data Collected

For each book, the scraper collects:

* `title`
* `product_url`
* `price_text`
* `price_gbp`
* `availability_text`
* `rating_text`
* `description`
* `source_page`
* `fetched_at`

`price_gbp` is the normalized numeric representation of the scraped price.

Example:

```json
{
  "title": "A Light in the Attic",
  "product_url": "https://books.toscrape.com/catalogue/a-light-in-the-attic_1000/index.html",
  "price_text": "£51.77",
  "price_gbp": 51.77,
  "availability_text": "In stock (22 available)",
  "rating_text": "Three",
  "description": "...",
  "source_page": "https://books.toscrape.com/",
  "fetched_at": "2026-08-30T06:00:00+00:00"
}
```

---

## 3. Project Structure

```text
polite_Scraper/
│
├── scraper/
│   ├── src/
│   │   └── main.py
│   │
│   ├── tests/
│   │   ├── test_normalization.py
│   │   ├── test_validation.py
│   │   └── test_discovery.py
│   │
│   ├── cache/
│   │   └── generated HTML cache files
│   │
│   ├── output/
│   │   ├── books.json
│   │   ├── errors.json
│   │   └── run-report.json
│   │
│   ├── .gitignore
│   ├── README.md
│   └── requirements.txt
│
└── .git/
```

`cache/`, `output/`, Python cache files, virtual environments, and IDE files are ignored by Git.

---

## 4. Requirements

* Python 3.10+
* `requests`
* `beautifulsoup4`
* `pydantic`
* `pytest`

The project uses a Python virtual environment.

---

## 5. Setup

From the repository root:

```powershell
cd scraper
```

Create a virtual environment if one does not already exist:

```powershell
python -m venv .venv
```

Activate it in PowerShell:

```powershell
.venv\Scripts\Activate.ps1
```

Install dependencies:

```powershell
pip install -r requirements.txt
```

---

## 6. Run the Scraper

From:

```text
D:\Flyrank_tasks\polite_Scraper\scraper
```

run:

```powershell
python src/main.py
```

The scraper:

1. Processes the first three catalogue pages.
2. Discovers book detail URLs.
3. Removes duplicate URLs.
4. Fetches or loads each book page from cache.
5. Extracts the required fields.
6. Normalizes the price.
7. Validates the record with Pydantic.
8. Stores valid records.
9. Logs failures without stopping the complete run.
10. Writes a run report.

---

## 7. Politeness Rules

The scraper is intentionally conservative.

### User-Agent

Requests use the following User-Agent:

```text
FlyRankInternshipA9/1.0
```

### Request timeout

Each request has a:

```text
10 second
```

timeout.

### Request delay

Before an uncached book request, the scraper waits:

```text
0.5 seconds
```

This prevents unnecessary rapid requests.

### Caching

Downloaded HTML is cached locally.

Catalogue pages use deterministic cache names such as:

```text
cache/catalogue-page-1.html
```

Book detail pages use a SHA-256 hash derived from the complete product URL:

```text
cache/book-<url-hash>.html
```

This prevents different product URLs from accidentally sharing the same `index.html` cache file.

On later runs, cached pages are reused.

---

## 8. Catalogue Discovery

The scraper starts at:

```text
https://books.toscrape.com/
```

It follows the catalogue's `next` link until three catalogue pages have been processed.

For each page it extracts book links using:

```css
article.product_pod h3 a
```

Relative URLs are converted to absolute URLs.

Duplicate URLs are removed while preserving their original order.

Expected result:

```text
catalogue_pages=3
discovered=60
unique_urls=60
```

---

## 9. Book Extraction

Each product page is parsed using BeautifulSoup.

The scraper extracts:

* title
* price
* availability
* rating
* description
* product URL
* source catalogue page
* fetch timestamp

If required product information cannot be found, the page is treated as a processing failure rather than crashing the complete run.

---

## 10. Normalization

The scraped price is converted into a numeric GBP value.

For example:

```text
£51.77
```

becomes:

```text
51.77
```

The original text is retained in:

```text
price_text
```

and the numeric value is stored in:

```text
price_gbp
```

---

## 11. Validation

Records are validated using a Pydantic `BookRecord` model.

The model validates:

* `title`
* `product_url`
* `price_text`
* `price_gbp`
* `availability_text`
* `rating_text`
* `description`
* `source_page`
* `fetched_at`

Extra unexpected fields are rejected.

A valid record must pass Pydantic validation before it is written to `books.json`.

---

## 12. Failure Handling

The scraper processes book pages independently.

A failure on one page does not stop the remaining pages from being processed.

### 403 and 404

HTTP `403` and `404` responses are not retried.

### Timeout and 5xx

Timeouts and HTTP `5xx` responses are retried once.

### Other request failures

Request errors are handled and recorded without terminating the complete scraping run.

### Deliberate failure test

The scraper was tested with one deliberately invalid product URL.

The successful records were preserved:

```text
valid_records=60
failed_pages=1
```

The scraper completed without crashing.

After the failure test, the fake URL was removed and the normal run returned to:

```text
valid_records=60
failed_pages=0
```

---

## 13. Output Files

### `output/books.json`

Contains the validated book records.

Expected normal result:

```text
60 records
60 unique product URLs
```

### `output/errors.json`

Contains errors encountered while processing individual pages.

The normal run currently produces:

```text
0 errors
```

### `output/run-report.json`

Contains statistics for the current run.

Example:

```json
{
  "start_time": "2026-08-30T06:54:38.349868+00:00",
  "duration_seconds": 1.285,
  "pages_fetched": 0,
  "cache_hits": 60,
  "valid_records": 60,
  "invalid_records": 0,
  "failed_pages": 0
}
```

A cached run can have zero network fetches because previously downloaded pages are reused.

---

## 14. Testing

Automated tests are located in:

```text
tests/
```

Run all tests with:

```powershell
pytest -q
```

Current test suite:

* price normalization
* normalized record creation
* valid Pydantic record validation
* invalid record rejection
* catalogue URL discovery

Current result:

```text
5 passed
```

---

## 15. Validation Checks

The final scraper was checked for:

```text
records=60
unique_urls=60
all_prices_numeric=True
all_https=True
errors=0
```

The scraper was also run repeatedly to verify cache reuse and idempotent output.

Repeated runs continue to produce:

```text
records=60
unique_urls=60
```

without creating duplicate records.

---

## 16. Git History

The project was developed through small, meaningful commits:

```text
Stage 0: classify scraping target
Stage 1: fetch and cache HTML
Stage 2: discover three catalogue pages
Stage 3: extract book details
Stage 4: validate normalized records
Stage 5: handle failures and report runs
Stage 6: add automated tests
Stage 5.1: finalize scraper reporting
```

This incremental history makes it possible to review the development of the scraper stage by stage.

---

## 17. Final Expected Result

A successful normal run should produce:

```text
catalogue_pages=3
discovered=60
unique_urls=60

valid_records=60
errors_logged=0

Run report:
{
  "valid_records": 60,
  "invalid_records": 0,
  "failed_pages": 0
}
```

The project demonstrates a small but complete scraping pipeline with:

* responsible target selection
* polite request behavior
* caching
* URL discovery
* structured extraction
* normalization
* schema validation
* failure isolation
* retry handling
* run reporting
* automated tests
* reproducible Git history
