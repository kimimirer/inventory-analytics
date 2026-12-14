import pandas as pd
import streamlit as st
import plotly.express as px

st.set_page_config(page_title="Gipfel Sport - Inventory Analytics", page_icon="📦", layout="wide")


@st.cache_data
def load_data():
    products = pd.read_csv("data/products.csv")
    sales = pd.read_csv("data/sales.csv", parse_dates=["date"])
    # Add product info (prices, costs) to every sale
    sales = sales.merge(products, on="product_id")
    sales["revenue"] = sales["quantity"] * sales["unit_price"]
    sales["profit"] = sales["quantity"] * (sales["unit_price"] - sales["unit_cost"])
    return products, sales


products, sales = load_data()

# ---------- Header ----------
st.title("📦 Gipfel Sport - Inventory Analytics")
st.caption("Sales and stock overview for a small outdoor shop (simulated data, Dec 2025 - Nov 2026)")

# ---------- KPIs ----------
total_revenue = sales["revenue"].sum()
total_profit = sales["profit"].sum()
margin = total_profit / total_revenue
units = sales["quantity"].sum()

c1, c2, c3, c4 = st.columns(4)
c1.metric("Revenue", f"CHF {total_revenue:,.0f}")
c2.metric("Gross profit", f"CHF {total_profit:,.0f}")
c3.metric("Gross margin", f"{margin:.1%}")
c4.metric("Units sold", f"{units:,}")  # ---------- Charts ----------
st.divider()
left, right = st.columns(2)

# Revenue and profit per month
monthly = (
    sales.groupby(sales["date"].dt.to_period("M"))[["revenue", "profit"]]
    .sum()
    .reset_index()
)
monthly["date"] = monthly["date"].dt.to_timestamp()
fig_month = px.line(
    monthly, x="date", y=["revenue", "profit"], markers=True,
    title="Monthly revenue and profit (CHF)",
    labels={"date": "Month", "value": "CHF", "variable": ""},
)
left.plotly_chart(fig_month)

# Revenue by category
by_cat = sales.groupby("category")["revenue"].sum().sort_values().reset_index()
fig_cat = px.bar(
    by_cat, x="revenue", y="category", orientation="h",
    title="Revenue by category (CHF)",
    labels={"revenue": "CHF", "category": ""},
)
right.plotly_chart(fig_cat)
# ---------- Inventory analysis ----------
st.divider()
st.header("Stock status and reorder recommendations")

SERVICE_Z = 1.65      # z-value for a 95% service level
HOLDING_RATE = 0.20   # yearly storage cost = 20% of the unit cost
WINDOW = 28           # days of history used for the demand forecast

# Daily sales per product over the last 28 days (days without sales = 0)
last_day = sales["date"].max()
window_start = last_day - pd.Timedelta(days=WINDOW - 1)
all_days = pd.date_range(window_start, last_day, freq="D")
daily = (
    sales[sales["date"] >= window_start]
    .pivot_table(index="date", columns="product_id", values="quantity", aggfunc="sum")
    .reindex(index=all_days, columns=products["product_id"])
    .fillna(0)
)

inv = products.copy()
inv["avg_daily_demand"] = inv["product_id"].map(daily.mean())
inv["std_daily_demand"] = inv["product_id"].map(daily.std())

# Safety stock = z * std of daily demand * sqrt(lead time)
inv["safety_stock"] = SERVICE_Z * inv["std_daily_demand"] * inv["lead_time_days"] ** 0.5
# Reorder point = demand during the delivery time + safety stock
inv["reorder_point"] = inv["avg_daily_demand"] * inv["lead_time_days"] + inv["safety_stock"]
# How many days the current stock lasts
inv["days_of_stock"] = inv["current_stock"] / inv["avg_daily_demand"].replace(0, float("nan"))
# EOQ = sqrt(2 * yearly demand * order cost / holding cost per unit)
inv["eoq"] = (
    2 * inv["avg_daily_demand"] * 365 * inv["order_cost"] / (HOLDING_RATE * inv["unit_cost"])
) ** 0.5


def status(row):
    if row["current_stock"] <= row["reorder_point"]:
        return "🔴 Reorder now"
    if row["current_stock"] <= 1.5 * row["reorder_point"]:
        return "🟡 Reorder soon"
    return "🟢 OK"


inv["status"] = inv.apply(status, axis=1)
# Only suggest an order quantity when the product needs reordering
inv["order_qty"] = inv["eoq"].round().astype(int).where(inv["status"] != "🟢 OK", 0)

# Summary boxes
s1, s2, s3 = st.columns(3)
s1.metric("🔴 Reorder now", int((inv["status"] == "🔴 Reorder now").sum()))
s2.metric("🟡 Reorder soon", int((inv["status"] == "🟡 Reorder soon").sum()))
s3.metric("🟢 OK", int((inv["status"] == "🟢 OK").sum()))

# Table, most urgent products first
table = inv.sort_values("days_of_stock")[
    ["name", "category", "current_stock", "avg_daily_demand", "days_of_stock",
     "lead_time_days", "reorder_point", "order_qty", "status"]
].rename(columns={
    "name": "Product", "category": "Category", "current_stock": "Stock",
    "avg_daily_demand": "Sales / day", "days_of_stock": "Days left",
    "lead_time_days": "Delivery (days)", "reorder_point": "Reorder point",
    "order_qty": "Suggested order", "status": "Status",
})
st.dataframe(table.round(1), hide_index=True)
# ---------- Product detail ----------
st.divider()
st.header("Product detail")

choice = st.selectbox("Choose a product", inv.sort_values("days_of_stock")["name"])
p = inv[inv["name"] == choice].iloc[0]

d1, d2, d3, d4 = st.columns(4)
d1.metric("Stock", int(p["current_stock"]))
d2.metric("Sales / day", f"{p['avg_daily_demand']:.1f}")
d3.metric("Days left", f"{p['days_of_stock']:.0f}")
d4.metric("Status", p["status"])

left2, right2 = st.columns(2)

# Weekly sales over the whole year
hist = (
    sales[sales["product_id"] == p["product_id"]]
    .set_index("date")["quantity"]
    .resample("W").sum()
    .reset_index()
    .iloc[:-1]  # drop the last week because it is incomplete
)
fig_hist = px.bar(
    hist, x="date", y="quantity",
    title=f"Weekly units sold: {choice}",
    labels={"date": "Week", "quantity": "Units"},
)
left2.plotly_chart(fig_hist)

# Stock projection for the next 60 days if nothing is reordered
future = pd.date_range(last_day + pd.Timedelta(days=1), periods=60, freq="D")
projected = p["current_stock"] - p["avg_daily_demand"] * pd.Series(range(1, 61))
proj = pd.DataFrame({"date": future, "stock": projected.clip(lower=0)})
fig_proj = px.line(
    proj, x="date", y="stock",
    title="Projected stock, next 60 days (without reordering)",
    labels={"date": "", "stock": "Units"},
)
fig_proj.add_hline(y=p["reorder_point"], line_dash="dash", line_color="orange",
                   annotation_text="Reorder point")
fig_proj.add_hline(y=p["safety_stock"], line_dash="dot", line_color="red",
                   annotation_text="Safety stock")
right2.plotly_chart(fig_proj)