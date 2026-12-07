import ssl

import pymysql

import config


def get_connection(cursorclass=pymysql.cursors.DictCursor):
    """A new connection. Rows are dicts by default; pass
    pymysql.cursors.Cursor for tuples (pandas.read_sql needs tuple rows)."""
    tls = {}
    if config.DB_SSL:
        # Verifies the server's certificate and host name. With no DB_SSL_CA,
        # the system's trusted CA certificates are used.
        tls = {"ssl": ssl.create_default_context(cafile=config.DB_SSL_CA)}
    return pymysql.connect(
        host=config.DB_HOST,
        port=config.DB_PORT,
        user=config.DB_USER,
        password=config.DB_PASSWORD,
        database=config.DB_NAME,
        cursorclass=cursorclass,
        **tls,
    )
