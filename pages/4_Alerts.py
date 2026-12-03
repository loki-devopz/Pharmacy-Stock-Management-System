from datetime import date

import pandas as pd
import streamlit as st
from mysql.connector import Error

from database import medicines

st.set_page_config(page_title="Alerts", page_icon="🚨", layout="wide")
st.title("🚨 Alerts")

if "msg" in st.session_state:
    st.success(st.session_state.pop("msg"))

# ---------- settings ----------
days = st.slider("Expiry warning window (days)", min_value=7, max_value=180, value=30, step=1)

# ---------- load data ----------
try:
    rows = medicines.get_all_medicines()
except (ConnectionError, Error) as e:
    st.error(f"⚠️ Database problem: {e}")
    st.stop()

if not rows:
    st.info("Medicine onnum illa. Munnadi Medicines page la add pannunga.")
    st.stop()

today = date.today()
df = pd.DataFrame(rows)
df["price"] = df["price"].astype(float)
df["days_left"] = df["expiry_date"].apply(lambda d: (d - today).days)
df["supplier"] = df["supplier"].fillna("—")

# ---------- split into groups ----------
low = df[df["quantity"] <= df["reorder_level"]].copy()
out_of_stock = df[df["quantity"] == 0]
expired = df[df["days_left"] < 0].copy()
expiring = df[(df["days_left"] >= 0) & (df["days_left"] <= days)].copy()

# ---------- summary ----------
c1, c2, c3, c4 = st.columns(4)
c1.metric("⚠️ Low stock", len(low))
c2.metric("❌ Out of stock", len(out_of_stock))
c3.metric("⏳ Expiring soon", len(expiring))
c4.metric("☠️ Expired", len(expired))

if low.empty and expired.empty and expiring.empty:
    st.success("✅ Ellam nalla irukku. Alert ethuvum illa.")

tab_low, tab_exp, tab_expired = st.tabs(
    [
        f"⚠️ Low stock ({len(low)})",
        f"⏳ Expiring soon ({len(expiring)})",
        f"☠️ Expired ({len(expired)})",
    ]
)


# =====================================================
# TAB 1: LOW STOCK + RESTOCK
# =====================================================
def color_low(row):
    color = "background-color: #ffb3b3" if row["Qty"] == 0 else "background-color: #ffd9a0"
    return [color] * len(row)


with tab_low:
    if low.empty:
        st.success("Ella medicine ku um stock pothum.")
    else:
        # simple rule: refill up to 2x the reorder level
        low["suggested"] = (low["reorder_level"] * 2 - low["quantity"]).clip(lower=1)
        view = low.sort_values("quantity")[
            ["medicine_id", "name", "quantity", "reorder_level", "suggested", "supplier"]
        ].rename(
            columns={
                "medicine_id": "ID",
                "name": "Medicine",
                "quantity": "Qty",
                "reorder_level": "Reorder",
                "suggested": "Suggested order",
                "supplier": "Supplier",
            }
        )
        st.dataframe(
            view.style.apply(color_low, axis=1).hide(axis="index"),
            use_container_width=True,
        )
        st.caption(
            "🟥 Stock 0   🟧 Reorder level ku keezha   |   "
            "Suggested order = (reorder level × 2) − current stock"
        )

        st.download_button(
            "⬇️ Download reorder list (CSV)",
            view.to_csv(index=False),
            file_name=f"reorder_list_{today}.csv",
            mime="text/csv",
        )

        st.divider()
        st.subheader("📦 Quick restock")
        labels = {
            f"{r['name']} (Stock: {r['quantity']})": int(r["medicine_id"])
            for _, r in low.iterrows()
        }
        with st.form("restock_form", clear_on_submit=True):
            choice = st.selectbox("Medicine", list(labels.keys()))
            qty = st.number_input("Quantity received", min_value=1, step=1, value=10)
            go = st.form_submit_button("➕ Add stock", type="primary")
        if go:
            try:
                medicines.add_stock(labels[choice], int(qty))
                st.session_state["msg"] = (
                    f"{choice.split(' (')[0]} ku {int(qty)} stock add aachu ✅"
                )
                st.rerun()
            except Error as e:
                st.error(f"Stock add panna mudiyala: {e}")
        st.caption("Note: Puthu batch ku expiry date vera irundha, Medicines page la Edit pannunga.")


# =====================================================
# TAB 2: EXPIRING SOON
# =====================================================
def color_expiring(row):
    if row["Days left"] <= 7:
        color = "background-color: #ffb3b3"
    elif row["Days left"] <= 15:
        color = "background-color: #ffd9a0"
    else:
        color = "background-color: #fff3a0"
    return [color] * len(row)


with tab_exp:
    if expiring.empty:
        st.success(f"Adutha {days} naal la expire aagura medicine illa.")
    else:
        view = expiring.sort_values("days_left")[
            ["medicine_id", "name", "quantity", "expiry_date", "days_left", "supplier"]
        ].rename(
            columns={
                "medicine_id": "ID",
                "name": "Medicine",
                "quantity": "Qty",
                "expiry_date": "Expiry",
                "days_left": "Days left",
                "supplier": "Supplier",
            }
        )
        st.dataframe(
            view.style.apply(color_expiring, axis=1).hide(axis="index"),
            use_container_width=True,
        )
        st.caption("🟥 7 naal kulla   🟧 15 naal kulla   🟨 Matha ellam")
        st.info("💡 Seekiram expire aagura medicine ah mudhal la sell pannunga (FEFO: First Expiry, First Out).")


# =====================================================
# TAB 3: EXPIRED
# =====================================================
with tab_expired:
    if expired.empty:
        st.success("Expire aana medicine illa. 👍")
    else:
        expired["loss"] = expired["price"] * expired["quantity"]
        view = expired.sort_values("days_left")[
            ["medicine_id", "name", "quantity", "expiry_date", "days_left", "price", "loss", "supplier"]
        ].rename(
            columns={
                "medicine_id": "ID",
                "name": "Medicine",
                "quantity": "Qty",
                "expiry_date": "Expiry",
                "days_left": "Days left",
                "price": "Price (₹)",
                "loss": "Stock value (₹)",
                "supplier": "Supplier",
            }
        )
        st.error(
            f"☠️ {len(expired)} medicine expire aagiduchu. "
            f"Total value: ₹ {expired['loss'].sum():,.2f}"
        )
        st.dataframe(view.style.hide(axis="index"), use_container_width=True)
        st.warning("Expire aana medicine ah sell panna koodathu. Billing page la idhu automatic ah varaadhu.")