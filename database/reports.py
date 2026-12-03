from datetime import timedelta

from database.connection import run_query


def _range(start, end):
    """Return (start, end+1 day) so the whole end date is included."""
    return start, end + timedelta(days=1)


def get_summary(start, end):
    s, e = _range(start, end)
    rows = run_query(
        """SELECT COUNT(*) AS bills,
                  COALESCE(SUM(total_amount), 0) AS revenue,
                  COALESCE(AVG(total_amount), 0) AS avg_bill
           FROM sales
           WHERE sale_date >= %s AND sale_date < %s""",
        (s, e),
    )
    return rows[0]


def get_units_sold(start, end):
    s, e = _range(start, end)
    rows = run_query(
        """SELECT COALESCE(SUM(si.quantity), 0) AS units
           FROM sale_items si
           JOIN sales sa ON si.sale_id = sa.sale_id
           WHERE sa.sale_date >= %s AND sa.sale_date < %s""",
        (s, e),
    )
    return int(rows[0]["units"])


def get_daily_sales(start, end):
    s, e = _range(start, end)
    return run_query(
        """SELECT DATE(sale_date) AS day,
                  COUNT(*) AS bills,
                  SUM(total_amount) AS revenue
           FROM sales
           WHERE sale_date >= %s AND sale_date < %s
           GROUP BY DATE(sale_date)
           ORDER BY day""",
        (s, e),
    )


def get_monthly_sales(year):
    return run_query(
        """SELECT DATE_FORMAT(sale_date, '%%Y-%%m') AS month,
                  COUNT(*) AS bills,
                  SUM(total_amount) AS revenue
           FROM sales
           WHERE YEAR(sale_date) = %s
           GROUP BY DATE_FORMAT(sale_date, '%%Y-%%m')
           ORDER BY month""",
        (year,),
    )


def get_sales_years():
    rows = run_query("SELECT DISTINCT YEAR(sale_date) AS yr FROM sales ORDER BY yr DESC")
    return [r["yr"] for r in rows]


def get_top_medicines(start, end, limit=10):
    s, e = _range(start, end)
    return run_query(
        """SELECT m.name,
                  SUM(si.quantity) AS units,
                  SUM(si.quantity * si.price) AS revenue
           FROM sale_items si
           JOIN sales sa ON si.sale_id = sa.sale_id
           JOIN medicines m ON si.medicine_id = m.medicine_id
           WHERE sa.sale_date >= %s AND sa.sale_date < %s
           GROUP BY m.medicine_id, m.name
           ORDER BY units DESC
           LIMIT %s""",
        (s, e, limit),
    )


def get_sales_by_category(start, end):
    s, e = _range(start, end)
    return run_query(
        """SELECT COALESCE(m.category, 'Uncategorised') AS category,
                  SUM(si.quantity) AS units,
                  SUM(si.quantity * si.price) AS revenue
           FROM sale_items si
           JOIN sales sa ON si.sale_id = sa.sale_id
           JOIN medicines m ON si.medicine_id = m.medicine_id
           WHERE sa.sale_date >= %s AND sa.sale_date < %s
           GROUP BY COALESCE(m.category, 'Uncategorised')
           ORDER BY revenue DESC""",
        (s, e),
    )


def get_bills(start, end):
    s, e = _range(start, end)
    return run_query(
        """SELECT sa.sale_id, sa.sale_date, sa.total_amount,
                  COALESCE(c.name, 'Walk-in') AS customer
           FROM sales sa
           LEFT JOIN customers c ON sa.customer_id = c.customer_id
           WHERE sa.sale_date >= %s AND sa.sale_date < %s
           ORDER BY sa.sale_id DESC""",
        (s, e),
    )