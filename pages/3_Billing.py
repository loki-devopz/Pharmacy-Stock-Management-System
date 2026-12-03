from datetime import datetime

import pandas as pd
import streamlit as st
from mysql.connector import Error

from database import sales

st.set_page_config(page_title="Billing", page_icon="🧾", layout="wide")
st.title("🧾 Billing")

ss = st.session_state
ss.setdefault("cart", {})           # {medicine_id: quantity}
ss.setdefault("form_v", 0)          # changes after each bill -> clears customer fields
ss.setdefault("last_sale_id", None)

# ---------- load sellable medicines ----------
try:
    sellable = sales.get_sellable_medicines()
except (ConnectionError, Error) as e:
    st.error(f"⚠️ Database problem: {e}")
    st.stop()

med_by_id = {m["medicine_id"]: m for m in sellable}

# drop cart items that are no longer sellable (stock over / expired)
for mid in list(ss.cart):
    if mid not in med_by_id:
        del ss.cart[mid]
    elif ss.cart[mid] > med_by_id[mid]["quantity"]:
        ss.cart[mid] = med_by_id[mid]["quantity"]


# ---------- callbacks ----------
def add_to_cart(mid, qty):
    ss.cart[mid] = ss.cart.get(mid, 0) + qty


def remove_from_cart(mid):
    ss.cart.pop(mid, None)


def clear_cart():
    ss.cart = {}


def new_bill():
    ss.last_sale_id = None


# ---------- bill display ----------
def bill_text(bill):
    h = bill["header"]
    customer_line = f"Customer: {h['customer']}"
    if h["phone"]:
        customer_line += f" ({h['phone']})"

    lines = [
        "PHARMACY BILL",
        "=" * 44,
        f"Bill No : {h['sale_id']}",
        f"Date    : {h['sale_date']:%d-%m-%Y %H:%M}",
        customer_line,
        "-" * 44,
        f"{'Item':<20}{'Qty':>5}{'Price':>9}{'Amount':>10}",
        "-" * 44,
    ]
    for it in bill["items"]:
        lines.append(
            f"{it['name'][:19]:<20}{it['quantity']:>5}"
            f"{float(it['price']):>9.2f}{float(it['amount']):>10.2f}"
        )
    lines.append("-" * 44)
    lines.append(f"{'TOTAL':<34}{float(h['total_amount']):>10.2f}")
    lines.append("=" * 44)
    lines.append("Thank you! Get well soon.")
    return "\n".join(lines)


if ss.last_sale_id:
    bill = sales.get_bill(ss.last_sale_id)
    if bill:
        h = bill["header"]
        customer_text = h["customer"]
        if h["phone"]:
            customer_text += f" ({h['phone']})"

        st.success(f"✅ Bill #{h['sale_id']} generate aachu. Stock update aagiduchu.")
        st.write(f"**Customer:** {customer_text}")
        st.write(f"**Date:** {h['sale_date']:%d-%m-%Y %H:%M}")

        bdf = pd.DataFrame(bill["items"]).rename(
            columns={
                "name": "Medicine",
                "quantity": "Qty",
                "price": "Price (₹)",
                "amount": "Amount (₹)",
            }
        )
        bdf["Price (₹)"] = bdf["Price (₹)"].astype(float)
        bdf["Amount (₹)"] = bdf["Amount (₹)"].astype(float)
        st.dataframe(bdf, hide_index=True, use_container_width=True)
        st.metric("Total", f"₹ {float(h['total_amount']):.2f}")

        b1, b2 = st.columns(2)
        b1.download_button(
            "⬇️ Download bill (.txt)",
            bill_text(bill),
            file_name=f"bill_{h['sale_id']}.txt",
            use_container_width=True,
        )
        b2.button("➕ New bill", on_click=new_bill, type="primary", use_container_width=True)
        st.divider()

# ---------- add to cart ----------
st.subheader("1️⃣ Medicine add pannunga")

if not sellable:
    st.warning("Sell panna medicine illa (stock illa, illana expire aagiduchu).")
else:
    labels = {
        f"{m['name']} — ₹{float(m['price']):.2f} (Stock: {m['quantity']})": m["medicine_id"]
        for m in sellable
    }
    col_a, col_b, col_c = st.columns([3, 1, 1])
    choice = col_a.selectbox("Medicine", list(labels.keys()))
    mid = labels[choice]
    med = med_by_id[mid]
    remaining = med["quantity"] - ss.cart.get(mid, 0)

    if remaining <= 0:
        col_b.write("")
        col_b.info("Full stock cart la irukku")
    else:
        qty = col_b.number_input(
            "Quantity",
            min_value=1,
            max_value=int(remaining),
            value=1,
            step=1,
            key=f"qty_{mid}_{remaining}",
        )
        col_c.write("")
        col_c.write("")
        col_c.button(
            "🛒 Add",
            on_click=add_to_cart,
            args=(mid, int(qty)),
            type="primary",
            use_container_width=True,
        )

# ---------- cart ----------
st.subheader("2️⃣ Cart")

if not ss.cart:
    st.info("Cart empty.")
else:
    rows = []
    total = 0.0
    for mid, qty in ss.cart.items():
        m = med_by_id[mid]
        amount = float(m["price"]) * qty
        total += amount
        rows.append(
            {
                "Medicine": m["name"],
                "Qty": qty,
                "Price (₹)": float(m["price"]),
                "Amount (₹)": amount,
            }
        )
    st.dataframe(pd.DataFrame(rows), hide_index=True, use_container_width=True)
    st.metric("Total", f"₹ {total:.2f}")

    r1, r2, r3 = st.columns([3, 1, 1])
    rm_labels = {med_by_id[mid]["name"]: mid for mid in ss.cart}
    rm_choice = r1.selectbox("Remove item", list(rm_labels.keys()))
    r2.write("")
    r2.write("")
    r2.button(
        "❌ Remove",
        on_click=remove_from_cart,
        args=(rm_labels[rm_choice],),
        use_container_width=True,
    )
    r3.write("")
    r3.write("")
    r3.button("🗑️ Clear cart", on_click=clear_cart, use_container_width=True)

    # ---------- customer + generate ----------
    st.subheader("3️⃣ Customer details (optional)")
    with st.form("bill_form"):
        c1, c2 = st.columns(2)
        cname = c1.text_input("Customer name", key=f"cname_{ss.form_v}")
        cphone = c2.text_input("Phone", key=f"cphone_{ss.form_v}", max_chars=15)
        generate = st.form_submit_button("🧾 Generate bill", type="primary")

    if generate:
        items = [{"medicine_id": mid, "quantity": qty} for mid, qty in ss.cart.items()]
        try:
            sale_id = sales.create_sale(items, cname, cphone)
            ss.last_sale_id = sale_id
            ss.cart = {}
            ss.form_v += 1
            st.rerun()
        except sales.BillingError as e:
            st.error(f"❌ {e}")
        except (ConnectionError, Error) as e:
            st.error(f"⚠️ Database problem: {e}")

# ---------- recent sales ----------
st.divider()
st.subheader("🕘 Recent bills")
try:
    recent = sales.get_recent_sales(10)
except (ConnectionError, Error) as e:
    st.error(f"⚠️ {e}")
    recent = []

if recent:
    rdf = pd.DataFrame(recent).rename(
        columns={
            "sale_id": "Bill #",
            "sale_date": "Date",
            "total_amount": "Total (₹)",
            "customer": "Customer",
        }
    )
    rdf["Total (₹)"] = rdf["Total (₹)"].astype(float)
    st.dataframe(rdf, hide_index=True, use_container_width=True)
else:
    st.caption("Innum bill ethuvum illa.")