import pymysql

import config


def get_connection(cursorclass=pymysql.cursors.DictCursor):
    """A new connection. Rows are dicts by default; pass
    pymysql.cursors.Cursor for tuples (pandas.read_sql needs tuple rows)."""
    return pymysql.connect(
        host=config.DB_HOST,
        port=config.DB_PORT,
        user=config.DB_USER,
        password=config.DB_PASSWORD,
        database=config.DB_NAME,
        cursorclass=cursorclass,
    )
