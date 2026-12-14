# 📦 Gipfel Sport – Inventory Analytics

**Live app:** https://gipfel-sport-inventory.streamlit.app

A web dashboard that helps a small retail business decide **what to reorder, when, and how much**.
It combines sales analytics with classic inventory management methods from business administration.

## Features

- **KPI overview:** revenue, gross profit, gross margin, units sold
- **Sales analysis:** monthly revenue/profit trend and revenue by category
- **Stock status:** every product is classified as 🔴 Reorder now, 🟡 Reorder soon or 🟢 OK
- **Reorder recommendations:** suggested order quantity per product (EOQ)
- **Product detail view:** weekly sales history and a 60-day stock projection

## Methods

| Concept | Formula |
|---|---|
| Demand forecast | Average daily sales over the last 28 days |
| Safety stock | z × σ(daily demand) × √(lead time), with z = 1.65 (95% service level) |
| Reorder point | Average daily demand × lead time + safety stock |
| Economic Order Quantity (EOQ) | √(2 × yearly demand × order cost / holding cost per unit) |

## Data

The dataset is **simulated** (`generate_data.py`) for a fictional Swiss outdoor shop with 20 products
and one year of daily sales (Dec 2025 – Nov 2026). It includes summer and winter seasonality,
weekday effects (busy Saturdays, closed Sundays), supplier lead times and order costs.
Public retail datasets usually contain only sales, so simulating the data made it possible to include
the stock and supplier information needed for inventory planning.

## Tech stack

Python · pandas · Streamlit · Plotly · Git/GitHub · Streamlit Community Cloud

## Run locally

```bash
python3 -m venv venv
source venv/bin/activate
pip install -r requirements.txt
python generate_data.py
streamlit run app.py
```