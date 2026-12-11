import os
import pandas as pd
import plotly.express as px
import streamlit as st

from scraper import scrape_dakar_auto, scrape_gaaraas, clean_dakar_auto, clean_gaaraas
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

BLUE = '#257de0'
INK = '#191919'
MUTED = '#666666'
GRID = '#ececec'

st.set_page_config(page_title = 'Car Listings Senegal', page_icon = ':material/directions_car:', layout = 'wide')

st.markdown(f"""
<style>
.block-container {{padding-top: 2.2rem; padding-bottom: 3rem; max-width: 1250px;}}
h1 {{font-weight: 700; letter-spacing: -0.5px;}}
.subtitle {{color: {MUTED}; font-size: 1.05rem; margin-top: -0.6rem; margin-bottom: 1.4rem;}}
.kpi {{border: 1px solid #e6e6e6; border-radius: 12px; padding: 14px 18px; background: #ffffff; height: 100%;}}
.kpi-label {{color: {MUTED}; font-size: 0.85rem; margin-bottom: 4px;}}
.kpi-value {{color: {INK}; font-size: 1.6rem; font-weight: 700; line-height: 1.2;}}
.kpi-note {{color: {MUTED}; font-size: 0.78rem; margin-top: 2px;}}
.card {{border: 1px solid #e6e6e6; border-radius: 12px; padding: 18px 20px; background: #ffffff; height: 100%;}}
.card h4 {{margin: 0 0 6px 0; font-size: 1.05rem;}}
.card p {{color: {MUTED}; margin: 0; font-size: 0.93rem;}}
.tag {{display: inline-block; background: #eef4fc; color: {BLUE}; border-radius: 6px; padding: 2px 8px;
       font-size: 0.78rem; margin: 6px 6px 0 0;}}
[data-testid="stSidebar"] {{background: #f7f8fa;}}
</style>
""", unsafe_allow_html = True)


# ---------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------
@st.cache_data
def get_table(table):
    return load_data(table)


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


def kpi(col, label, value, note = ''):
    col.markdown(
        f'<div class="kpi"><div class="kpi-label">{label}</div>'
        f'<div class="kpi-value">{value}</div><div class="kpi-note">{note or "&nbsp;"}</div></div>',
        unsafe_allow_html = True,
    )


def card(col, title, text, tags = ()):
    tags_html = ''.join(f'<span class="tag">{t}</span>' for t in tags)
    col.markdown(f'<div class="card"><h4>{title}</h4><p>{text}</p>{tags_html}</div>', unsafe_allow_html = True)


def style(fig, height = 360, x_title = None, y_title = None):
    fig.update_layout(
        height = height, margin = dict(l = 10, r = 20, t = 10, b = 10),
        plot_bgcolor = 'white', paper_bgcolor = 'white',
        font = dict(color = INK, size = 13), hoverlabel = dict(bgcolor = 'white', font_size = 13),
        xaxis_title = x_title, yaxis_title = y_title, bargap = 0.4, showlegend = False,
    )
    fig.update_xaxes(gridcolor = GRID, zeroline = False, linecolor = '#d0d0d0', tickfont = dict(color = MUTED))
    fig.update_yaxes(gridcolor = GRID, zeroline = False, linecolor = '#d0d0d0', tickfont = dict(color = MUTED))
    return fig


def show(fig):
    st.plotly_chart(fig, width = 'stretch', config = {'displayModeBar': False})


def hbar(d, label, value, hover_value):
    fig = px.bar(d, x = value, y = label, orientation = 'h', custom_data = [hover_value])
    fig.update_traces(marker_color = BLUE, marker_line_width = 0,
                      hovertemplate = '<b>%{y}</b><br>%{customdata[0]}<extra></extra>')
    fig.update_yaxes(categoryorder = 'total ascending', title = None)
    return fig


def vbar(d, label, value, hover_value):
    fig = px.bar(d, x = label, y = value, custom_data = [hover_value])
    fig.update_traces(marker_color = BLUE, marker_line_width = 0,
                      hovertemplate = '<b>%{x}</b><br>%{customdata[0]}<extra></extra>')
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
    header('Car listings in Senegal',
           'Collect, store and explore the cars for sale on Dakar-Auto and Gaaraas.')

    da = get_table(TABLES['Dakar-Auto'])
    ga = get_table(TABLES['Gaaraas'])
    c1, c2, c3, c4 = st.columns(4)
    kpi(c1, 'Dakar-Auto listings', fmt_int(len(da)), 'cleaned, in the database')
    kpi(c2, 'Gaaraas listings', fmt_int(len(ga)), 'cleaned, in the database')
    kpi(c3, 'Brands', fmt_int(pd.concat([da.get('brand', pd.Series(dtype = str)),
                                         ga.get('brand', pd.Series(dtype = str))]).nunique()),
        'both sources')
    kpi(c4, 'Median price (Dakar-Auto)', fmt_money(da['price'].median()) if len(da) else '-', 'F CFA')

    st.write('')
    st.subheader('What you can do')
    a, b = st.columns(2)
    card(a, 'Scrape data', 'Choose a source and the pages to scrape. The app scrapes the real website live with '
         'Selenium, cleans the data and saves it in the SQL database.', ['Selenium', 'Live', 'SQLite'])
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
             'It does not use the data already stored for the dashboard.')
    st.markdown(
        '1. Choose the source: **Dakar-Auto** or **Gaaraas**.\n'
        '2. Choose the **first page** and the **number of pages** to scrape. Each page has about 20 cars.\n'
        '3. Leave **Save this scraping in the database** checked to keep the result in the tables '
        '`dakar_auto_live` or `gaaraas_live`, with the date and time of the scraping.\n'
        '4. Click **Start scraping**. A progress bar shows the page being scraped.\n'
        '5. At the end, you see the number of cars scraped, the time it took, the cleaned data and the data '
        'before cleaning, each with a button to download it as a CSV file.'
    )
    st.info('Scraping takes about 3 to 5 seconds per page. Start with 2 or 3 pages. '
            'The full Dakar-Auto site (2 780 pages) takes more than 2 hours: the data of the dashboard comes '
            'from one full scraping done in a notebook.', icon = ':material/schedule:')

    st.subheader('3. Dashboard')
    st.markdown(
        '1. Choose the source at the top of the page.\n'
        '2. Filter by **brand** (leave empty for all brands) and by **year** of the car.\n'
        '3. **Hide outliers** removes the prices outside 100 000 to 200 000 000 F CFA and the mileages '
        'under 100 km. These values are typing errors of the sellers.\n'
        '4. The cards at the top give the number of listings and the median price, mileage and year.\n'
        '5. The tabs show the charts by brand, by price and year, and by vehicle features. '
        'Move the mouse on a bar or a point to see its value.\n'
        '6. The **Data** tab shows the filtered table and a button to download it.'
    )

    st.subheader('4. Raw data')
    st.write('This page gives the data collected with the Web Scraper Chrome extension, without any cleaning. '
             'For each source you can see the number of rows, the first rows and download the full CSV file.')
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
    header('Scrape data', 'Scrape the real websites live with Selenium, then clean the new data.')

    with st.container(border = True):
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

    bar = st.progress(0, text = 'Starting the browser...')

    def progress(done, total, page):
        bar.progress(done / total, text = f'Scraping page {page} ({done} / {total})')

    t0 = time.time()
    scraped_at = datetime.now().strftime('%Y-%m-%d %H:%M:%S')
    try:
        if source == 'Dakar-Auto':
            df_raw = scrape_dakar_auto(int(nb_pages), progress, int(start_page))
            df_clean = clean_dakar_auto(df_raw)
        else:
            df_raw = scrape_gaaraas(int(nb_pages), progress, int(start_page))
            df_clean = clean_gaaraas(df_raw)
    except Exception as e:
        st.error(f'The scraping failed: {e}')
        return
    duration = time.time() - t0

    if df_raw.empty:
        st.warning('No listing was found on these pages.')
        return

    st.success(f'Scraped live from {source} on {scraped_at}, pages {int(start_page)} to {last_page}.',
               icon = ':material/check_circle:')
    c1, c2, c3 = st.columns(3)
    kpi(c1, 'Listings scraped', fmt_int(len(df_raw)), f'{int(nb_pages)} page(s)')
    kpi(c2, 'After cleaning', fmt_int(len(df_clean)), f'{fmt_int(len(df_raw) - len(df_clean))} duplicate(s) removed')
    kpi(c3, 'Time', f'{duration:.0f} s', f'{duration / int(nb_pages):.1f} s per page')

    if save:
        df_save = df_clean.copy()
        df_save['scraped_at'] = scraped_at
        total = save_data(df_save, LIVE_TABLES[source])
        st.caption(f'Saved in the table {LIVE_TABLES[source]} of the database '
                   f'({fmt_int(total)} rows scraped live in total).')

    st.write('')
    tab1, tab2 = st.tabs(['Cleaned data', 'Data before cleaning'])
    with tab1:
        config = {'image_url': st.column_config.ImageColumn('photo')} if 'image_url' in df_clean.columns else {}
        st.dataframe(df_clean, width = 'stretch', hide_index = True, column_config = config)
        st.download_button('Download the cleaned data (CSV)', to_csv(df_clean),
                           f'{TABLES[source]}_live_clean.csv', 'text/csv', icon = ':material/download:')
    with tab2:
        st.dataframe(df_raw, width = 'stretch', hide_index = True)
        st.download_button('Download the data before cleaning (CSV)', to_csv(df_raw),
                           f'{TABLES[source]}_live_raw.csv', 'text/csv', icon = ':material/download:')


# ---------------------------------------------------------------
# DASHBOARD
# ---------------------------------------------------------------
def dashboard_page():
    header('Dashboard', 'Cleaned data collected with Selenium and stored in the SQL database.')

    source = st.segmented_control('Source', ['Dakar-Auto', 'Gaaraas'], default = 'Dakar-Auto',
                                  required = True, key = 'dash_source')
    df = get_table(TABLES[source])
    if df.empty:
        st.warning('The database has no data for this source. Use the Scrape data page first.')
        return
    gearbox_col = 'transmission' if source == 'Dakar-Auto' else 'gearbox'

    # filters
    with st.container(border = True):
        f1, f2, f3 = st.columns([2, 2, 1.2])
        with f1:
            brands = sorted(df['brand'].dropna().unique())
            chosen_brands = st.multiselect('Brand', brands, placeholder = 'All brands')
        with f2:
            years = df['year'].dropna()
            years = years[years.between(1950, 2027)]
            year_min, year_max = int(years.min()), int(years.max())
            if year_min < year_max:
                year_range = st.slider('Year of the car', year_min, year_max, (year_min, year_max))
            else:
                year_range = (year_min, year_max)
        with f3:
            st.write('')
            exclude = st.toggle('Hide outliers', value = True,
                                help = 'Price outside 100 000 to 200 000 000 F CFA, mileage under 100 km')

    data = df.copy()
    if chosen_brands:
        data = data[data['brand'].isin(chosen_brands)]
    data = data[data['year'].between(year_range[0], year_range[1]) | data['year'].isna()]
    if exclude:
        data = data[data['price'].isna() | data['price'].between(100000, 200000000)]
        data = data[data['mileage'].isna() | (data['mileage'] >= 100)]
    if data.empty:
        st.warning('No listing matches these filters.')
        return

    # key numbers
    k1, k2, k3, k4, k5 = st.columns(5)
    kpi(k1, 'Listings', fmt_int(len(data)), f'out of {fmt_int(len(df))}')
    kpi(k2, 'Brands', fmt_int(data['brand'].nunique()))
    kpi(k3, 'Median price', fmt_money(data['price'].median()), 'F CFA')
    kpi(k4, 'Median mileage', fmt_int(data['mileage'].median()), 'km')
    kpi(k5, 'Median year', f"{data['year'].median():.0f}" if data['year'].notna().any() else '-')
    st.write('')

    tab1, tab2, tab3, tab4 = st.tabs(['Brands', 'Prices', 'Vehicle features', 'Data'])

    with tab1:
        c1, c2 = st.columns(2)
        with c1:
            st.markdown('**Top 10 brands by number of listings**')
            d = count_table(data, 'brand', 10)
            show(style(hbar(d, 'brand', 'listings', 'hover'), x_title = 'Number of listings'))
        with c2:
            st.markdown('**Median price of these 10 brands (F CFA)**')
            top = data['brand'].value_counts().head(10).index
            d = data[data['brand'].isin(top)].groupby('brand')['price'].median().dropna().reset_index()
            d['hover'] = d['price'].apply(lambda v: f'{fmt_int(v)} F CFA')
            show(style(hbar(d, 'brand', 'price', 'hover'), x_title = 'Median price (F CFA)'))
        st.markdown('**Top 15 models by number of listings**')
        d = (data.assign(car = data['brand'] + ' ' + data['model'].astype(str))
             ['car'].value_counts().head(15).reset_index())
        d.columns = ['car', 'listings']
        d['hover'] = d['listings'].apply(lambda v: f'{fmt_int(v)} listings')
        show(style(hbar(d, 'car', 'listings', 'hover'), height = 460, x_title = 'Number of listings'))

    with tab2:
        c1, c2 = st.columns(2)
        with c1:
            st.markdown('**Distribution of prices (F CFA)**')
            p = data['price'].dropna()
            p = p[p <= p.quantile(0.98)]
            fig = px.histogram(p, x = 'price', nbins = 40)
            fig.update_traces(marker_color = BLUE, marker_line_color = 'white', marker_line_width = 1,
                              hovertemplate = '%{x} F CFA<br>%{y} listings<extra></extra>')
            show(style(fig, x_title = 'Price (F CFA)', y_title = 'Number of listings'))
            st.caption('The 2 % most expensive cars are not shown, to keep the chart readable.')
        with c2:
            st.markdown('**Median price by year of the car (F CFA)**')
            d = data.dropna(subset = ['year', 'price']).groupby('year')['price'].median().reset_index()
            fig = px.line(d, x = 'year', y = 'price', markers = True)
            fig.update_traces(line_color = BLUE, line_width = 2, marker_size = 8,
                              hovertemplate = '<b>%{x}</b><br>%{y:,.0f} F CFA<extra></extra>')
            show(style(fig, x_title = 'Year', y_title = 'Median price (F CFA)'))
        st.markdown('**Number of listings by year of the car**')
        d = data['year'].dropna().astype(int).value_counts().sort_index().reset_index()
        d.columns = ['year', 'listings']
        d['hover'] = d['listings'].apply(lambda v: f'{fmt_int(v)} listings')
        show(style(vbar(d, 'year', 'listings', 'hover'), height = 320, x_title = 'Year',
                   y_title = 'Number of listings'))

    with tab3:
        c1, c2 = st.columns(2)
        with c1:
            st.markdown('**Listings by gearbox type**')
            d = count_table(data, gearbox_col)
            show(style(hbar(d, gearbox_col, 'listings', 'hover'), height = 260, x_title = 'Number of listings'))
        with c2:
            if source == 'Dakar-Auto':
                st.markdown('**Listings by fuel type**')
                d = count_table(data, 'fuel_type')
                show(style(hbar(d, 'fuel_type', 'listings', 'hover'), height = 260,
                           x_title = 'Number of listings'))
            else:
                st.markdown('**Listings by region of sale**')
                d = count_table(data, 'region', 10)
                show(style(hbar(d, 'region', 'listings', 'hover'), height = 260,
                           x_title = 'Number of listings'))
        if source == 'Dakar-Auto':
            c1, c2 = st.columns(2)
            with c1:
                st.markdown('**Listings by category**')
                d = count_table(data, 'category')
                show(style(hbar(d, 'category', 'listings', 'hover'), height = 300,
                           x_title = 'Number of listings'))
            with c2:
                st.markdown('**Listings by condition**')
                d = count_table(data, 'condition')
                show(style(hbar(d, 'condition', 'listings', 'hover'), height = 300,
                           x_title = 'Number of listings'))
        st.markdown('**Median price by gearbox type (F CFA)**')
        d = data.groupby(gearbox_col)['price'].median().dropna().reset_index()
        d['hover'] = d['price'].apply(lambda v: f'{fmt_int(v)} F CFA')
        show(style(hbar(d, gearbox_col, 'price', 'hover'), height = 200, x_title = 'Median price (F CFA)'))

    with tab4:
        st.caption(f'{fmt_int(len(data))} rows after the filters')
        config = {
            'price': st.column_config.NumberColumn('price (F CFA)', format = 'localized'),
            'mileage': st.column_config.NumberColumn('mileage (km)', format = 'localized'),
            'year': st.column_config.NumberColumn('year', format = '%d'),
        }
        if 'image_url' in data.columns:
            config['image_url'] = st.column_config.ImageColumn('photo')
        st.dataframe(data, width = 'stretch', hide_index = True, column_config = config, height = 480)
        st.download_button('Download the filtered data (CSV)', to_csv(data),
                           f'{TABLES[source]}_filtered.csv', 'text/csv', icon = ':material/download:')


# ---------------------------------------------------------------
# RAW DATA (WEB SCRAPER)
# ---------------------------------------------------------------
def raw_page():
    header('Raw data', 'Data collected with the Web Scraper Chrome extension, without cleaning.')
    for source, path in RAW_FILES.items():
        with st.container(border = True):
            st.subheader(source)
            if not os.path.exists(path):
                st.warning(f'File not found: {path}')
                continue
            df_raw = pd.read_csv(path)
            c1, c2, c3 = st.columns([1, 1, 2])
            kpi(c1, 'Rows', fmt_int(df_raw.shape[0]))
            kpi(c2, 'Columns', fmt_int(df_raw.shape[1]))
            with c3:
                st.write('')
                st.download_button(f'Download {os.path.basename(path)}', to_csv(df_raw),
                                   os.path.basename(path), 'text/csv', key = source,
                                   type = 'primary', icon = ':material/download:')
            st.write('')
            st.dataframe(df_raw.head(20), width = 'stretch', hide_index = True)
            st.caption('First 20 rows')


# ---------------------------------------------------------------
# EVALUATION FORMS
# ---------------------------------------------------------------
def forms_page():
    header('Evaluation forms', 'Give your opinion on the application. It takes about 5 to 10 minutes.')
    c1, c2 = st.columns(2)
    with c1:
        with st.container(border = True):
            st.markdown('**Kobo**')
            st.caption('Form on KoboToolbox')
            st.link_button('Open the Kobo form', KOBO_URL, type = 'primary', icon = ':material/open_in_new:')
    with c2:
        with st.container(border = True):
            st.markdown('**Google Forms**')
            st.caption('Form on Google Forms')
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

nav = st.navigation({'Overview': [home, guide], 'Data': [scrape, dashboard, raw], 'Feedback': [forms]})
st.sidebar.caption('Data Collection, final project\n\nYOBARA DANGMO Axel Junior')
nav.run()
