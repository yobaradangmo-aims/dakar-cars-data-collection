import os
import pandas as pd
import plotly.express as px
import streamlit as st

from scraper import scrape_dakar_auto, scrape_gaaraas, clean_dakar_auto, clean_gaaraas
from database import save_data, load_data, TABLES

# ---------------------------------------------------------------
# Links of the two evaluation forms
# ---------------------------------------------------------------
KOBO_URL = 'https://ee.kobotoolbox.org/x/dGD55eEr'
GOOGLE_FORM_URL = 'https://docs.google.com/forms/d/e/1FAIpQLSfxmZm5gDR4w045m8EOsWxW-cq7pYc6OcY-4cZZhaN18IyZBw/viewform'

# raw data obtained with the no-code Web Scraper extension
RAW_FILES = {
    'Dakar-Auto': 'data/raw/dakar_auto_webscraper.csv',
    'Gaaraas': 'data/raw/gaaraas_webscraper.csv',
}
MAX_PAGES = {'Dakar-Auto': 2780, 'Gaaraas': 100}
COLOR = '#257de0'

st.set_page_config(page_title='Car Listings Senegal', page_icon='🚗', layout='wide')


@st.cache_data
def get_table(table):
    return load_data(table)


def to_csv(df):
    return df.to_csv(index = False).encode('utf-8')


# ---------------------------------------------------------------
# Sidebar menu
# ---------------------------------------------------------------
st.sidebar.title('Car Listings Senegal')
page = st.sidebar.radio(
    'Menu',
    ['Home', 'User guide', 'Scrape data', 'Download raw data (Web Scraper)', 'Dashboard', 'Evaluation forms']
)
st.sidebar.caption('Final Exam Project, Data Collection. YOBARA DANGMO Axel Junior')


# ---------------------------------------------------------------
# HOME
# ---------------------------------------------------------------
if page == 'Home':
    st.title('Car listings in Senegal')
    st.write(
        'This application collects car listings from two websites, stores them in a SQL '
        'database and shows them in a dashboard.'
    )
    col1, col2 = st.columns(2)
    with col1:
        st.subheader('Source 1: Dakar-Auto')
        st.write('[dakar-auto.com/senegal/voitures-4](https://dakar-auto.com/senegal/voitures-4?&page=1)')
        st.write('Brand, model, year, condition, price, mileage, transmission, fuel type, owner, image URL, category.')
    with col2:
        st.subheader('Source 2: Gaaraas')
        st.write('[gaaraas.com/fr/users/dakar-auto](https://www.gaaraas.com/fr/users/dakar-auto?page=1)')
        st.write('Brand, model, year, price, mileage, gearbox type, region of sale.')
    st.subheader('What you can do')
    st.write('**Scrape data**: collect and clean the listings of several pages with Selenium, then save them in the database.')
    st.write('**Download raw data**: download the uncleaned data obtained with the Web Scraper extension.')
    st.write('**Dashboard**: explore the cleaned data stored in the database.')
    st.write('**Evaluation forms**: give your opinion on the application (Kobo or Google Forms).')


# ---------------------------------------------------------------
# USER GUIDE (project instructions)
# ---------------------------------------------------------------
elif page == 'User guide':
    st.title('User guide')
    st.header('Final Exam Project: Data Collection')
    st.write('*Web scraping, data cleaning and deployment of a Streamlit application*')

    st.subheader('1. Project overview')
    st.write(
        'This individual exam project covers data collection through web scraping, data cleaning, '
        'and the deployment of an application that can scrape, visualize and evaluate the collected data. '
        'It relies on two distinct data sources, described below.'
    )
    st.write(
        'This work is strictly individual. Any similarity in code or content between two students '
        'will be treated as plagiarism and penalized accordingly.'
    )

    st.subheader('2. Data sources')
    st.markdown('**2.1 Source 1: Dakar-Auto (cars for sale in Senegal)**')
    st.write('https://dakar-auto.com/senegal/voitures-4?&page=1')
    st.write('Pagination: all available pages of the listings, from page 1 to the last page.')
    st.write('Variables to extract:')
    st.table(pd.DataFrame({
        'Variable': ['V1', 'V2', 'V3', 'V4', 'V5', 'V6', 'V7', 'V8', 'V9', 'V10', 'V11'],
        'Description': ['Brand (make)', 'Model', 'Year', 'Condition (used, new, ...)', 'Price', 'Mileage',
                        'Transmission', 'Fuel type', 'Owner (seller)', 'Image URL',
                        'Vehicle category (4x4s & SUVs, ...)'],
    }).set_index('Variable'))
    st.markdown('**2.2 Source 2: Gaaraas (Dakar car listings)**')
    st.write('https://www.gaaraas.com/fr/users/dakar-auto?page=2')
    st.write('Pagination: 100 pages, starting from page 1.')
    st.write('Variables to extract:')
    st.table(pd.DataFrame({
        'Variable': ['V1', 'V2', 'V3', 'V4', 'V5', 'V6', 'V7'],
        'Description': ['Brand (make)', 'Model', 'Year', 'Price', 'Mileage', 'Gearbox type', 'Region of sale'],
    }).set_index('Variable'))

    st.subheader('3. Tasks')
    st.write('The following tasks must be completed for each of the two data sources presented above.')
    st.markdown('**3.1 Scraping and cleaning (coding)**')
    st.write('Scrape and clean the data across all the specified pages, using Selenium only. '
             'The use of BeautifulSoup is not allowed for this part.')
    st.markdown('**3.2 Scraping without cleaning (no-code)**')
    st.write('Scrape the raw data, without cleaning it, across all the specified pages, '
             'using the no-code tool Web Scraper (Chrome extension).')
    st.markdown('**3.3 Streamlit application**')
    st.write('Build and deploy a Streamlit application that allows users to:')
    st.markdown(
        '- scrape data across multiple pages;\n'
        '- download the raw (uncleaned) data obtained with the no-code Web Scraper tool;\n'
        '- view a dashboard of the cleaned data obtained with Selenium;\n'
        '- access the two evaluation forms for the application (Kobo and Google Forms).'
    )
    st.markdown('**3.4 Database**')
    st.write('Create a SQL database connected to the application to store the collected data '
             '(one table per data source, or a schema suited to both sources).')
    st.markdown('**3.5 Evaluation forms**')
    st.write('Create two versions of the application evaluation form: one on Kobo and the other on Google Forms. '
             'The questions, sections, field types and conditional logic to reproduce are detailed in the '
             'specification document provided separately. Both forms must be accessible directly from the deployed application.')

    st.subheader('4. Requirements')
    st.markdown(
        '- Stay as close as possible to what was covered in class, especially for the coding-based scraping.\n'
        '- Strictly individual work: zero tolerance for plagiarism between students.'
    )

    st.subheader('5. Deliverables')
    st.markdown(
        '- Link to the deployed application.\n'
        '- Link to the GitHub repository.\n'
        '- Link to a 10-minute video recording, structured as follows: 8 minutes explaining the code, '
        '2 minutes demonstrating the application.'
    )

    st.subheader('6. Submission date')
    st.write('Friday, December 11, 2026')
    st.write('Link for the submission: '
             'https://docs.google.com/forms/d/e/1FAIpQLSd4STAPEh_3hPm95D_SDd7Mzd-gcFI-8cfy1sT9YfljyZpsTA/viewform?usp=header')


# ---------------------------------------------------------------
# SCRAPE DATA
# ---------------------------------------------------------------
elif page == 'Scrape data':
    st.title('Scrape data over multiple pages')
    st.write('The data is collected with Selenium, cleaned, then added to the SQL database.')

    source = st.selectbox('Source', ['Dakar-Auto', 'Gaaraas'])
    nb_pages = st.number_input(
        'Number of pages to scrape', min_value = 1, max_value = MAX_PAGES[source], value = 2, step = 1
    )
    save = st.checkbox('Save the cleaned data in the database', value = True)

    if st.button('Start scraping', type = 'primary'):
        bar = st.progress(0, text = 'Starting the browser...')

        def progress(index_page, total):
            bar.progress(index_page / total, text = f'Page {index_page} / {total}')

        try:
            with st.spinner('Scraping in progress...'):
                if source == 'Dakar-Auto':
                    df_raw = scrape_dakar_auto(int(nb_pages), progress)
                    df_clean = clean_dakar_auto(df_raw)
                else:
                    df_raw = scrape_gaaraas(int(nb_pages), progress)
                    df_clean = clean_gaaraas(df_raw)
        except Exception as e:
            st.error(f'The scraping failed: {e}')
            st.stop()

        if df_raw.empty:
            st.warning('No listing was found on these pages.')
            st.stop()

        st.success(f'{len(df_raw)} listings scraped, {len(df_clean)} after cleaning.')
        if save:
            total = save_data(df_clean, TABLES[source])
            get_table.clear()
            st.info(f'Data saved in the table "{TABLES[source]}" of the database ({total} rows in total).')

        tab1, tab2 = st.tabs(['Cleaned data', 'Data before cleaning'])
        with tab1:
            st.dataframe(df_clean, width = 'stretch')
            st.download_button('Download the cleaned data (CSV)', to_csv(df_clean),
                               f'{TABLES[source]}_clean.csv', 'text/csv')
        with tab2:
            st.dataframe(df_raw, width = 'stretch')
            st.download_button('Download the data before cleaning (CSV)', to_csv(df_raw),
                               f'{TABLES[source]}_selenium_raw.csv', 'text/csv')


# ---------------------------------------------------------------
# DOWNLOAD RAW DATA (WEB SCRAPER)
# ---------------------------------------------------------------
elif page == 'Download raw data (Web Scraper)':
    st.title('Raw data (Web Scraper, no-code)')
    st.write('These files were obtained with the Web Scraper Chrome extension. They are not cleaned.')

    for source, path in RAW_FILES.items():
        st.subheader(source)
        if os.path.exists(path):
            df_raw = pd.read_csv(path)
            st.write(f'{df_raw.shape[0]} rows, {df_raw.shape[1]} columns')
            st.dataframe(df_raw.head(20), width = 'stretch')
            st.download_button(f'Download {os.path.basename(path)}', to_csv(df_raw),
                               os.path.basename(path), 'text/csv', key = source)
        else:
            st.warning(f'File not found: {path}')


# ---------------------------------------------------------------
# DASHBOARD
# ---------------------------------------------------------------
elif page == 'Dashboard':
    st.title('Dashboard of the cleaned data')
    source = st.selectbox('Source', ['Dakar-Auto', 'Gaaraas'])
    df = get_table(TABLES[source])

    if df.empty:
        st.warning('The database has no data for this source. Use the "Scrape data" page first.')
        st.stop()

    gearbox_col = 'transmission' if source == 'Dakar-Auto' else 'gearbox'

    # filters in one row
    f1, f2, f3 = st.columns([2, 2, 1])
    with f1:
        brands = sorted(df['brand'].dropna().unique())
        chosen_brands = st.multiselect('Brand', brands, placeholder = 'All brands')
    with f2:
        years = df['year'].dropna()
        year_min, year_max = int(years.min()), int(years.max())
        if year_min < year_max:
            year_range = st.slider('Year', year_min, year_max, (max(year_min, 1990), year_max))
        else:
            year_range = (year_min, year_max)
    with f3:
        st.write('')
        exclude = st.checkbox('Hide extreme values', value = True,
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
        st.stop()

    # key numbers
    k1, k2, k3, k4 = st.columns(4)
    k1.metric('Listings', f'{len(data):,}'.replace(',', ' '))
    k2.metric('Median price (F CFA)', f'{data["price"].median():,.0f}'.replace(',', ' '))
    k3.metric('Median mileage (km)', f'{data["mileage"].median():,.0f}'.replace(',', ' '))
    k4.metric('Median year', f'{data["year"].median():.0f}')

    def bar_chart(d, x, y, title, x_title, y_title, horizontal = False):
        if horizontal:
            fig = px.bar(d, x = y, y = x, orientation = 'h', title = title)
            fig.update_layout(yaxis = {'categoryorder': 'total ascending', 'title': x_title}, xaxis_title = y_title)
        else:
            fig = px.bar(d, x = x, y = y, title = title)
            fig.update_layout(xaxis_title = x_title, yaxis_title = y_title)
        fig.update_traces(marker_color = COLOR, marker_line_width = 0)
        fig.update_layout(height = 380, margin = dict(l = 10, r = 10, t = 50, b = 10), bargap = 0.25)
        return fig

    c1, c2 = st.columns(2)
    with c1:
        top = data['brand'].value_counts().head(10).reset_index()
        top.columns = ['brand', 'listings']
        st.plotly_chart(bar_chart(top, 'brand', 'listings', 'Top 10 brands by number of listings',
                                  'Brand', 'Number of listings', horizontal = True), width = 'stretch')
    with c2:
        top_brands = data['brand'].value_counts().head(10).index
        med = (data[data['brand'].isin(top_brands)].groupby('brand')['price'].median()
               .dropna().reset_index())
        st.plotly_chart(bar_chart(med, 'brand', 'price', 'Median price of the top 10 brands (F CFA)',
                                  'Brand', 'Median price (F CFA)', horizontal = True), width = 'stretch')

    c3, c4 = st.columns(2)
    with c3:
        per_year = data['year'].dropna().astype(int).value_counts().sort_index().reset_index()
        per_year.columns = ['year', 'listings']
        st.plotly_chart(bar_chart(per_year, 'year', 'listings', 'Number of listings by year of the car',
                                  'Year', 'Number of listings'), width = 'stretch')
    with c4:
        med_year = data.dropna(subset = ['year', 'price']).groupby('year')['price'].median().reset_index()
        fig = px.line(med_year, x = 'year', y = 'price', markers = True, title = 'Median price by year of the car (F CFA)')
        fig.update_traces(line_color = COLOR, line_width = 2, marker_size = 8)
        fig.update_layout(height = 380, margin = dict(l = 10, r = 10, t = 50, b = 10),
                          xaxis_title = 'Year', yaxis_title = 'Median price (F CFA)')
        st.plotly_chart(fig, width = 'stretch')

    c5, c6 = st.columns(2)
    with c5:
        g = data[gearbox_col].value_counts().reset_index()
        g.columns = [gearbox_col, 'listings']
        st.plotly_chart(bar_chart(g, gearbox_col, 'listings', 'Listings by gearbox type',
                                  'Gearbox', 'Number of listings'), width = 'stretch')
    with c6:
        other_col = 'fuel_type' if source == 'Dakar-Auto' else 'region'
        other_title = 'Listings by fuel type' if source == 'Dakar-Auto' else 'Listings by region of sale'
        o = data[other_col].value_counts().head(10).reset_index()
        o.columns = [other_col, 'listings']
        st.plotly_chart(bar_chart(o, other_col, 'listings', other_title,
                                  other_col.replace('_', ' ').capitalize(), 'Number of listings'),
                        width = 'stretch')

    if source == 'Dakar-Auto':
        c7, c8 = st.columns(2)
        with c7:
            cat = data['category'].value_counts().reset_index()
            cat.columns = ['category', 'listings']
            st.plotly_chart(bar_chart(cat, 'category', 'listings', 'Listings by category',
                                      'Category', 'Number of listings', horizontal = True), width = 'stretch')
        with c8:
            cond = data['condition'].value_counts().reset_index()
            cond.columns = ['condition', 'listings']
            st.plotly_chart(bar_chart(cond, 'condition', 'listings', 'Listings by condition',
                                      'Condition', 'Number of listings'), width = 'stretch')

    with st.expander('See the filtered data'):
        st.dataframe(data, width = 'stretch')
        st.download_button('Download the filtered data (CSV)', to_csv(data),
                           f'{TABLES[source]}_filtered.csv', 'text/csv')


# ---------------------------------------------------------------
# EVALUATION FORMS
# ---------------------------------------------------------------
elif page == 'Evaluation forms':
    st.title('Evaluate the application')
    st.write('Your answers help to improve the application. Choose one of the two versions of the form.')
    b1, b2 = st.columns(2)
    b1.link_button('Open the form on Kobo', KOBO_URL, width = 'stretch')
    b2.link_button('Open the form on Google Forms', GOOGLE_FORM_URL, width = 'stretch')

    tab1, tab2 = st.tabs(['Kobo', 'Google Forms'])
    with tab1:
        st.iframe(KOBO_URL, height = 800)
    with tab2:
        sep = '&' if '?' in GOOGLE_FORM_URL else '?'
        st.iframe(GOOGLE_FORM_URL + sep + 'embedded=true', height = 800)
