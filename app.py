from datetime import date, timedelta

import pandas as pd
import streamlit as st
from mysql.connector import Error

from database import medicines, reports, sales

st.set_page_config(page_title="Pharmacy Stock Manager", page_icon="💊", layout="wide")

today = date.today()
st.title("💊 Pharmacy Stock Management")
st.caption(f"Today: {today:%d %B %Y}")

# ---------- load data ----------
try:
    meds = medicines.get_all_medicines()
    today_summary = reports.get_summary(today, today)
    week_start = today - timedelta(days=6)
    week_daily = reports.get_daily_sales(week_start, today)
    recent = sales.get_recent_sales(5)
except (ConnectionError, Error) as e:
    st.error(f"⚠️ Database problem: {e}")
    st.info("MySQL service run aagudha, config.py la password sariya irukka nu check pannunga.")
    st.stop()

# ---------- stock numbers ----------
df = pd.DataFrame(meds)
if df.empty:
    low = out_of_stock = expired = expiring = df
    stock_value = 0.0
else:
    df["price"] = df["price"].astype(float)
    df["days_left"] = df["expiry_date"].apply(lambda d: (d - today).days)
    stock_value = float((df["price"] * df["quantity"]).sum())
    low = df[df["quantity"] <= df["reorder_level"]]
    out_of_stock = df[df["quantity"] == 0]
    expired = df[df["days_left"] < 0]
    expiring = df[(df["days_left"] >= 0) & (df["days_left"] <= 30)]

# ---------- top metrics ----------
c1, c2, c3, c4 = st.columns(4)
c1.metric("💊 Medicines", len(df))
c2.metric("📦 Stock value", f"₹ {stock_value:,.2f}")
c3.metric("💰 Today's sales", f"₹ {float(today_summary['revenue']):,.2f}")
c4.metric("🧾 Today's bills", int(today_summary["bills"]))

# ---------- alert banners ----------
st.subheader("🚨 Alerts")
if df.empty:
    st.info("Medicine onnum illa. Munnadi Medicines page la add pannunga.")
elif low.empty and expired.empty and expiring.empty:
    st.success("✅ Ellam nalla irukku. Alert ethuvum illa.")
else:
    if len(expired):
        st.error(f"☠️ {len(expired)} medicine expire aagiduchu.")
    if len(out_of_stock):
        st.error(f"❌ {len(out_of_stock)} medicine out of stock.")
    if len(low) - len(out_of_stock) > 0:
        st.warning(f"⚠️ {len(low) - len(out_of_stock)} medicine reorder level ku keezha irukku.")
    if len(expiring):
        st.warning(f"⏳ {len(expiring)} medicine adutha 30 naal la expire aagum.")

# ---------- quick links ----------
l1, l2, l3, l4, l5 = st.columns(5)
l1.page_link("pages/1_Medicines.py", label="Medicines", icon="💊")
l2.page_link("pages/2_Suppliers.py", label="Suppliers", icon="🚚")
l3.page_link("pages/3_Billing.py", label="Billing", icon="🧾")
l4.page_link("pages/4_Alerts.py", label="Alerts", icon="🚨")
l5.page_link("pages/5_Reports.py", label="Reports", icon="📊")

st.divider()

# ---------- last 7 days chart + recent bills ----------
left, right = st.columns([3, 2])

with left:
    st.subheader("📈 Last 7 days sales (₹)")
    idx = pd.date_range(week_start, today)
    if week_daily:
        wdf = pd.DataFrame(week_daily)
        wdf["day"] = pd.to_datetime(wdf["day"])
        wdf["revenue"] = wdf["revenue"].astype(float)
        wdf = wdf.set_index("day").reindex(idx, fill_value=0)
    else:
        wdf = pd.DataFrame({"revenue": 0.0}, index=idx)
    wdf.index = wdf.index.strftime("%a %d")
    st.bar_chart(wdf["revenue"])

with right:
    st.subheader("🕘 Recent bills")
    if recent:
        rdf = pd.DataFrame(recent).rename(
            columns={"sale_id": "Bill #", "sale_date": "Date",
                     "total_amount": "Total (₹)", "customer": "Customer"}
        )
        rdf["Total (₹)"] = rdf["Total (₹)"].astype(float)
        st.dataframe(rdf, hide_index=True, use_container_width=True)
    else:
        st.caption("Innum bill ethuvum illa.")

st.divider()

# ---------- low stock + expiring tables ----------
t1, t2 = st.columns(2)

with t1:
    st.subheader("⚠️ Low stock (top 5)")
    if low.empty:
        st.caption("Ella medicine ku um stock pothum.")
    else:
        view = low.sort_values("quantity").head(5)[["name", "quantity", "reorder_level"]]
        view = view.rename(columns={"name": "Medicine", "quantity": "Qty", "reorder_level": "Reorder"})
        st.dataframe(view, hide_index=True, use_container_width=True)

with t2:
    st.subheader("⏳ Expiring soon (top 5)")
    if expiring.empty:
        st.caption("Adutha 30 naal la expire aagura medicine illa.")
    else:
        view = expiring.sort_values("days_left").head(5)[["name", "quantity", "expiry_date", "days_left"]]
        view = view.rename(columns={"name": "Medicine", "quantity": "Qty",
                                    "expiry_date": "Expiry", "days_left": "Days left"})
        st.dataframe(view, hide_index=True, use_container_width=True)