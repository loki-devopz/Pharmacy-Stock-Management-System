from datetime import date
from decimal import Decimal

from mysql.connector import Error

from database.connection import get_connection, run_query


class BillingError(Exception):
    """Business-rule error: not enough stock, expired medicine, empty cart..."""


# ---------- medicines available for billing ----------
def get_sellable_medicines():
    """Only medicines that are in stock and not expired."""
    query = """
        SELECT medicine_id, name, price, quantity, expiry_date
        FROM medicines
        WHERE quantity > 0 AND expiry_date >= CURDATE()
        ORDER BY name
    """
    return run_query(query)


# ---------- create a bill ----------
def create_sale(items, customer_name=None, customer_phone=None):
    """
    items: list of {"medicine_id": int, "quantity": int}
    Returns the new sale_id. Raises BillingError if anything is wrong.
    Everything happens in ONE transaction: either the whole bill is saved
    and stock reduced, or nothing changes.
    """
    # merge duplicate medicines (same medicine added twice in the cart)
    merged = {}
    for it in items:
        qty = int(it["quantity"])
        if qty > 0:
            mid = it["medicine_id"]
            merged[mid] = merged.get(mid, 0) + qty
    if not merged:
        raise BillingError("Cart empty. Oru medicine ah add pannunga.")

    conn = get_connection()
    try:
        conn.start_transaction()
        cur = conn.cursor(dictionary=True)

        # --- customer (optional) ---
        customer_id = None
        name = (customer_name or "").strip()
        phone = (customer_phone or "").strip()
        if name or phone:
            if phone:
                cur.execute(
                    "SELECT customer_id FROM customers WHERE phone = %s LIMIT 1", (phone,)
                )
                row = cur.fetchone()
                if row:
                    customer_id = row["customer_id"]
            if customer_id is None:
                cur.execute(
                    "INSERT INTO customers (name, phone) VALUES (%s, %s)",
                    (name or "Walk-in", phone or None),
                )
                customer_id = cur.lastrowid

        # --- sale header ---
        cur.execute(
            "INSERT INTO sales (customer_id, total_amount) VALUES (%s, 0)", (customer_id,)
        )
        sale_id = cur.lastrowid

        # --- items (sorted ids = same lock order every time, avoids deadlocks) ---
        total = Decimal("0")
        for mid in sorted(merged):
            qty = merged[mid]

            # FOR UPDATE locks the row so two bills can't sell the same last stock
            cur.execute(
                """SELECT name, price, quantity, expiry_date
                   FROM medicines WHERE medicine_id = %s FOR UPDATE""",
                (mid,),
            )
            med = cur.fetchone()

            if not med:
                raise BillingError(f"Medicine ID {mid} kidaikkala.")
            if med["expiry_date"] < date.today():
                raise BillingError(f"'{med['name']}' expire aagiduchu. Sell panna koodathu.")
            if med["quantity"] < qty:
                raise BillingError(
                    f"'{med['name']}' ku stock pothaadhu. "
                    f"Available: {med['quantity']}, venum: {qty}."
                )

            cur.execute(
                """INSERT INTO sale_items (sale_id, medicine_id, quantity, price)
                   VALUES (%s, %s, %s, %s)""",
                (sale_id, mid, qty, med["price"]),
            )
            cur.execute(
                "UPDATE medicines SET quantity = quantity - %s WHERE medicine_id = %s",
                (qty, mid),
            )
            total += med["price"] * qty

        cur.execute(
            "UPDATE sales SET total_amount = %s WHERE sale_id = %s", (total, sale_id)
        )
        conn.commit()
        return sale_id

    except BillingError:
        conn.rollback()
        raise
    except Error as e:
        conn.rollback()
        raise BillingError(f"Database error: {e}")
    finally:
        conn.close()


# ---------- read bills ----------
def get_bill(sale_id):
    """Return {"header": {...}, "items": [...]} or None."""
    header = run_query(
        """SELECT s.sale_id, s.sale_date, s.total_amount,
                  COALESCE(c.name, 'Walk-in') AS customer, c.phone
           FROM sales s
           LEFT JOIN customers c ON s.customer_id = c.customer_id
           WHERE s.sale_id = %s""",
        (sale_id,),
    )
    if not header:
        return None

    items = run_query(
        """SELECT m.name, si.quantity, si.price, si.quantity * si.price AS amount
           FROM sale_items si
           JOIN medicines m ON si.medicine_id = m.medicine_id
           WHERE si.sale_id = %s
           ORDER BY m.name""",
        (sale_id,),
    )
    return {"header": header[0], "items": items}


def get_recent_sales(limit=10):
    return run_query(
        """SELECT s.sale_id, s.sale_date, s.total_amount,
                  COALESCE(c.name, 'Walk-in') AS customer
           FROM sales s
           LEFT JOIN customers c ON s.customer_id = c.customer_id
           ORDER BY s.sale_id DESC
           LIMIT %s""",
        (limit,),
    )