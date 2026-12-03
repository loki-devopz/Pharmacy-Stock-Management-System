from mysql.connector import Error

from database.connection import run_query


def get_all_medicines():
    """Return all medicines joined with their supplier name."""
    return run_query(
        """SELECT m.medicine_id,
                  m.name,
                  m.category,
                  m.price,
                  m.quantity,
                  m.reorder_level,
                  m.expiry_date,
                  m.supplier_id,
                  s.name AS supplier
           FROM medicines m
           LEFT JOIN suppliers s ON m.supplier_id = s.supplier_id
           ORDER BY m.name"""
    )


def get_medicine(medicine_id):
    """Return a single medicine record by ID, or None."""
    rows = run_query(
        """SELECT medicine_id, name, category, price, quantity,
                  reorder_level, expiry_date, supplier_id
           FROM medicines
           WHERE medicine_id = %s""",
        (medicine_id,),
    )
    return rows[0] if rows else None


def add_medicine(name, category, price, quantity, reorder_level, expiry_date, supplier_id):
    """Insert a new medicine and return its medicine_id."""
    return run_query(
        """INSERT INTO medicines
               (name, category, price, quantity, reorder_level, expiry_date, supplier_id)
           VALUES (%s, %s, %s, %s, %s, %s, %s)""",
        (name, category, price, quantity, reorder_level, expiry_date, supplier_id),
        fetch=False,
    )


def update_medicine(
    medicine_id, name, category, price, quantity, reorder_level, expiry_date, supplier_id
):
    """Update an existing medicine record."""
    run_query(
        """UPDATE medicines
           SET name = %s,
               category = %s,
               price = %s,
               quantity = %s,
               reorder_level = %s,
               expiry_date = %s,
               supplier_id = %s
           WHERE medicine_id = %s""",
        (name, category, price, quantity, reorder_level, expiry_date, supplier_id, medicine_id),
        fetch=False,
    )


def add_stock(medicine_id, qty):
    """Increase stock quantity for a medicine."""
    run_query(
        "UPDATE medicines SET quantity = quantity + %s WHERE medicine_id = %s",
        (qty, medicine_id),
        fetch=False,
    )


def delete_medicine(medicine_id):
    """Delete a medicine if it has no recorded sales. Returns (ok, message)."""
    refs = run_query(
        "SELECT COUNT(*) AS cnt FROM sale_items WHERE medicine_id = %s",
        (medicine_id,),
    )
    if refs and refs[0]["cnt"] > 0:
        return False, "Cannot delete: this medicine appears in past bills."
    try:
        run_query("DELETE FROM medicines WHERE medicine_id = %s", (medicine_id,), fetch=False)
        return True, "Medicine deleted ✅"
    except Error as e:
        return False, f"Delete failed: {e}"
