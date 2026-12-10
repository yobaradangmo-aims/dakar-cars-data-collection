# Scraping and cleaning functions (same code as the Selenium notebook)
import os
import pandas as pd
from selenium import webdriver
from selenium.webdriver.common.by import By
from selenium.webdriver.chrome.options import Options
from selenium.webdriver.chrome.service import Service

DAKAR_AUTO_URL = 'https://dakar-auto.com/senegal/voitures-4?&page={}'
GAARAAS_URL = 'https://www.gaaraas.com/fr/users/dakar-auto?page={}'


def get_driver():
    # Launch the browser (headless Chrome, works on Streamlit Cloud and locally)
    options = Options()
    options.add_argument('--headless')
    options.add_argument('--no-sandbox')
    options.add_argument('--disable-dev-shm-usage')
    options.add_argument('--disable-gpu')
    options.add_argument('--window-size=1920,1080')
    # on Streamlit Cloud, chromium is installed with packages.txt
    if os.path.exists('/usr/bin/chromium') and os.path.exists('/usr/bin/chromedriver'):
        options.binary_location = '/usr/bin/chromium'
        return webdriver.Chrome(service=Service('/usr/bin/chromedriver'), options=options)
    return webdriver.Chrome(options=options)


def scrape_dakar_auto(nb_pages, progress=None):
    driver = get_driver()
    df = pd.DataFrame()
    try:
        for index_page in range(1, nb_pages + 1):
            # url
            url = DAKAR_AUTO_URL.format(index_page)
            # launch(open) the page
            driver.get(url)
            # get the containers
            containers = driver.find_elements(By.CSS_SELECTOR, 'div.listings-cards__list-item')
            # get the data from all the containers
            data = []
            for container in containers:
                try:
                    # get the title and the link
                    link = container.find_element(By.CSS_SELECTOR, 'h2.listing-card__header__title a')
                    title = link.text
                    href = link.get_attribute('href')
                    # get the brand, the model and the year
                    brand = href.split('/')[-3]
                    model = href.split('/')[-2]
                    year = title.split()[-1]
                    # get the condition
                    condition = container.find_element(By.CSS_SELECTOR, 'small.badge').text
                    # get the category
                    category = container.find_element(By.CSS_SELECTOR, 'h4.listing-card__header__category').text
                    category = category.replace(condition, '').strip()
                    # get the price
                    price = container.find_element(By.CSS_SELECTOR, 'h3.listing-card__header__price').text
                    # get the mileage, the transmission and the fuel type
                    mileage = None
                    transmission = None
                    fuel = None
                    for attribute in container.find_elements(By.CSS_SELECTOR, 'li.listing-card__attribute'):
                        value = attribute.get_attribute('textContent').strip()
                        if 'Ref' in value:
                            pass
                        elif 'km' in value:
                            mileage = value
                        elif value in ['Automatique', 'Manuelle']:
                            transmission = value
                        else:
                            fuel = value
                    # get the owner
                    owner = container.find_element(By.CSS_SELECTOR, 'p.time-author a').text
                    # get the url of the image
                    image_url = container.find_element(By.CSS_SELECTOR, 'img').get_attribute('src')
                    dic = {
                        'brand': brand,
                        'model': model,
                        'year': year,
                        'condition': condition,
                        'price': price,
                        'mileage': mileage,
                        'transmission': transmission,
                        'fuel_type': fuel,
                        'owner': owner,
                        'image_url': image_url,
                        'category': category
                    }
                    data.append(dic)
                except:
                    pass

            DF = pd.DataFrame(data)
            df = pd.concat([df, DF], axis = 0).reset_index(drop = True)
            if progress is not None:
                progress(index_page, nb_pages)
    finally:
        # close the driver
        driver.quit()
    return df


def scrape_gaaraas(nb_pages, progress=None):
    driver = get_driver()
    df = pd.DataFrame()
    try:
        for index_page in range(1, nb_pages + 1):
            # url
            url = GAARAAS_URL.format(index_page)
            # launch(open) the page
            driver.get(url)
            # get the containers
            containers = driver.find_elements(By.CSS_SELECTOR, 'div.ad-specification')
            # get the data from all the containers
            data = []
            for container in containers:
                try:
                    # get the year, the brand and the model
                    title = container.find_element(By.TAG_NAME, 'h4').text
                    year = title.split()[0]
                    brand = title.split()[1]
                    model = ' '.join(title.split()[2:])
                    # get the price
                    price = container.find_element(By.CSS_SELECTOR, 'span.price').text
                    # get the mileage
                    mileage = container.find_element(By.CSS_SELECTOR, 'div.ad-vehicle-mileage div.value').text
                    # get the gearbox type
                    gearbox = container.find_element(By.CSS_SELECTOR, 'div.transmission span').text
                    # get the region of sale
                    region = container.find_element(By.CSS_SELECTOR, 'div.location').text
                    dic = {
                        'brand': brand,
                        'model': model,
                        'year': year,
                        'price': price,
                        'mileage': mileage,
                        'gearbox': gearbox,
                        'region': region
                    }
                    data.append(dic)
                except:
                    pass

            DF = pd.DataFrame(data)
            df = pd.concat([df, DF], axis = 0).reset_index(drop = True)
            if progress is not None:
                progress(index_page, nb_pages)
    finally:
        # close the driver
        driver.quit()
    return df


def clean_dakar_auto(df_dakar_auto):
    if df_dakar_auto.empty:
        return df_dakar_auto
    df_dakar_auto_clean = df_dakar_auto.copy()
    # brand and model : 'land-rover' -> 'Land Rover', 'pajero-sport' -> 'Pajero Sport'
    df_dakar_auto_clean['brand'] = df_dakar_auto_clean['brand'].str.replace('-', ' ').str.title()
    df_dakar_auto_clean['model'] = df_dakar_auto_clean['model'].str.replace('-', ' ').str.title()
    # year : text -> number
    df_dakar_auto_clean['year'] = pd.to_numeric(df_dakar_auto_clean['year'], errors = 'coerce').astype('Int64')
    # price : '5 500 000 F CFA' -> 5500000 (we keep only the digits)
    df_dakar_auto_clean['price'] = df_dakar_auto_clean['price'].str.replace(r'\D', '', regex = True)
    df_dakar_auto_clean['price'] = pd.to_numeric(df_dakar_auto_clean['price'], errors = 'coerce')
    # mileage : '180000 km' -> 180000
    df_dakar_auto_clean['mileage'] = df_dakar_auto_clean['mileage'].str.replace(r'\D', '', regex = True)
    df_dakar_auto_clean['mileage'] = pd.to_numeric(df_dakar_auto_clean['mileage'], errors = 'coerce')
    # owner : 'Par Momo Fall' -> 'Momo Fall'
    df_dakar_auto_clean['owner'] = df_dakar_auto_clean['owner'].str.replace('Par ', '').str.strip()
    # image by default when there is no photo -> empty
    df_dakar_auto_clean.loc[df_dakar_auto_clean['image_url'].str.contains('empty_car_logo', na = False), 'image_url'] = None
    # remove the duplicates
    df_dakar_auto_clean = df_dakar_auto_clean.drop_duplicates().reset_index(drop = True)
    return df_dakar_auto_clean


def clean_gaaraas(df_gaaraas):
    if df_gaaraas.empty:
        return df_gaaraas
    df_gaaraas_clean = df_gaaraas.copy()
    # year : text -> number
    df_gaaraas_clean['year'] = pd.to_numeric(df_gaaraas_clean['year'], errors = 'coerce').astype('Int64')
    # price : '3 800 000' -> 3800000
    df_gaaraas_clean['price'] = df_gaaraas_clean['price'].str.replace(r'\D', '', regex = True)
    df_gaaraas_clean['price'] = pd.to_numeric(df_gaaraas_clean['price'], errors = 'coerce')
    # mileage : '103 000 km' -> 103000
    df_gaaraas_clean['mileage'] = df_gaaraas_clean['mileage'].str.replace(r'\D', '', regex = True)
    df_gaaraas_clean['mileage'] = pd.to_numeric(df_gaaraas_clean['mileage'], errors = 'coerce')
    # remove the spaces around the text
    df_gaaraas_clean['gearbox'] = df_gaaraas_clean['gearbox'].str.strip()
    df_gaaraas_clean['region'] = df_gaaraas_clean['region'].str.strip()
    # 'Land Rover' is written in two words
    land = df_gaaraas_clean['brand'] == 'Land'
    df_gaaraas_clean.loc[land, 'model'] = df_gaaraas_clean.loc[land, 'model'].str.replace('Rover ', '', n = 1)
    df_gaaraas_clean.loc[land, 'brand'] = 'Land Rover'
    # remove the duplicates
    df_gaaraas_clean = df_gaaraas_clean.drop_duplicates().reset_index(drop = True)
    return df_gaaraas_clean
