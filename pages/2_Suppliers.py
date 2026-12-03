from datetime import date

import pandas as pd
import streamlit as st
from mysql.connector import Error

from database import suppliers

st.set_page_config(page_title="Suppliers", page_icon="🚚", layout="wide")
st.title("🚚 Suppliers")

if "msg" in st.session_state:
    st.success(st.session_state.pop("msg"))

# ---------- load data ----------
try:
    stats = suppliers.get_supplier_stats()
except (ConnectionError, Error) as e:
    st.error(f"⚠️ Database problem: {e}")
    st.stop()


def valid_phone(p):
    """Empty is allowed; otherwise 10 to 15 digits."""
    return p == "" or (p.isdigit() and 10 <= len(p) <= 15)


# ---------- summary ----------
c1, c2 = st.columns(2)
c1.metric("Total suppliers", len(stats))
c2.metric("Total stock value", f"₹ {sum(float(s['stock_value']) for s in stats):,.2f}")

tab_view, tab_add, tab_edit = st.tabs(["📋 View", "➕ Add", "✏️ Edit / Delete"])

# =====================================================
# VIEW
# =====================================================
with tab_view:
    keyword = st.text_input("🔍 Search (name / address)", placeholder="e.g. chennai")
    rows = stats
    if keyword.strip():
        k = keyword.strip().lower()
        rows = [s for s in stats if k in s["name"].lower() or k in (s["address"] or "").lower()]

    if not rows:
        st.info("Supplier onnum kidaikkala.")
    else:
        df = pd.DataFrame(rows).rename(
            columns={
                "supplier_id": "ID",
                "name": "Name",
                "phone": "Phone",
                "address": "Address",
                "medicines": "Medicines",
                "stock_value": "Stock value (₹)",
            }
        )
        df["Stock value (₹)"] = df["Stock value (₹)"].astype(float)
        st.dataframe(df, hide_index=True, use_container_width=True)

        st.divider()
        labels = {f"{s['name']} (ID {s['supplier_id']})": s["supplier_id"] for s in rows}
        pick = st.selectbox("Indha supplier oda medicines paaka", list(labels.keys()))
        meds = suppliers.get_supplier_medicines(labels[pick])
        if not meds:
            st.caption("Indha supplier ku medicines illa.")
        else:
            mdf = pd.DataFrame(meds).rename(
                columns={
                    "name": "Medicine",
                    "category": "Category",
                    "quantity": "Qty",
                    "reorder_level": "Reorder",
                    "expiry_date": "Expiry",
                }
            )
            st.dataframe(mdf, hide_index=True, use_container_width=True)

# =====================================================
# ADD
# =====================================================
with tab_add:
    with st.form("add_supplier", clear_on_submit=True):
        name = st.text_input("Supplier name *")
        phone = st.text_input("Phone", max_chars=15, placeholder="10 digits")
        address = st.text_area("Address", height=80)
        submitted = st.form_submit_button("➕ Add supplier", type="primary")

    if submitted:
        name, phone, address = name.strip(), phone.strip(), address.strip()
        if not name:
            st.error("Supplier name kudunga.")
        elif not valid_phone(phone):
            st.error("Phone number 10 to 15 digits mattum irukkanum.")
        elif any(s["name"].lower() == name.lower() for s in stats):
            st.error("Indha name la supplier already irukku.")
        else:
            try:
                suppliers.add_supplier(name, phone or None, address or None)
                st.session_state["msg"] = f"'{name}' add aachu ✅"
                st.rerun()
            except Error as e:
                st.error(f"Add panna mudiyala: {e}")

# =====================================================
# EDIT / DELETE
# =====================================================
with tab_edit:
    if not stats:
        st.info("Edit panna supplier illa. Munnadi oru supplier add pannunga.")
    else:
        labels = {f"{s['supplier_id']} - {s['name']}": s["supplier_id"] for s in stats}
        choice = st.selectbox("Supplier select pannunga", list(labels.keys()))
        sid = labels[choice]
        sup = suppliers.get_supplier(sid)

        with st.form(f"edit_supplier_{sid}"):
            e_name = st.text_input("Supplier name *", value=sup["name"], key=f"n_{sid}")
            e_phone = st.text_input("Phone", value=sup["phone"] or "", max_chars=15, key=f"p_{sid}")
            e_addr = st.text_area("Address", value=sup["address"] or "", height=80, key=f"a_{sid}")
            update_clicked = st.form_submit_button("💾 Update", type="primary")

        if update_clicked:
            e_name, e_phone, e_addr = e_name.strip(), e_phone.strip(), e_addr.strip()
            if not e_name:
                st.error("Supplier name kudunga.")
            elif not valid_phone(e_phone):
                st.error("Phone number 10 to 15 digits mattum irukkanum.")
            elif any(s["name"].lower() == e_name.lower() and s["supplier_id"] != sid for s in stats):
                st.error("Indha name la vera supplier already irukku.")
            else:
                try:
                    suppliers.update_supplier(sid, e_name, e_phone or None, e_addr or None)
                    st.session_state["msg"] = f"'{e_name}' update aachu ✅"
                    st.rerun()
                except Error as e:
                    st.error(f"Update panna mudiyala: {e}")

        st.divider()
        st.subheader("🗑️ Delete")
        count = next(s["medicines"] for s in stats if s["supplier_id"] == sid)
        if count:
            st.warning(f"Indha supplier ku {count} medicine(s) irukku. Delete panna mudiyaadhu.")
        confirm = st.checkbox(f"'{sup['name']}' ah delete panna confirm pannren", key=f"confirm_{sid}")
        if st.button("Delete supplier", disabled=not confirm):
            ok, text = suppliers.delete_supplier(sid)
            if ok:
                st.session_state["msg"] = text
                st.rerun()
            else:
                st.error(text)