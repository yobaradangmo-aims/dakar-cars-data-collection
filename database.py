# SQL database (SQLite) connected to the application
import sqlite3
import pandas as pd

DB_PATH = 'data/cars.db'
TABLES = {'Dakar-Auto': 'dakar_auto', 'Gaaraas': 'gaaraas'}
# tables for the data scraped live from the application
LIVE_TABLES = {'Dakar-Auto': 'dakar_auto_live', 'Gaaraas': 'gaaraas_live'}


def save_data(df, table):
    # add the new data to the table, then remove the duplicates
    conn = sqlite3.connect(DB_PATH)
    try:
        old = pd.read_sql_query(f'SELECT * FROM {table}', conn)
    except Exception:
        old = pd.DataFrame()
    df_all = pd.concat([old, df], axis = 0).drop_duplicates().reset_index(drop = True)
    df_all.to_sql(table, conn, index = False, if_exists = 'replace')
    conn.close()
    return len(df_all)


def load_data(table):
    conn = sqlite3.connect(DB_PATH)
    try:
        df = pd.read_sql_query(f'SELECT * FROM {table}', conn)
    except Exception:
        df = pd.DataFrame()
    conn.close()
    return df
