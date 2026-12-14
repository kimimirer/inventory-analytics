import numpy as np
import pandas as pd
from pathlib import Path

# Fixed random seed so the data is the same every time
rng = np.random.default_rng(42)
Path("data").mkdir(exist_ok=True)

# Fictional shop "Gipfel Sport", a small outdoor store
# (id, name, category, unit cost CHF, unit price CHF, base daily demand, season)
products = [
    ("P01", "Hiking Boots",        "Footwear",     65.0, 149.0, 2.5, "summer"),
    ("P02", "Trail Running Shoes", "Footwear",     48.0, 119.0, 3.0, "summer"),
    ("P03", "Winter Boots",        "Footwear",     70.0, 159.0, 2.0, "winter"),
    ("P04", "Rain Jacket",         "Clothing",     40.0,  99.0, 3.5, "all"),
    ("P05", "Down Jacket",         "Clothing",     90.0, 229.0, 1.8, "winter"),
    ("P06", "Fleece Pullover",     "Clothing",     22.0,  59.0, 4.0, "winter"),
    ("P07", "Merino T-Shirt",      "Clothing",     18.0,  49.0, 5.0, "summer"),
    ("P08", "Hiking Socks",        "Clothing",      4.0,  15.0, 9.0, "all"),
    ("P09", "Beanie",              "Accessories",   6.0,  25.0, 4.5, "winter"),
    ("P10", "Sunglasses",          "Accessories",  25.0,  79.0, 2.5, "summer"),
    ("P11", "Water Bottle",        "Accessories",   7.0,  24.0, 6.0, "summer"),
    ("P12", "Headlamp",            "Equipment",    15.0,  45.0, 2.0, "all"),
    ("P13", "Daypack 25L",         "Equipment",    35.0,  89.0, 2.2, "summer"),
    ("P14", "Trekking Poles",      "Equipment",    28.0,  69.0, 1.5, "summer"),
    ("P15", "Ski Gloves",          "Accessories",  20.0,  55.0, 3.0, "winter"),
    ("P16", "Sleeping Bag",        "Equipment",    60.0, 139.0, 1.0, "summer"),
    ("P17", "Tent 2-Person",       "Equipment",   120.0, 299.0, 0.6, "summer"),
    ("P18", "Thermos Flask",       "Accessories",  12.0,  35.0, 2.5, "winter"),
    ("P19", "Energy Bars (Box)",   "Food",          8.0,  19.0, 7.0, "all"),
    ("P20", "First Aid Kit",       "Equipment",    10.0,  29.0, 1.2, "all"),
]
cols = ["product_id", "name", "category", "unit_cost", "unit_price", "base_demand", "season"]
df_p = pd.DataFrame(products, columns=cols)

# One year of daily sales
dates = pd.date_range("2025-12-01", "2026-11-30", freq="D")
doy = dates.dayofyear.values

def season_factor(season):
    if season == "summer":   # peak in mid-July
        f = 1 + 0.8 * np.cos(2 * np.pi * (doy - 196) / 365)
    elif season == "winter": # peak in mid-January
        f = 1 + 0.9 * np.cos(2 * np.pi * (doy - 15) / 365)
    else:                    # small Christmas bump
        f = 1 + 0.2 * np.cos(2 * np.pi * (doy - 355) / 365)
    return np.clip(f, 0.1, None)

# Mon..Sun - Saturday is busiest, Sunday the shop is closed
weekday_factor = np.array([0.8, 0.8, 0.9, 1.0, 1.2, 1.8, 0.0])[dates.dayofweek]

rows = []
for p in df_p.itertuples():
    expected = p.base_demand * season_factor(p.season) * weekday_factor
    qty = rng.poisson(expected)
    for d, q in zip(dates, qty):
        if q > 0:
            rows.append((d.date(), p.product_id, int(q)))
df_s = pd.DataFrame(rows, columns=["date", "product_id", "quantity"])

# Current stock: between 3 and 60 days of recent demand (so some items run low)
recent = df_s[pd.to_datetime(df_s["date"]) >= dates[-30]]
last30 = recent.groupby("product_id")["quantity"].sum()
df_p["current_stock"] = [
    int(last30.get(pid, 0) / 30 * rng.uniform(3, 60)) for pid in df_p["product_id"]
]
df_p["lead_time_days"] = rng.integers(3, 22, len(df_p))  # supplier delivery time
df_p["order_cost"] = rng.integers(25, 81, len(df_p))     # fixed cost per order (CHF)

# The app should discover demand and seasons itself, so hide them
df_p = df_p.drop(columns=["base_demand", "season"])

df_p.to_csv("data/products.csv", index=False)
df_s.to_csv("data/sales.csv", index=False)
print(f"Created {len(df_p)} products and {len(df_s)} sales rows in the data folder.")