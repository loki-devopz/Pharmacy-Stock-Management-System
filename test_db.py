from database.connection import get_connection, run_query


def main():
    conn = get_connection()
    print("Connected to MySQL:", conn.server_info)
    conn.close()

    for table in ("suppliers", "medicines", "customers", "sales", "sale_items"):
        rows = run_query(f"SELECT COUNT(*) AS cnt FROM {table}")
        print(f"{table}: {rows[0]['cnt']} rows")


if __name__ == "__main__":
    main()
