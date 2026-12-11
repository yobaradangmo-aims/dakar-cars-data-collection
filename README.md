# Car Listings Senegal

Final exam project for the Data Collection course at AIMS Senegal.
Student: YOBARA DANGMO Axel Junior

Streamlit app: https://dakar-cars-axel-junior.streamlit.app/
GitHub repository: https://github.com/yobaradangmo-aims/dakar-cars-data-collection

## Data sources

| Source | Pages | Variables |
|---|---|---|
| [Dakar-Auto](https://dakar-auto.com/senegal/voitures-4?&page=1) | 2,780 pages (55,588 listings) | brand, model, year, condition, price, mileage, transmission, fuel type, owner, image URL, category |
| [Gaaraas](https://www.gaaraas.com/fr/users/dakar-auto?page=1) | 100 pages (245 listings) | brand, model, year, price, mileage, gearbox, region |

## What was done

1. Scraping with Selenium in Google Colab, all the pages of both sites, then cleaning with pandas. The cleaned data is stored in a SQLite database (`data/cars.db`): 51,111 rows for Dakar-Auto and 241 rows for Gaaraas.
2. Scraping of the same pages with the no-code Web Scraper Chrome extension. These files are kept raw, without any cleaning (`data/raw/`).
3. A Streamlit app linked to the SQLite database.
4. Two evaluation forms for the app, made with KoboToolbox and Google Forms.

## The app

| Page | What it does |
|---|---|
| Home | Overview of the project and the key numbers |
| User guide | How to use each page |
| Scrape data | Scrapes the real websites live with Selenium, on the pages you choose (first page and number of pages). The scraped data is shown raw, not cleaned, with its dimension, and can be downloaded as CSV. It can also be saved in the database (`dakar_auto_live`, `gaaraas_live`). |
| Dashboard | Charts and indicators built on the cleaned data of the database (filters by brand and year) |
| Raw data | Choose a dataset and the pages, preview the rows, and download the raw Web Scraper data (selected pages or full file) |
| Evaluation forms | Links to the KoboToolbox and Google Forms forms |

Evaluation forms:
KoboToolbox: https://ee.kobotoolbox.org/x/dGD55eEr
Google Forms: https://docs.google.com/forms/d/e/1FAIpQLSfxmZm5gDR4w045m8EOsWxW-cq7pYc6OcY-4cZZhaN18IyZBw/viewform

## Files

| File | Role |
|---|---|
| `app.py` | Streamlit app |
| `scraper.py` | Selenium scraping functions used by the app (same logic as the notebook) |
| `database.py` | Read and write the SQLite database |
| `data/cars.db` | SQLite database: `dakar_auto` and `gaaraas` (cleaned data), `dakar_auto_live` and `gaaraas_live` (data scraped from the app) |
| `data/raw/dakar_auto_webscraper.csv` | Raw Web Scraper data, Dakar-Auto |
| `data/raw/gaaraas_webscraper.csv` | Raw Web Scraper data, Gaaraas |
| `webscraper_sitemaps/` | Web Scraper sitemaps (JSON) used for the no-code scraping |
| `*.ipynb` | Colab notebooks: Selenium scraping, cleaning and storage in SQL |
| `assets/` | Logo and icon of the app |
| `.streamlit/config.toml` | Theme of the app |
| `requirements.txt` | Python packages |
| `packages.txt` | Chromium and chromedriver, needed by Selenium on Streamlit Cloud |

## Run locally

```bash
pip install -r requirements.txt
streamlit run app.py
```

Live scraping needs Google Chrome or Chromium installed on the computer.

## Tools

Python, Selenium, pandas, SQLite, Web Scraper, Streamlit, Plotly, KoboToolbox, Google Forms.
