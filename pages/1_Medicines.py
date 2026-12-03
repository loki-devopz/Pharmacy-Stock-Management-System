from datetime import date, timedelta

import pandas as pd
import streamlit as st
from mysql.connector import Error

from database import medicines, suppliers

st.set_page_config(page_title="Medicines", page_icon="💊", layout="wide")
st.title("💊 Medicines")

if "msg" in st.session_state:
    st.success(st.session_state.pop("msg"))

# ---------- load data ----------
try:
    meds = medicines.get_all_medicines()
    sup_list = suppliers.get_all_suppliers()
except (ConnectionError, Error) as e:
    st.error(f"⚠️ Database problem: {e}")
    st.stop()

sup_options = {"— None —": None}
for s in sup_list:
    sup_options[f"{s['name']} (ID {s['supplier_id']})"] = s["supplier_id"]

# ---------- summary ----------
total_units = sum(int(m["quantity"]) for m in meds)
stock_value = sum(float(m["price"]) * int(m["quantity"]) for m in meds)

c1, c2, c3 = st.columns(3)
c1.metric("Total medicines", len(meds))
c2.metric("Total units in stock", total_units)
c3.metric("Total stock value", f"₹ {stock_value:,.2f}")

tab_view, tab_add, tab_edit = st.tabs(["📋 View", "➕ Add", "✏️ Edit / Delete"])

# =====================================================
# VIEW
# =====================================================
with tab_view:
    if not meds:
        st.info("Medicine onnum illa. Munnadi oru medicine add pannunga.")
    else:
        col_search, col_cat = st.columns([2, 1])
        keyword = col_search.text_input(
            "🔍 Search (name / category / supplier)", placeholder="e.g. paracetamol"
        )
        categories = sorted({m["category"] or "Uncategorised" for m in meds})
        cat_filter = col_cat.selectbox("Category", ["All"] + categories)

        rows = meds
        if keyword.strip():
            k = keyword.strip().lower()
            rows = [
                m
                for m in rows
                if k in m["name"].lower()
                or k in (m["category"] or "").lower()
                or k in (m["supplier"] or "").lower()
            ]
        if cat_filter != "All":
            rows = [
                m for m in rows if (m["category"] or "Uncategorised") == cat_filter
            ]

        if not rows:
            st.info("Matching medicine onnum kidaikkala.")
        else:
            df = pd.DataFrame(rows).rename(
                columns={
                    "medicine_id": "ID",
                    "name": "Medicine",
                    "category": "Category",
                    "price": "Price (₹)",
                    "quantity": "Qty",
                    "reorder_level": "Reorder",
                    "expiry_date": "Expiry",
                    "supplier": "Supplier",
                }
            )
            df["Price (₹)"] = df["Price (₹)"].astype(float)
            df["Supplier"] = df["Supplier"].fillna("—")
            df["Category"] = df["Category"].fillna("—")
            display_cols = [
                "ID",
                "Medicine",
                "Category",
                "Price (₹)",
                "Qty",
                "Reorder",
                "Expiry",
                "Supplier",
            ]
            st.dataframe(df[display_cols], hide_index=True, use_container_width=True)

# =====================================================
# ADD
# =====================================================
with tab_add:
    with st.form("add_medicine", clear_on_submit=True):
        name = st.text_input("Medicine name *")
        r1c1, r1c2 = st.columns(2)
        category = r1c1.text_input("Category", placeholder="e.g. Fever, Antibiotic")
        sup_choice = r1c2.selectbox("Supplier", list(sup_options.keys()))

        r2c1, r2c2, r2c3, r2c4 = st.columns(4)
        price = r2c1.number_input("Price (₹) *", min_value=0.01, step=0.50, value=10.00, format="%.2f")
        qty = r2c2.number_input("Quantity *", min_value=0, step=1, value=0)
        reorder = r2c3.number_input("Reorder level *", min_value=0, step=1, value=10)
        expiry = r2c4.date_input("Expiry date *", value=date.today() + timedelta(days=365))

        submitted = st.form_submit_button("➕ Add medicine", type="primary")

    if submitted:
        clean_name = name.strip()
        clean_cat = category.strip() or None
        if not clean_name:
            st.error("Medicine name kudunga.")
        elif any(m["name"].lower() == clean_name.lower() for m in meds):
            st.error("Indha name la medicine already irukku.")
        else:
            try:
                medicines.add_medicine(
                    clean_name,
                    clean_cat,
                    float(price),
                    int(qty),
                    int(reorder),
                    expiry,
                    sup_options[sup_choice],
                )
                st.session_state["msg"] = f"'{clean_name}' add aachu ✅"
                st.rerun()
            except Error as e:
                st.error(f"Add panna mudiyala: {e}")

# =====================================================
# EDIT / DELETE
# =====================================================
with tab_edit:
    if not meds:
        st.info("Edit panna medicine illa. Munnadi oru medicine add pannunga.")
    else:
        labels = {f"{m['medicine_id']} - {m['name']}": m["medicine_id"] for m in meds}
        choice = st.selectbox("Medicine select pannunga", list(labels.keys()))
        mid = labels[choice]
        med = medicines.get_medicine(mid)

        sup_keys = list(sup_options.keys())
        current_sup_idx = 0
        for idx, k in enumerate(sup_keys):
            if sup_options[k] == med["supplier_id"]:
                current_sup_idx = idx
                break

        with st.form(f"edit_medicine_{mid}"):
            e_name = st.text_input("Medicine name *", value=med["name"], key=f"mn_{mid}")
            er1c1, er1c2 = st.columns(2)
            e_cat = er1c1.text_input("Category", value=med["category"] or "", key=f"mc_{mid}")
            e_sup = er1c2.selectbox("Supplier", sup_keys, index=current_sup_idx, key=f"ms_{mid}")

            er2c1, er2c2, er2c3, er2c4 = st.columns(4)
            e_price = er2c1.number_input(
                "Price (₹) *",
                min_value=0.01,
                step=0.50,
                value=float(med["price"]),
                format="%.2f",
                key=f"mp_{mid}",
            )
            e_qty = er2c2.number_input(
                "Quantity *", min_value=0, step=1, value=int(med["quantity"]), key=f"mq_{mid}"
            )
            e_reorder = er2c3.number_input(
                "Reorder level *",
                min_value=0,
                step=1,
                value=int(med["reorder_level"]),
                key=f"mr_{mid}",
            )
            e_expiry = er2c4.date_input(
                "Expiry date *", value=med["expiry_date"], key=f"me_{mid}"
            )
            update_clicked = st.form_submit_button("💾 Update", type="primary")

        if update_clicked:
            clean_name = e_name.strip()
            clean_cat = e_cat.strip() or None
            if not clean_name:
                st.error("Medicine name kudunga.")
            elif any(
                m["name"].lower() == clean_name.lower() and m["medicine_id"] != mid
                for m in meds
            ):
                st.error("Indha name la vera medicine already irukku.")
            else:
                try:
                    medicines.update_medicine(
                        mid,
                        clean_name,
                        clean_cat,
                        float(e_price),
                        int(e_qty),
                        int(e_reorder),
                        e_expiry,
                        sup_options[e_sup],
                    )
                    st.session_state["msg"] = f"'{clean_name}' update aachu ✅"
                    st.rerun()
                except Error as e:
                    st.error(f"Update panna mudiyala: {e}")

        st.divider()
        st.subheader("🗑️ Delete")
        confirm = st.checkbox(
            f"'{med['name']}' ah delete panna confirm pannren", key=f"m_confirm_{mid}"
        )
        if st.button("Delete medicine", disabled=not confirm):
            ok, text = medicines.delete_medicine(mid)
            if ok:
                st.session_state["msg"] = text
                st.rerun()
            else:
                st.error(text)
