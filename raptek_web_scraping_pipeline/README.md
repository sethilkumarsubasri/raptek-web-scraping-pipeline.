# Automated Web Scraping & Data Extraction Pipeline

**Raptek Internship Project | Python | Requests | BeautifulSoup**

A small, reproducible ETL pipeline that collects book catalogue data from [Books to Scrape](https://books.toscrape.com/), a website intended for scraping practice. It follows catalogue pagination, applies polite request pacing and retry logic, transforms HTML into normalized records, exports CSV and JSON, and creates a summary statistics report.

## 1. Project objectives

This implementation addresses the task requirements:

| Requirement | Implementation |
|---|---|
| Select a public web resource | Books to Scrape demo catalogue |
| Custom request headers | Identifying User-Agent and Accept headers |
| Rate limiting | Configurable delay between HTTP requests |
| Retry logic | Exponential backoff for request errors, HTTP 429 and 5xx |
| HTML extraction and transformation | BeautifulSoup CSS selectors; numeric price and rating conversion |
| Structured outputs | `books.csv` and `books.json` |
| Automated report | `summary_report.json` with counts, price and rating statistics |
| Testing | Unit tests for parsing and output generation |

## 2. Architecture

```text
Books to Scrape website
        |
        v
HTTP client (headers, timeout, pacing, retries)
        |
        v
Catalogue pagination
        |
        v
BeautifulSoup parser
        |
        v
Data normalization (price, rating, availability, URLs)
        |
        +------> data/books.csv
        +------> data/books.json
        |
        v
Statistics generator
        |
        +------> data/summary_report.json
```

## 3. Folder structure

```text
raptek_web_scraping_pipeline/
├── src/
│   ├── __init__.py
│   └── scraper.py
├── tests/
│   └── test_scraper.py
├── data/                 # Generated output files
├── reports/              # Optional location for reports
├── .env.example
├── .gitignore
├── requirements.txt
├── README.md
└── LICENSE
```

## 4. Setup

Python 3.10 or newer is recommended.

### Windows (PowerShell)

```powershell
py -m venv .venv
.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
pip install -r requirements.txt
```

### macOS / Linux

```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install --upgrade pip
pip install -r requirements.txt
```

## 5. Run the project

From the project root:

```bash
python -m src.scraper
```

Scrape only the first two pages while testing:

```bash
python -m src.scraper --max-pages 2 --delay 1
```

Choose another output folder:

```bash
python -m src.scraper --max-pages 1 --output-dir reports
```

The default is to follow pagination until there is no next page. Requests are paced by one second by default. Do not set an unnecessarily aggressive delay.

## 6. Output schema

`books.csv` and `books.json` contain:

| Field | Meaning |
|---|---|
| `title` | Full book title |
| `price_gbp` | Price as a numeric GBP value |
| `rating` | Star rating as an integer from 1 to 5 |
| `availability` | Availability text shown on the catalogue card |
| `product_url` | Absolute URL to the book detail page |
| `source_page` | Catalogue page where the record was found |

`summary_report.json` contains total and unique book counts, stock counts, average/minimum/maximum price, average rating, and a rating distribution.

## 7. Run tests

```bash
python -m unittest discover -s tests -v
```

The tests use local fixture HTML and do not need an internet connection.

## 8. Error handling and responsible scraping

- Uses a descriptive User-Agent.
- Uses a request timeout.
- Waits between requests.
- Retries transient failures with exponential backoff.
- Restricts requests to the selected demo domain.
- Skips incomplete product cards and logs warnings.
- This is an educational demo. Before scraping any other site, review its terms, robots.txt, access rules, and applicable law. Do not bypass authentication, CAPTCHAs, paywalls, or technical restrictions.

## 9. Troubleshooting

| Problem | Fix |
|---|---|
| `ModuleNotFoundError: requests` or `bs4` | Activate the virtual environment and run `pip install -r requirements.txt`. |
| Network timeout | Check internet access and try again; the client retries temporary errors. |
| Empty CSV | Check whether the target site changed its HTML structure or is reachable. |
| PowerShell blocks activation | Run `Set-ExecutionPolicy -Scope Process -ExecutionPolicy Bypass`, then activate the environment. |

## 10. GitHub submission

1. Create a new **public** GitHub repository, for example `raptek-web-scraping-pipeline`.
2. Extract this ZIP file.
3. Open a terminal inside the extracted project folder.
4. Run:

```bash
git init
git add .
git commit -m "Build automated web scraping and ETL pipeline"
git branch -M main
git remote add origin https://github.com/YOUR-USERNAME/raptek-web-scraping-pipeline.git
git push -u origin main
```

5. Replace `YOUR-USERNAME` with your actual GitHub username.
6. Submit the resulting repository URL as the public proof link in the internship portal.

**Important:** The GitHub URL above is a template, not an already-created repository. This ZIP is the deliverable created here; you must publish it from your own GitHub account to obtain your real public project link.
