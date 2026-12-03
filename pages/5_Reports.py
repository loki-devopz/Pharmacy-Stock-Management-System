from datetime import date, timedelta

import pandas as pd
import streamlit as st
from mysql.connector import Error

from database import reports

st.set_page_config(page_title="Reports", page_icon="📊", layout="wide")
st.title("📊 Sales Reports")

today = date.today()
default_start = today - timedelta(days=29)

c_start, c_end = st.columns(2)
start = c_start.date_input("From date", value=default_start, max_value=today)
end = c_end.date_input("To date", value=today, min_value=start, max_value=today)

# ---------- load data ----------
try:
    summary = reports.get_summary(start, end)
    units_sold = reports.get_units_sold(start, end)
    daily = reports.get_daily_sales(start, end)
    top_meds = reports.get_top_medicines(start, end, limit=10)
    by_cat = reports.get_sales_by_category(start, end)
    bills = reports.get_bills(start, end)
    years = reports.get_sales_years()
except (ConnectionError, Error) as e:
    st.error(f"⚠️ Database problem: {e}")
    st.stop()

# ---------- summary metrics ----------
m1, m2, m3, m4 = st.columns(4)
m1.metric("🧾 Bills", int(summary["bills"]))
m2.metric("💰 Total revenue", f"₹ {float(summary['revenue']):,.2f}")
m3.metric("📈 Average bill", f"₹ {float(summary['avg_bill']):,.2f}")
m4.metric("📦 Units sold", units_sold)

tab_daily, tab_monthly, tab_breakdown, tab_bills = st.tabs(
    ["📅 Daily sales", "🗓️ Monthly sales", "💊 Top medicines & categories", "🧾 Bills"]
)

# =====================================================
# DAILY SALES
# =====================================================
with tab_daily:
    if not daily:
        st.info("Indha date range la sales ethuvum illa.")
    else:
        ddf = pd.DataFrame(daily)
        ddf["revenue"] = ddf["revenue"].astype(float)
        chart_df = ddf.set_index("day")["revenue"]
        st.bar_chart(chart_df)

        view = ddf.rename(
            columns={"day": "Date", "bills": "Bills", "revenue": "Revenue (₹)"}
        )
        st.dataframe(view, hide_index=True, use_container_width=True)
        st.download_button(
            "⬇️ Download daily sales (CSV)",
            view.to_csv(index=False),
            file_name=f"daily_sales_{start}_to_{end}.csv",
            mime="text/csv",
        )

# =====================================================
# MONTHLY SALES
# =====================================================
with tab_monthly:
    year_choices = years if years else [today.year]
    selected_year = st.selectbox("Select year", year_choices)
    try:
        monthly = reports.get_monthly_sales(int(selected_year))
    except (ConnectionError, Error) as e:
        st.error(f"⚠️ Database problem: {e}")
        monthly = []

    if not monthly:
        st.info(f"{selected_year} la sales ethuvum illa.")
    else:
        mdf = pd.DataFrame(monthly)
        mdf["revenue"] = mdf["revenue"].astype(float)
        st.bar_chart(mdf.set_index("month")["revenue"])

        view = mdf.rename(
            columns={"month": "Month", "bills": "Bills", "revenue": "Revenue (₹)"}
        )
        st.dataframe(view, hide_index=True, use_container_width=True)
        st.download_button(
            "⬇️ Download monthly sales (CSV)",
            view.to_csv(index=False),
            file_name=f"monthly_sales_{selected_year}.csv",
            mime="text/csv",
        )

# =====================================================
# TOP MEDICINES & CATEGORIES
# =====================================================
with tab_breakdown:
    left, right = st.columns(2)

    with left:
        st.subheader("🏆 Top 10 medicines")
        if not top_meds:
            st.caption("Sales data illa.")
        else:
            tdf = pd.DataFrame(top_meds).rename(
                columns={"name": "Medicine", "units": "Units", "revenue": "Revenue (₹)"}
            )
            tdf["Revenue (₹)"] = tdf["Revenue (₹)"].astype(float)
            st.bar_chart(tdf.set_index("Medicine")["Units"])
            st.dataframe(tdf, hide_index=True, use_container_width=True)

    with right:
        st.subheader("🏷️ Sales by category")
        if not by_cat:
            st.caption("Sales data illa.")
        else:
            cdf = pd.DataFrame(by_cat).rename(
                columns={
                    "category": "Category",
                    "units": "Units",
                    "revenue": "Revenue (₹)",
                }
            )
            cdf["Revenue (₹)"] = cdf["Revenue (₹)"].astype(float)
            st.bar_chart(cdf.set_index("Category")["Revenue (₹)"])
            st.dataframe(cdf, hide_index=True, use_container_width=True)

# =====================================================
# BILLS LIST
# =====================================================
with tab_bills:
    if not bills:
        st.info("Indha date range la bills ethuvum illa.")
    else:
        bdf = pd.DataFrame(bills).rename(
            columns={
                "sale_id": "Bill #",
                "sale_date": "Date",
                "total_amount": "Total (₹)",
                "customer": "Customer",
            }
        )
        bdf["Total (₹)"] = bdf["Total (₹)"].astype(float)
        st.dataframe(bdf, hide_index=True, use_container_width=True)
        st.download_button(
            "⬇️ Download bills (CSV)",
            bdf.to_csv(index=False),
            file_name=f"bills_{start}_to_{end}.csv",
            mime="text/csv",
        )
