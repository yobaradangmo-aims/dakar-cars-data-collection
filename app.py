import os
import threading
import numpy as np
import pandas as pd
import plotly.graph_objects as go
import streamlit as st

import time
from datetime import datetime
from database import save_data, load_data, TABLES, LIVE_TABLES

# ---------------------------------------------------------------
# Settings
# ---------------------------------------------------------------
KOBO_URL = 'https://ee.kobotoolbox.org/x/dGD55eEr'
GOOGLE_FORM_URL = 'https://docs.google.com/forms/d/e/1FAIpQLSfxmZm5gDR4w045m8EOsWxW-cq7pYc6OcY-4cZZhaN18IyZBw/viewform'

RAW_FILES = {
    'Dakar-Auto': 'data/raw/dakar_auto_webscraper.csv',
    'Gaaraas': 'data/raw/gaaraas_webscraper.csv',
}
SITES = {
    'Dakar-Auto': 'https://dakar-auto.com/senegal/voitures-4?&page=1',
    'Gaaraas': 'https://www.gaaraas.com/fr/users/dakar-auto?page=1',
}
MAX_PAGES = {'Dakar-Auto': 2780, 'Gaaraas': 100}

GREEN = '#3dbb4b'
DARK = '#0e1310'
INK = '#111613'
MUTED = '#8a918c'
GRID = '#eef0ef'

st.set_page_config(page_title = 'Car Listings Senegal', page_icon = 'assets/icon.svg', layout = 'wide')
st.logo('assets/logo.svg', icon_image = 'assets/icon.svg', size = 'large')

BG = '#f3f5f4'
SOFT = '#e6f4e8'
LIGHT_GREEN = '#b8e2be'
PALE_GREEN = '#dcefe0'
GREY_BAR = '#d9dcda'
SHADOW = '0 1px 2px rgba(14, 19, 16, 0.04), 0 4px 14px rgba(14, 19, 16, 0.05)'

st.markdown(f"""
<style>
.stApp {{background: {BG};}}
[data-testid="stHeader"] {{background: transparent;}}
.block-container {{padding-top: 2rem; padding-bottom: 3rem; max-width: 1280px;}}
h1 {{font-weight: 700; letter-spacing: -0.8px; margin-bottom: 0; padding-bottom: 0.2rem !important; color: {INK};}}
h2, h3 {{color: {INK}; letter-spacing: -0.4px;}}
.subtitle {{color: {MUTED}; font-size: 0.95rem; margin-top: 2px; margin-bottom: 0.4rem;}}

/* dark sidebar */
[data-testid="stSidebar"] {{background: {DARK};}}
[data-testid="stSidebarHeader"] {{padding-top: 1.4rem;}}
[data-testid="stSidebarNav"] a {{border-radius: 12px; padding: 6px 10px;}}
[data-testid="stSidebarNav"] a[aria-current="page"] {{background: #1f2722;}}
[data-testid="stSidebarNav"] a:hover {{background: #19201b;}}
[data-testid="stNavSectionHeader"] {{color: #6f7872 !important; text-transform: uppercase; font-size: 0.72rem;
                                     letter-spacing: 0.6px;}}
[data-testid="stSidebar"] hr {{border-color: #1f2722;}}

/* white cards: every container with a key that starts with card_ */
[class*="st-key-card"] {{background: #ffffff; border: 1px solid #e9ecea; border-radius: 18px;
                         padding: 20px 22px 14px 22px; box-shadow: {SHADOW};}}
/* light green card */
[class*="st-key-greencard"] {{background: {PALE_GREEN}; border-radius: 18px; padding: 20px 22px 14px 22px;}}
/* dark card */
[class*="st-key-darkcard"] {{background: {DARK}; border-radius: 18px; padding: 20px 22px 14px 22px;}}
[class*="st-key-darkcard"] .card-title {{color: #ffffff;}}
[class*="st-key-darkcard"] .card-sub, [class*="st-key-darkcard"] .bar-top span:last-child {{color: #9aa39d;}}
[class*="st-key-darkcard"] .bar-top {{color: #ffffff;}}
[class*="st-key-darkcard"] .bar-bg {{background: #1f2722;}}
.card-title {{font-weight: 600; font-size: 1.08rem; color: {INK}; margin: 0;}}
.card-sub {{color: {MUTED}; font-size: 0.84rem; margin: 2px 0 6px 0;}}

/* KPI cards (st.metric) */
[data-testid="stMetric"] {{background: #ffffff; border: 1px solid #e9ecea !important; border-radius: 18px;
                           padding: 18px 20px; box-shadow: {SHADOW};}}
[data-testid="stMetricLabel"] p {{font-size: 0.86rem; color: {MUTED};}}
[data-testid="stMetricValue"] {{color: {INK};}}
[data-testid="stMetricIcon"] {{background: {SOFT}; color: {GREEN} !important; border-radius: 10px; padding: 7px;
                               font-size: 20px !important; margin-right: 6px;}}
[data-testid="stMetricDelta"] {{border-radius: 999px; padding: 1px 9px; background: #f1f3f2;}}
[data-testid="stMetric"] svg.marks {{background-color: transparent !important;}}
[data-testid="stMetric"] .mark-rect path {{fill: {GREEN} !important;}}
[data-testid="stMetric"] .mark-line path {{stroke: {GREEN} !important;}}
[data-testid="stMetric"] .mark-area path {{fill: rgba(61, 187, 75, 0.18) !important;}}

/* hero KPI card (black, like the first card of the model) */
[class*="st-key-hero"] [data-testid="stMetric"] {{background: {DARK}; border: none !important;
                                                  box-shadow: 0 10px 24px rgba(14, 19, 16, 0.25);}}
[class*="st-key-hero"] [data-testid="stMetric"] p,
[class*="st-key-hero"] [data-testid="stMetricValue"] {{color: #ffffff !important;}}
[class*="st-key-hero"] [data-testid="stMetricLabel"] p {{color: #b9c1bb !important;}}
[class*="st-key-hero"] [data-testid="stMetricIcon"] {{background: #1f2722; color: {GREEN} !important;}}
[class*="st-key-hero"] [data-testid="stMetricDelta"] {{background: #1f2722;}}
[class*="st-key-hero"] [data-testid="stMetricDelta"] p {{color: {GREEN} !important;}}

/* black primary buttons */
[data-testid="stBaseButton-primary"], [data-testid="stBaseLinkButton-primary"] {{background: {DARK};
    border-color: {DARK}; color: #ffffff !important;}}
[data-testid="stBaseButton-primary"]:hover, [data-testid="stBaseLinkButton-primary"]:hover {{background: #1f2722;
    border-color: #1f2722; color: #ffffff !important;}}

/* home cards and lists */
.card {{background: #ffffff; border: 1px solid #e9ecea; border-radius: 18px; padding: 20px 22px;
        box-shadow: {SHADOW}; height: 100%;}}
.card h4 {{margin: 0 0 6px 0; font-size: 1.05rem; color: {INK};}}
.card p {{color: {MUTED}; margin: 0; font-size: 0.93rem;}}
.tag {{display: inline-block; background: #fdf1df; color: #b7791f; border-radius: 8px; padding: 2px 10px;
       font-size: 0.78rem; margin: 8px 6px 0 0;}}
.bar-row {{margin: 10px 0 12px 0;}}
.bar-top {{display: flex; justify-content: space-between; font-size: 0.9rem; color: {INK}; margin-bottom: 5px;}}
.bar-top span:last-child {{color: {MUTED};}}
.bar-bg {{background: #e9ecea; border-radius: 999px; height: 8px; width: 100%;}}
.bar-fill {{background: {GREEN}; border-radius: 999px; height: 8px;}}
.profile {{display: flex; align-items: center; gap: 10px; background: #19201b; border-radius: 14px;
           padding: 10px 12px;}}
.avatar {{background: {GREEN}; color: {DARK}; border-radius: 50%; width: 36px; height: 36px; display: flex;
          align-items: center; justify-content: center; font-weight: 700;}}
.profile b {{font-size: 0.9rem; color: #ffffff;}}
.profile span {{font-size: 0.78rem; color: #8a918c;}}

/* responsive: tablets and small laptops, the columns go one under the other */
@media (max-width: 1200px) {{
  [data-testid="stMain"] [data-testid="stHorizontalBlock"] {{flex-wrap: wrap; row-gap: 1rem !important;
      gap: 1rem !important;}}
  [data-testid="stMain"] [data-testid="stHorizontalBlock"] > [data-testid="stColumn"] {{
      flex: 1 1 100% !important; width: 100% !important; min-width: 100% !important;}}
}}
/* responsive: phones */
@media (max-width: 640px) {{
  .block-container {{padding: 1rem 0.8rem 2rem 0.8rem;}}
  h1 {{font-size: 1.9rem !important;}}
  .subtitle {{font-size: 0.88rem;}}
  [class*="st-key-card"], [class*="st-key-greencard"], [class*="st-key-darkcard"] {{padding: 14px 14px 8px 14px;
      border-radius: 14px;}}
  [data-testid="stMetric"] {{padding: 14px 16px; border-radius: 14px;}}
  .card {{padding: 16px; border-radius: 14px; margin-bottom: 4px;}}
  [data-testid="stMetricValue"] {{font-size: 1.5rem !important;}}
  [data-testid="stMetricValue"] p {{font-size: 1.5rem !important;}}
  [data-testid="stMetricLabel"] p {{font-size: 0.78rem !important;}}
  [data-testid="stMetricLabel"] .stMarkdownEllipsis, [data-testid="stMetricDelta"] .stMarkdownEllipsis,
  [data-testid="stMetricLabel"] p, [data-testid="stMetricDelta"] p {{white-space: normal !important;
      overflow: visible !important; text-overflow: clip !important;}}
  [data-testid="stMetricLabel"] [data-testid="stTooltipHoverTarget"] {{display: none;}}
  [data-testid="stMetricIcon"] {{padding: 4px; font-size: 16px !important;}}
  [class*="st-key-card_filters"] [data-testid="stElementContainer"] {{width: 100% !important;}}
  [class*="st-key-card_filters"] [data-testid="stElementContainer"] > div {{width: 100% !important;}}
}}
</style>
""", unsafe_allow_html = True)


# ---------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------
@st.cache_resource(show_spinner = False)
def get_table(table):
    # loaded once from the SQL database and shared by all the pages (read only)
    return load_data(table)


def file_stamp(path):
    # date and size of the file: when the file changes on GitHub, the cache reads it again
    info = os.stat(path)
    return (info.st_mtime, info.st_size)


@st.cache_resource(show_spinner = False, max_entries = 4)
def read_raw(path, stamp):
    # read as text, exactly as Web Scraper saved it: no conversion, empty cells stay empty
    return pd.read_csv(path, dtype = str, keep_default_na = False)


def get_raw(path):
    return read_raw(path, file_stamp(path))


@st.cache_resource(show_spinner = False, max_entries = 4)
def read_file_bytes(path, stamp):
    with open(path, 'rb') as f:
        return f.read()


def get_file_bytes(path):
    return read_file_bytes(path, file_stamp(path))


@st.cache_resource(show_spinner = False, max_entries = 30)
def get_filtered(table, brands, year_min, year_max, exclude):
    df = get_table(table)
    base = df
    if exclude:
        base = base[(base['price'].isna() | base['price'].between(100000, 200000000))
                    & (base['mileage'].isna() | (base['mileage'] >= 100))]
    data = base
    if brands:
        data = data[data['brand'].isin(brands)]
    data = data[data['year'].between(year_min, year_max) | data['year'].isna()]
    return base, data


@st.cache_resource(show_spinner = False)
def warm_up():
    # loads the database tables and the raw files once, in the background, when the app starts:
    # the pages then open without waiting for the data
    def run():
        for table in TABLES.values():
            get_table(table)
        for path in RAW_FILES.values():
            if os.path.exists(path):
                get_raw(path)
                get_pages(path)
    threading.Thread(target = run, daemon = True).start()
    return True


def to_csv(df):
    return df.to_csv(index = False).encode('utf-8')


def fmt_int(x):
    if pd.isna(x):
        return '-'
    return f'{x:,.0f}'.replace(',', ' ')


def fmt_money(x):
    if pd.isna(x):
        return '-'
    if x >= 1_000_000:
        return f'{x / 1_000_000:.1f} M'.replace('.0 M', ' M')
    return fmt_int(x)


def header(title, subtitle):
    st.title(title)
    st.markdown(f'<div class="subtitle">{subtitle}</div>', unsafe_allow_html = True)


def card_header(title, subtitle = ''):
    sub = f'<p class="card-sub">{subtitle}</p>' if subtitle else ''
    st.markdown(f'<p class="card-title">{title}</p>{sub}', unsafe_allow_html = True)


def kpi(col, label, value, note = '', icon = None, hero = False):
    box = col.container(key = 'hero_' + ''.join(ch for ch in label if ch.isalnum()) if hero else None)
    box.metric(label, value, note or None, delta_color = 'off', delta_arrow = 'off', border = True, icon = icon)


def card(col, title, text, tags = ()):
    tags_html = ''.join(f'<span class="tag">{t}</span>' for t in tags)
    col.markdown(f'<div class="card"><h4>{title}</h4><p>{text}</p>{tags_html}</div>', unsafe_allow_html = True)


def bar_list(items):
    # items: list of (label, value text, share between 0 and 1)
    html = ''
    for label, value, share in items:
        html += (f'<div class="bar-row"><div class="bar-top"><span>{label}</span><span>{value}</span></div>'
                 f'<div class="bar-bg"><div class="bar-fill" style="width: {max(share, 0.01) * 100:.1f}%"></div>'
                 f'</div></div>')
    st.markdown(html, unsafe_allow_html = True)


def style(fig, height = 340, x_title = None, y_title = None):
    fig.update_layout(
        height = height, margin = dict(l = 0, r = 10, t = 6, b = 0),
        plot_bgcolor = 'white', paper_bgcolor = 'white', barcornerradius = 6,
        font = dict(color = INK, size = 13), hoverlabel = dict(bgcolor = DARK, font_size = 13, font_color = 'white', bordercolor = DARK),
        xaxis_title = x_title, yaxis_title = y_title, bargap = 0.35, showlegend = False,
    )
    fig.update_xaxes(gridcolor = GRID, zeroline = False, showline = False, tickfont = dict(color = MUTED),
                     title_font = dict(color = MUTED, size = 12))
    fig.update_yaxes(gridcolor = GRID, zeroline = False, showline = False, tickfont = dict(color = MUTED),
                     title_font = dict(color = MUTED, size = 12))
    return fig


def show(fig, **kwargs):
    st.plotly_chart(fig, width = 'stretch', config = {'displayModeBar': False}, **kwargs)


def hbar(d, label, value, hover_value):
    # plotly graph_objects is used instead of plotly express: it builds the charts about 10 times faster
    fig = go.Figure(go.Bar(x = d[value], y = d[label], orientation = 'h', customdata = d[[hover_value]],
                           marker_color = GREEN, marker_line_width = 0,
                           hovertemplate = '<b>%{y}</b><br>%{customdata[0]}<extra></extra>'))
    fig.update_yaxes(categoryorder = 'total ascending', title = None)
    return fig


def vbar(d, label, value, hover_value):
    fig = go.Figure(go.Bar(x = d[label], y = d[value], customdata = d[[hover_value]],
                           marker_color = GREEN, marker_line_width = 0,
                           hovertemplate = '<b>%{x}</b><br>%{customdata[0]}<extra></extra>'))
    return fig


def count_table(data, column, top = None):
    d = data[column].dropna().value_counts()
    if top:
        d = d.head(top)
    d = d.reset_index()
    d.columns = [column, 'listings']
    d['hover'] = d['listings'].apply(lambda v: f'{fmt_int(v)} listings')
    return d


# ---------------------------------------------------------------
# HOME
# ---------------------------------------------------------------
def home_page():
    header('Car listings in Senegal', 'Collect, store and explore the cars for sale on Dakar-Auto and Gaaraas.')
    st.write('')
    da = get_table(TABLES['Dakar-Auto'])
    ga = get_table(TABLES['Gaaraas'])
    brands = pd.concat([da.get('brand', pd.Series(dtype = str)), ga.get('brand', pd.Series(dtype = str))])
    c1 = c2 = c3 = c4 = st.grid(4, min_column_width = 155, gap = 'medium')
    kpi(c1, 'Dakar-Auto listings', fmt_int(len(da)), 'cleaned data', ':material/directions_car:', hero = True)
    kpi(c2, 'Gaaraas listings', fmt_int(len(ga)), 'cleaned data', ':material/garage:')
    kpi(c3, 'Brands', fmt_int(brands.nunique()), 'both sources', ':material/sell:')
    kpi(c4, 'Median price', fmt_money(da['price'].median()) if len(da) else '-', 'F CFA, Dakar-Auto',
        ':material/payments:')

    st.write('')
    st.subheader('What you can do')
    a, b = st.columns(2)
    card(a, 'Scrape data', 'Choose a source and the pages to scrape. The app scrapes the real website live with '
         'Selenium and saves the data, not cleaned, in the SQL database.', ['Selenium', 'Live', 'SQLite'])
    card(b, 'Dashboard', 'Explore the cleaned data: brands, prices, years, gearbox, fuel type and more, '
         'with filters by brand and year.', ['Plotly', 'Filters'])
    st.write('')
    a, b = st.columns(2)
    card(a, 'Raw data', 'Download the uncleaned data collected with the Web Scraper Chrome extension.',
         ['No-code', 'CSV'])
    card(b, 'Evaluation forms', 'Tell us what you think of the application, on Kobo or on Google Forms.',
         ['Kobo', 'Google Forms'])

    st.write('')
    st.subheader('The two sources')
    a, b = st.columns(2)
    card(a, 'Dakar-Auto', 'Cars for sale in Senegal, about 2 780 pages of 20 listings.',
         ['Brand', 'Model', 'Year', 'Condition', 'Price', 'Mileage', 'Transmission', 'Fuel type',
          'Owner', 'Image', 'Category'])
    card(b, 'Gaaraas', 'Car listings of the Dakar-Auto seller page on Gaaraas, 100 pages.',
         ['Brand', 'Model', 'Year', 'Price', 'Mileage', 'Gearbox', 'Region'])
    st.write('')
    st.page_link(guide, label = 'Read the user guide', icon = ':material/menu_book:')


# ---------------------------------------------------------------
# USER GUIDE
# ---------------------------------------------------------------
def guide_page():
    header('User guide', 'How to use each page of the application.')

    st.subheader('1. Navigation')
    st.write('Use the menu on the left to go from one page to another. The application has six pages: '
             'Home, User guide, Scrape data, Dashboard, Raw data and Evaluation forms.')

    st.subheader('2. Scrape data')
    st.write('This page scrapes the real websites live with Selenium, at the moment you click. '
             'The data is shown as it is on the website, without cleaning. '
             'It does not use the data already stored for the dashboard.')
    st.markdown(
        '1. Choose the source: **Dakar-Auto** or **Gaaraas**.\n'
        '2. Choose the **first page** and the **number of pages** to scrape. Each page has about 20 cars.\n'
        '3. Leave **Save this scraping in the database** checked to keep the result in the tables '
        '`dakar_auto_live` or `gaaraas_live`, with the date and time of the scraping.\n'
        '4. Click **Start scraping**. A progress bar shows the page being scraped.\n'
        '5. At the end, you see the number of cars scraped, the time it took and the scraped data, '
        'as it is on the website (not cleaned), with a button to download it as a CSV file.'
    )
    st.info('Scraping takes about 3 to 5 seconds per page. Start with 2 or 3 pages. '
            'The full Dakar-Auto site (2 780 pages) takes more than 2 hours: the data of the dashboard comes '
            'from one full scraping done in a notebook.', icon = ':material/schedule:')

    st.subheader('3. Dashboard')
    st.write('The dashboard shows the cleaned data of the full scraping (notebook), stored in the tables '
             '`dakar_auto` and `gaaraas` of the database.')
    st.markdown(
        '1. Choose the source at the top of the page. The choice is kept in the address of the page, '
        'so you can share a link to the Gaaraas view.\n'
        '2. Filter by **brand** (leave empty for all brands) and by **year** of the car.\n'
        '3. By default the dashboard shows **all the cleaned data**. **Hide outliers** removes the prices outside 100 000 to 200 000 000 F CFA and the mileages '
        'under 100 km. These values are typing errors of the sellers.\n'
        '4. The cards give the number of listings, the number of brands and the median price, mileage and year. '
        'The small chart in a card shows the value by year of the car. When a filter is used, the card also shows '
        'the difference with all the data.\n'
        '5. The tabs show the charts by brand, by price and year, and by vehicle features. '
        'Move the mouse on a bar or a point to see its value. In the Brands tab, **click on a bar** to filter the '
        'whole dashboard by this brand.\n'
        '6. The **Data** tab shows the filtered table. **Select a row** to open the details of the car with its '
        'photo, and use **Download (CSV)** to get the filtered data.'
    )

    st.subheader('4. Raw data')
    st.write('This page gives the data collected with the Web Scraper Chrome extension, without any cleaning.')
    st.markdown(
        '1. Choose the **dataset**: Dakar-Auto or Gaaraas.\n'
        '2. The data was collected **page by page**. In **Pages**, choose the first and the last page to look at, '
        'or **All pages**. The page of each row comes from the column `web_scraper_start_url`.\n'
        '3. The cards give the number of rows of these pages and the number of columns. '
        '**Download these pages** gives the selected pages, **Download the full file** gives the whole CSV file.\n'
        '4. In **Preview**, choose the **first**, **last** or **random** rows, the number of rows and the columns '
        'to show. **Show all rows** displays the whole file. In random mode, **New random rows** gives other rows.\n'
        '5. **Column summary** gives, for each column, its type, the number of filled and empty values, the number '
        'of different values and an example.'
    )
    st.write('These files have two extra columns added by Web Scraper: `web_scraper_order` (order of the row) '
             'and `web_scraper_start_url` (page where the car was found). In the Dakar-Auto file, the image '
             'address is relative (`/img/...`): add `https://dakar-auto.com` in front to open it.')

    st.subheader('5. Evaluation forms')
    st.write('Give your opinion on the application. Click on the button of the form you prefer, Kobo or '
             'Google Forms: the form opens in a new tab. It takes about 5 to 10 minutes.')

    st.subheader('6. Description of the cleaned data')
    st.markdown('**Dakar-Auto** (table `dakar_auto`)')
    st.table(pd.DataFrame({
        'Column': ['brand', 'model', 'year', 'condition', 'price', 'mileage', 'transmission',
                   'fuel_type', 'owner', 'image_url', 'category'],
        'Description': ['Brand of the car', 'Model', 'Year of the car', 'Occasion (used) or Neuf (new)',
                        'Price in F CFA', 'Mileage in km', 'Automatique or Manuelle',
                        'Essence, Diesel, Hybrides, ...', 'Seller', 'Address of the photo (empty if no photo)',
                        '4x4s & SUV, Berlines & breaks, Citadines, ...'],
    }).set_index('Column'))
    st.markdown('**Gaaraas** (table `gaaraas`)')
    st.table(pd.DataFrame({
        'Column': ['brand', 'model', 'year', 'price', 'mileage', 'gearbox', 'region'],
        'Description': ['Brand of the car', 'Model', 'Year of the car', 'Price in F CFA', 'Mileage in km',
                        'Automatique or Manuelle', 'Region of sale'],
    }).set_index('Column'))

    st.subheader('7. Good to know')
    st.markdown(
        '- An empty value means the information is not given on the website '
        '(for example a price "on request" or a year not filled in).\n'
        '- If the application has not been used for 12 hours, it goes to sleep. '
        'Click on the button to wake it up and wait about one minute.\n'
        '- When the application restarts, the data saved from the Scrape data page is removed. '
        'The data of the full scraping (dashboard) stays in the database.'
    )


# ---------------------------------------------------------------
# SCRAPE DATA
# ---------------------------------------------------------------
def scrape_page():
    header('Scrape data', 'Scrape the real websites live with Selenium. The data is shown as scraped, without cleaning.')

    with st.container(key = 'card_scrape'):
        c1, c2, c3 = st.columns([1.2, 1, 1])
        with c1:
            source = st.segmented_control('Source', ['Dakar-Auto', 'Gaaraas'], default = 'Dakar-Auto',
                                          required = True)
        with c2:
            start_page = st.number_input('First page', min_value = 1, max_value = MAX_PAGES[source],
                                         value = 1, step = 1)
        with c3:
            nb_pages = st.number_input('Number of pages', min_value = 1,
                                       max_value = MAX_PAGES[source] - int(start_page) + 1,
                                       value = 2, step = 1)
        last_page = int(start_page) + int(nb_pages) - 1
        save = st.checkbox(f'Save this scraping in the database (table {LIVE_TABLES[source]})', value = True)
        st.caption(f'Pages {int(start_page)} to {last_page} of {SITES[source].split("?")[0]}  ·  '
                   f'about {int(nb_pages) * 4} seconds')
        start = st.button('Start scraping', type = 'primary', icon = ':material/play_arrow:')

    if not start:
        st.caption('The data is scraped from the website at the moment you click. '
                   'It is not taken from the data already stored in the dashboard.')
        return

    # Selenium is imported only when needed, so the other pages open faster
    from scraper import scrape_dakar_auto, scrape_gaaraas

    bar = st.progress(0, text = 'Starting the browser...')

    def progress(done, total, page):
        bar.progress(done / total, text = f'Scraping page {page} ({done} / {total})')

    t0 = time.time()
    scraped_at = datetime.now().strftime('%Y-%m-%d %H:%M:%S')
    try:
        if source == 'Dakar-Auto':
            df_raw = scrape_dakar_auto(int(nb_pages), progress, int(start_page))
        else:
            df_raw = scrape_gaaraas(int(nb_pages), progress, int(start_page))
    except Exception as e:
        st.error(f'The scraping failed: {e}')
        return
    duration = time.time() - t0

    if df_raw.empty:
        st.warning('No listing was found on these pages.')
        return

    st.success(f'Scraped live from {source} on {scraped_at}, pages {int(start_page)} to {last_page}.',
               icon = ':material/check_circle:')
    c1 = c2 = c3 = st.grid(3, min_column_width = 155, gap = 'medium')
    kpi(c1, 'Listings scraped', fmt_int(len(df_raw)), f'{int(nb_pages)} page(s)', ':material/directions_car:',
        hero = True)
    kpi(c2, 'Columns', fmt_int(df_raw.shape[1]), 'variables', ':material/view_column:')
    kpi(c3, 'Time', f'{duration:.0f} s', f'{duration / int(nb_pages):.1f} s per page', ':material/timer:')

    if save:
        df_save = df_raw.copy()
        df_save['scraped_at'] = scraped_at
        total = save_data(df_save, LIVE_TABLES[source])
        st.caption(f'Saved in the table {LIVE_TABLES[source]} of the database '
                   f'({fmt_int(total)} rows scraped live in total).')

    st.write('')
    box = st.container(key = 'card_live_table')
    with box:
        card_header('Scraped data', f'Data dimension: {df_raw.shape[0]} rows and {df_raw.shape[1]} columns. '
                                    'As it is on the website, not cleaned.')
    config = {'image_url': st.column_config.ImageColumn('photo')} if 'image_url' in df_raw.columns else {}
    box.dataframe(df_raw, width = 'stretch', hide_index = True, column_config = config)
    box.download_button('Download the scraped data (CSV)', lambda: to_csv(df_raw),
                        f'{TABLES[source]}_live_raw.csv', 'text/csv', icon = ':material/download:')


# ---------------------------------------------------------------
# DASHBOARD
# ---------------------------------------------------------------
def by_year(data, column, how):
    d = data.dropna(subset = ['year'])
    d = d[d['year'].between(1990, 2027)]
    if how == 'count':
        return d.groupby('year').size().tolist()
    return d.groupby('year')[column].median().dropna().tolist()


def delta(value, reference, unit = ''):
    if pd.isna(value) or pd.isna(reference) or value == reference:
        return None
    diff = value - reference
    sign = '+' if diff > 0 else '-'
    if abs(diff) >= 1_000_000:
        return f'{sign}{abs(diff) / 1_000_000:.1f} M{unit} vs all'
    return f'{sign}{fmt_int(abs(diff))}{unit} vs all'


def select_brand():
    # cross-filtering: a click on a bar of the brand chart filters the whole dashboard
    try:
        points = st.session_state['brand_chart'].selection.points
        brands = [p['y'] for p in points if 'y' in p]
        if brands:
            st.session_state['brands'] = brands
    except Exception:
        pass


@st.dialog('Car details', width = 'medium')
def car_details(row):
    if 'image_url' in row and isinstance(row['image_url'], str):
        st.image(row['image_url'], width = 'stretch')
    st.subheader(f"{row['brand']} {row['model']}")
    g = st.grid(2)
    g.metric('Price', f"{fmt_int(row['price'])} F CFA" if pd.notna(row['price']) else '-', border = True)
    g.metric('Year', f"{row['year']:.0f}" if pd.notna(row['year']) else '-', border = True)
    g.metric('Mileage', f"{fmt_int(row['mileage'])} km" if pd.notna(row['mileage']) else '-', border = True)
    gearbox = row.get('transmission', row.get('gearbox'))
    g.metric('Gearbox', gearbox if isinstance(gearbox, str) else '-', border = True)
    others = [c for c in ['condition', 'fuel_type', 'category', 'owner', 'region'] if c in row]
    st.table(pd.DataFrame({'': [c.replace('_', ' ').capitalize() for c in others],
                           'value': [row[c] for c in others]}).set_index(''))


@st.fragment
def listings_table(data, source):
    # fragment: selecting a row only reruns this table, not the whole dashboard
    with st.container(key = 'card_table'):
        t1, t2 = st.columns([3, 1], vertical_alignment = 'center')
        shown = data.head(500)
        with t1:
            card_header('Listings', f'{fmt_int(len(data))} rows after the filters, the first {len(shown)} are shown. '
                                    'Select a row to see the details of the car.')
        with t2:
            st.download_button('Download all (CSV)', lambda: to_csv(data), f'{TABLES[source]}_filtered.csv',
                               'text/csv', icon = ':material/download:', width = 'stretch')
        config = {
            'price': st.column_config.NumberColumn('price (F CFA)', format = 'localized'),
            'mileage': st.column_config.NumberColumn('mileage (km)', format = 'localized'),
            'year': st.column_config.NumberColumn('year', format = '%d'),
        }
        if 'image_url' in shown.columns:
            config['image_url'] = st.column_config.ImageColumn('photo')
        event = st.dataframe(shown, width = 'stretch', hide_index = True, column_config = config, height = 420,
                             on_select = 'rerun', selection_mode = 'single-row', key = 'data_table')
        rows = event.selection.rows if event is not None else []
        if rows:
            car_details(shown.iloc[rows[0]])


def dashboard_page():
    top_left, top_right = st.columns([3, 1.3], vertical_alignment = 'bottom')
    with top_left:
        header('Dashboard', f'{datetime.now():%A, %B %d %Y}  ·  cleaned data of the full scraping (Selenium)')
    with top_right:
        source = st.segmented_control('Source', ['Dakar-Auto', 'Gaaraas'], default = 'Dakar-Auto',
                                      required = True, key = 'dash_source', bind = 'query-params',
                                      label_visibility = 'collapsed')
    df = get_table(TABLES[source])
    if df.empty:
        st.warning('The database has no data for this source.')
        return
    gearbox_col = 'transmission' if source == 'Dakar-Auto' else 'gearbox'

    # reset the brand filter when the source changes
    brands = sorted(df['brand'].dropna().unique())
    if st.session_state.get('last_source') != source:
        st.session_state['brands'] = []
        st.session_state['last_source'] = source

    # filters
    years = df['year'].dropna()
    years = years[years.between(1950, 2027)]
    year_min, year_max = int(years.min()), int(years.max())
    with st.container(key = 'card_filters', horizontal = True, vertical_alignment = 'bottom', gap = 'medium'):
        chosen_brands = st.multiselect('Brand', brands, placeholder = 'All brands', key = 'brands', width = 320)
        if year_min < year_max:
            year_range = st.slider('Year of the car', year_min, year_max, (year_min, year_max), width = 300)
        else:
            year_range = (year_min, year_max)
        exclude = st.toggle('Hide outliers', value = False,
                            help = 'Price outside 100 000 to 200 000 000 F CFA, mileage under 100 km')

    base, data = get_filtered(TABLES[source], tuple(chosen_brands), year_range[0], year_range[1], exclude)
    if data.empty:
        st.warning('No listing matches these filters.')
        return
    filtered = len(data) != len(base)

    # KPI cards
    k1 = k2 = k3 = k4 = st.grid(4, min_column_width = 155, gap = 'medium')
    with k1.container(key = 'hero_listings'):
        st.metric('Listings', fmt_int(len(data)),
                  f'{len(data) / len(df):.0%} of the {fmt_int(len(df))} cleaned rows' if len(data) < len(df)
                  else 'all the cleaned data', delta_color = 'off', delta_arrow = 'off',
                  border = True, icon = ':material/directions_car:', height = 200,
                  chart_data = by_year(data, 'price', 'count'), chart_type = 'bar',
                  help = 'Number of cleaned listings that match the filters.')
    d_price = delta(data['price'].median(), base['price'].median(), ' F CFA') if filtered else None
    k2.metric('Median price', fmt_money(data['price'].median()), d_price or 'F CFA',
              delta_color = 'normal' if d_price else 'off', delta_arrow = 'auto' if d_price else 'off',
              border = True, icon = ':material/payments:', height = 200,
              chart_data = by_year(data, 'price', 'median'), chart_type = 'area',
              help = 'The small chart shows the median price by year of the car.')
    d_km = delta(data['mileage'].median(), base['mileage'].median(), ' km') if filtered else None
    k3.metric('Median mileage', fmt_int(data['mileage'].median()), d_km or 'km',
              delta_color = 'inverse' if d_km else 'off', delta_arrow = 'auto' if d_km else 'off',
              border = True, icon = ':material/speed:', height = 200,
              chart_data = by_year(data, 'mileage', 'median'),
              help = 'The small chart shows the median mileage by year of the car.')
    k4.metric('Median year', f"{data['year'].median():.0f}" if data['year'].notna().any() else '-',
              f"from {data['year'].min():.0f} to {data['year'].max():.0f}" if data['year'].notna().any() else None,
              delta_color = 'off', delta_arrow = 'off', border = True, icon = ':material/calendar_month:', height = 200)

    # row: listings by year + gearbox share
    c1, c2 = st.columns([2, 1])
    with c1.container(key = 'card_years'):
        card_header('Listings by year of the car', 'Cars from before 2000 in grey, the most listed year in black')
        d = data['year'].dropna().astype(int).value_counts().sort_index().reset_index()
        d.columns = ['year', 'listings']
        d['hover'] = d['listings'].apply(lambda v: f'{fmt_int(v)} listings')
        peak = d.loc[d['listings'].idxmax()]
        colors = [DARK if y == peak['year'] else (GREY_BAR if y < 2000 else GREEN) for y in d['year']]
        fig = vbar(d, 'year', 'listings', 'hover')
        fig.update_traces(marker_color = colors)
        fig.add_hline(y = peak['listings'], line_dash = 'dot', line_color = '#9aa39d', line_width = 1)
        fig.add_annotation(x = peak['year'], y = peak['listings'], text = f"{int(peak['year'])} · {fmt_int(peak['listings'])}",
                           showarrow = False, yshift = 14, bgcolor = DARK, bordercolor = GREEN, borderwidth = 1,
                           borderpad = 4, font = dict(color = 'white', size = 12))
        show(style(fig, height = 360, y_title = 'Listings'))
    with c2.container(key = 'greencard_gearbox'):
        card_header('Gearbox', 'Share of the listings')
        d = count_table(data, gearbox_col)
        fig = go.Figure(go.Pie(labels = d[gearbox_col], values = d['listings'], hole = 0.72,
                               marker_colors = [GREEN, DARK, LIGHT_GREEN][:len(d)]))
        fig.update_traces(textinfo = 'none', sort = False, marker_line_color = PALE_GREEN, marker_line_width = 3,
                          hovertemplate = '<b>%{label}</b><br>%{value:,} listings (%{percent})<extra></extra>')
        fig.update_layout(height = 230, margin = dict(l = 0, r = 0, t = 0, b = 0), showlegend = False,
                          paper_bgcolor = 'rgba(0,0,0,0)', plot_bgcolor = 'rgba(0,0,0,0)',
                          hoverlabel = dict(bgcolor = DARK, font_color = 'white', bordercolor = DARK),
                          annotations = [dict(text = 'Total', font = dict(size = 12, color = MUTED), showarrow = False,
                                              x = 0.5, y = 0.6),
                                         dict(text = f'<b>{fmt_int(d["listings"].sum())}</b>',
                                              font = dict(size = 22, color = INK), showarrow = False,
                                              x = 0.5, y = 0.45)])
        show(fig)
        total = d['listings'].sum()
        bar_list([(r[gearbox_col], f'{r["listings"] / total:.0%}', r['listings'] / total) for _, r in d.iterrows()])

    # row: brands + top models
    c1, c2 = st.columns([1.4, 1])
    with c1.container(key = 'card_brands'):
        card_header('Top 10 brands', 'Click on a bar to filter the dashboard by this brand')
        d = count_table(data, 'brand', 10)
        show(style(hbar(d, 'brand', 'listings', 'hover'), height = 360, x_title = 'Listings'),
             key = 'brand_chart', on_select = select_brand, selection_mode = 'points')
    with c2.container(key = 'darkcard_models'):
        card_header('Top models', 'Most listed models')
        d = (data.assign(car = data['brand'] + ' ' + data['model'].astype(str))['car']
             .value_counts().head(8))
        bar_list([(car, f'{fmt_int(n)} listings', n / d.max()) for car, n in d.items()])

    # row: prices
    c1, c2 = st.columns(2)
    with c1.container(key = 'card_price_brand'):
        card_header('Median price by brand (F CFA)', 'For the 10 brands with the most listings')
        top = data['brand'].value_counts().head(10).index
        d = data[data['brand'].isin(top)].groupby('brand')['price'].median().dropna().reset_index()
        d['hover'] = d['price'].apply(lambda v: f'{fmt_int(v)} F CFA')
        show(style(hbar(d, 'brand', 'price', 'hover'), height = 330, x_title = 'Median price (F CFA)'))
    with c2.container(key = 'card_price_year'):
        card_header('Median price by year of the car (F CFA)', 'Recent cars are more expensive')
        d = data.dropna(subset = ['year', 'price']).groupby('year')['price'].median().reset_index()
        fig = go.Figure(go.Scatter(x = d['year'], y = d['price'], mode = 'lines', fill = 'tozeroy'))
        fig.update_traces(line_color = GREEN, line_width = 2, fillcolor = 'rgba(61,187,75,0.14)',
                          hovertemplate = '<b>%{x}</b><br>%{y:,.0f} F CFA<extra></extra>')
        show(style(fig, height = 330, y_title = 'Median price (F CFA)'))

    # row: distribution + features
    c1, c2 = st.columns([1.4, 1])
    with c1.container(key = 'card_distribution'):
        card_header('Distribution of prices (F CFA)', 'The 2 % most expensive cars are not shown')
        p = data['price'].dropna()
        p = p[p <= p.quantile(0.98)]
        # the bins are computed here, so only 40 bars are sent to the browser
        counts, edges = np.histogram(p, bins = 40)
        d = pd.DataFrame({'price': (edges[:-1] + edges[1:]) / 2, 'listings': counts})
        d['hover'] = [f'{fmt_money(lo)} to {fmt_money(hi)} F CFA<br>{fmt_int(n)} listings'
                      for lo, hi, n in zip(edges[:-1], edges[1:], counts)]
        fig = vbar(d, 'price', 'listings', 'hover')
        fig.update_traces(hovertemplate = '%{customdata[0]}<extra></extra>')
        fig.update_layout(bargap = 0.15)
        show(style(fig, height = 420, y_title = 'Listings'))
    with c2.container(key = 'card_features'):
        if source == 'Dakar-Auto':
            card_header('Fuel type and category', 'Share of the listings')
            for column in ['fuel_type', 'category']:
                d = data[column].dropna().value_counts().head(3)
                bar_list([(k, f'{v / len(data):.0%}', v / len(data)) for k, v in d.items()])
        else:
            card_header('Region of sale', 'Share of the listings')
            d = data['region'].dropna().value_counts().head(6)
            bar_list([(k, f'{v / len(data):.0%}', v / len(data)) for k, v in d.items()])

    listings_table(data, source)


# ---------------------------------------------------------------
# RAW DATA (WEB SCRAPER)
# ---------------------------------------------------------------
def get_pages(path):
    return read_pages(path, file_stamp(path))


@st.cache_resource(show_spinner = False, max_entries = 4)
def read_pages(path, stamp):
    # page number of each row, taken from web_scraper_start_url (ex: ...voitures-4?&page=12)
    df_raw = get_raw(path)
    if 'web_scraper_start_url' not in df_raw.columns:
        return None
    pages = pd.to_numeric(df_raw['web_scraper_start_url'].astype(str).str.extract(r'page=(\d+)')[0],
                          errors = 'coerce')
    return None if pages.isna().all() else pages


def column_summary(path):
    return read_summary(path, file_stamp(path))


@st.cache_data(show_spinner = False, max_entries = 4)
def read_summary(path, stamp):
    df_raw = get_raw(path)
    return pd.DataFrame({
        'column': df_raw.columns,
        'type': ['text' for c in df_raw.columns],
        'filled values': [fmt_int((df_raw[c] != '').sum()) for c in df_raw.columns],
        'empty values': [fmt_int((df_raw[c] == '').sum()) for c in df_raw.columns],
        'different values': [fmt_int(df_raw[c].nunique()) for c in df_raw.columns],
        'example': [next((v for v in df_raw[c] if v != ''), '') for c in df_raw.columns],
    })


def raw_page():
    header('Raw data', 'Data collected with the Web Scraper Chrome extension, without cleaning.')
    source = st.segmented_control('Dataset', list(RAW_FILES), default = 'Dakar-Auto', required = True,
                                  key = 'raw_source')
    path = RAW_FILES[source]
    if not os.path.exists(path):
        st.warning(f'File not found: {path}')
        return
    df_all = get_raw(path)
    pages = get_pages(path)

    # choose the pages: Web Scraper keeps the page of each row in web_scraper_start_url (...page=12)
    with st.container(key = 'card_pages'):
        if pages is not None:
            first, last = int(pages.min()), int(pages.max())
            card_header('Pages', f'The data was collected page by page, from page {first} to page {last}. '
                                 'Choose the pages to look at.')
            with st.container(horizontal = True, vertical_alignment = 'bottom', gap = 'medium'):
                p_from = st.number_input('From page', min_value = first, max_value = last, value = first, step = 1,
                                         key = f'raw_from_{source}', width = 170)
                p_to = st.number_input('To page', min_value = first, max_value = last,
                                       value = min(first + 9, last), step = 1, key = f'raw_to_{source}', width = 170)
                all_pages = st.toggle('All pages', key = f'raw_allpages_{source}')
            if all_pages:
                df_raw = df_all.loc[pages.sort_values(kind = 'stable').index]
                pages_text = f'all the pages ({first} to {last})'
            else:
                if p_from > p_to:
                    p_from, p_to = p_to, p_from
                mask = pages.between(p_from, p_to)
                # rows sorted by page (Web Scraper does not save the pages in order)
                df_raw = df_all.loc[pages[mask].sort_values(kind = 'stable').index]
                pages_text = f'page {p_from}' if p_from == p_to else f'pages {p_from} to {p_to}'
        else:
            card_header('Pages', 'The page of each row is not available in this file: all the rows are shown.')
            df_raw = df_all
            pages_text = 'all the pages'

    g = st.grid(3, min_column_width = 155, gap = 'medium', vertical_alignment = 'center')
    c1 = c2 = g
    kpi(c1, 'Rows', fmt_int(df_raw.shape[0]), pages_text, icon = ':material/table_rows:', hero = True)
    kpi(c2, 'Columns', fmt_int(df_raw.shape[1]), f'{fmt_int(len(df_all))} rows in the file',
        icon = ':material/view_column:')
    with g.container():
        selection = df_raw
        st.download_button('Download these pages (CSV)', lambda: to_csv(selection),
                           f'{TABLES[source]}_webscraper_{pages_text.replace(" ", "_")}.csv', 'text/csv',
                           type = 'primary', icon = ':material/download:', width = 'stretch')
        st.download_button(f'Download the full file', get_file_bytes(path), os.path.basename(path), 'text/csv',
                           icon = ':material/download:', width = 'stretch')
        st.caption(f'Data dimension: {fmt_int(df_raw.shape[0])} rows and {df_raw.shape[1]} columns ({pages_text}).')
    if df_raw.empty:
        st.info('No row on these pages.')
        return

    # data preview
    with st.container(key = 'card_preview'):
        card_header('Preview', 'Choose which rows and columns to look at')
        with st.container(horizontal = True, vertical_alignment = 'bottom', gap = 'medium'):
            mode = st.segmented_control('Rows', ['First', 'Last', 'Random'], default = 'First', required = True,
                                        key = 'raw_mode')
            n = st.number_input('Number of rows', min_value = 5, max_value = 500, value = 10, step = 5,
                                key = 'raw_n', width = 160)
            show_all = st.toggle('Show all rows', key = 'raw_all')
        columns = st.multiselect('Columns', list(df_raw.columns), default = list(df_raw.columns),
                                 key = f'raw_cols_{source}')
        if not columns:
            st.info('Choose at least one column.')
            return
        if show_all:
            preview = df_raw[columns]
        elif mode == 'First':
            preview = df_raw[columns].head(int(n))
        elif mode == 'Last':
            preview = df_raw[columns].tail(int(n))
        else:
            if st.button('New random rows', icon = ':material/shuffle:', type = 'tertiary'):
                st.session_state['raw_seed'] = st.session_state.get('raw_seed', 0) + 1
            preview = df_raw[columns].sample(min(int(n), len(df_raw)), random_state = st.session_state.get('raw_seed', 0))
        st.caption(f'{fmt_int(len(preview))} rows and {len(columns)} columns shown.')
        st.dataframe(preview, width = 'stretch', hide_index = False, height = 'auto' if len(preview) <= 15 else 420)

    with st.expander('Column summary', icon = ':material/analytics:'):
        summary = column_summary(path)
        st.dataframe(summary, width = 'stretch', hide_index = True)


# ---------------------------------------------------------------
# EVALUATION FORMS
# ---------------------------------------------------------------
def forms_page():
    header('Evaluation forms', 'Give your opinion on the application. It takes about 5 to 10 minutes.')
    c1, c2 = st.columns(2)
    with c1:
        with st.container(key = 'card_kobo'):
            card_header('Kobo', 'Form on KoboToolbox')
            st.link_button('Open the Kobo form', KOBO_URL, type = 'primary', icon = ':material/open_in_new:')
    with c2:
        with st.container(key = 'card_google'):
            card_header('Google Forms', 'Form on Google Forms')
            st.link_button('Open the Google form', GOOGLE_FORM_URL, type = 'primary',
                           icon = ':material/open_in_new:')


# ---------------------------------------------------------------
# Navigation
# ---------------------------------------------------------------
home = st.Page(home_page, title = 'Home', icon = ':material/home:', default = True)
guide = st.Page(guide_page, title = 'User guide', icon = ':material/menu_book:', url_path = 'user-guide')
scrape = st.Page(scrape_page, title = 'Scrape data', icon = ':material/travel_explore:', url_path = 'scrape')
dashboard = st.Page(dashboard_page, title = 'Dashboard', icon = ':material/bar_chart:', url_path = 'dashboard')
raw = st.Page(raw_page, title = 'Raw data', icon = ':material/download:', url_path = 'raw-data')
forms = st.Page(forms_page, title = 'Evaluation forms', icon = ':material/rate_review:', url_path = 'forms')

warm_up()
nav = st.navigation({'Overview': [home, guide], 'Data': [scrape, dashboard, raw], 'Feedback': [forms]})
st.sidebar.markdown('<div class="profile"><div class="avatar">YA</div><div><b>YOBARA DANGMO Axel</b><br>'
                    '<span>Data Collection, final project</span></div></div>', unsafe_allow_html = True)
nav.run()
