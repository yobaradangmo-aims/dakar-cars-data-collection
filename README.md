# Car Listings Senegal (Final Exam Project, Data Collection)

Streamlit application that:

1. scrapes car listings over multiple pages with Selenium (Dakar-Auto and Gaaraas), cleans them and saves them in a SQL database;
2. lets users download the raw data obtained with the no-code Web Scraper extension;
3. shows a dashboard of the cleaned data stored in the database;
4. gives access to the two evaluation forms (Kobo and Google Forms).

## Files

| File | Role |
|---|---|
| `app.py` | Streamlit application (5 pages) |
| `scraper.py` | Selenium scraping and cleaning functions (same code as the notebook) |
| `database.py` | SQLite database `data/cars.db`, one table per source (`dakar_auto`, `gaaraas`) |
| `data/cars.db` | cleaned data from the notebook |
| `data/raw/` | raw CSV files from Web Scraper |
| `webscraper_sitemaps/` | Web Scraper sitemaps used for the no-code scraping |
| `requirements.txt` | Python packages |
| `packages.txt` | Chromium for Selenium on Streamlit Cloud |

## Run locally

```bash
pip install -r requirements.txt
streamlit run app.py
```

## Deploy

Push the folder to GitHub, then on share.streamlit.io create an app from the repository with `app.py` as main file.
