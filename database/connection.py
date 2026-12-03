import mysql.connector

try:
    from config import DB_CONFIG
except ImportError as exc:
    raise ConnectionError(
        "config.py not found. Copy config.example.py to config.py and enter your MySQL credentials."
    ) from exc


def get_connection():
    """Return a new MySQL connection using DB_CONFIG."""
    return mysql.connector.connect(**DB_CONFIG)


def run_query(query, params=None, fetch=True):
    """Execute a parameterised SQL query and return rows (if fetch=True) or lastrowid."""
    conn = get_connection()
    cur = conn.cursor(dictionary=True)
    try:
        cur.execute(query, params or ())
        if fetch:
            return cur.fetchall()
        conn.commit()
        return cur.lastrowid
    finally:
        cur.close()
        conn.close()
