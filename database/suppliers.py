from mysql.connector import Error

from database.connection import run_query


def get_all_suppliers():
    """Return all suppliers ordered by name."""
    return run_query(
        "SELECT supplier_id, name, phone, address FROM suppliers ORDER BY name"
    )


def get_supplier_stats():
    """Return suppliers with medicine count and total stock value."""
    return run_query(
        """SELECT s.supplier_id,
                  s.name,
                  s.phone,
                  s.address,
                  COUNT(m.medicine_id) AS medicines,
                  COALESCE(SUM(m.price * m.quantity), 0) AS stock_value
           FROM suppliers s
           LEFT JOIN medicines m ON s.supplier_id = m.supplier_id
           GROUP BY s.supplier_id, s.name, s.phone, s.address
           ORDER BY s.name"""
    )


def get_supplier_medicines(supplier_id):
    """Return medicines supplied by a specific supplier."""
    return run_query(
        """SELECT name, category, quantity, reorder_level, expiry_date
           FROM medicines
           WHERE supplier_id = %s
           ORDER BY name""",
        (supplier_id,),
    )


def get_supplier(supplier_id):
    """Return a single supplier by ID, or None."""
    rows = run_query(
        "SELECT supplier_id, name, phone, address FROM suppliers WHERE supplier_id = %s",
        (supplier_id,),
    )
    return rows[0] if rows else None


def add_supplier(name, phone, address):
    """Insert a new supplier and return its supplier_id."""
    return run_query(
        "INSERT INTO suppliers (name, phone, address) VALUES (%s, %s, %s)",
        (name, phone, address),
        fetch=False,
    )


def update_supplier(supplier_id, name, phone, address):
    """Update an existing supplier."""
    run_query(
        "UPDATE suppliers SET name = %s, phone = %s, address = %s WHERE supplier_id = %s",
        (name, phone, address, supplier_id),
        fetch=False,
    )


def delete_supplier(supplier_id):
    """Delete a supplier if no medicines reference it. Returns (ok, message)."""
    refs = run_query(
        "SELECT COUNT(*) AS cnt FROM medicines WHERE supplier_id = %s",
        (supplier_id,),
    )
    if refs and refs[0]["cnt"] > 0:
        return False, "Cannot delete: medicines are linked to this supplier."
    try:
        run_query("DELETE FROM suppliers WHERE supplier_id = %s", (supplier_id,), fetch=False)
        return True, "Supplier deleted ✅"
    except Error as e:
        return False, f"Delete failed: {e}"
