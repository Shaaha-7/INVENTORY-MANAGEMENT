"""
core/sample_data.py
Generates a fully realistic synthetic grocery dataset covering:
  - 120 SKUs across 8 categories in 3 stores
  - 365 days of sales history with seasonality + noise
  - Supplier, promotion, and purchasing records
"""

import numpy as np
import pandas as pd
from datetime import datetime, timedelta
import random

np.random.seed(42)
random.seed(42)

# ─── Catalogue ────────────────────────────────────────────────────────────────

CATEGORIES = {
    "Beverages":   {"margin": 0.55, "shelf_days": 180, "velocity": "high"},
    "Dairy":       {"margin": 0.28, "shelf_days": 14,  "velocity": "high"},
    "Bakery":      {"margin": 0.62, "shelf_days": 5,   "velocity": "medium"},
    "Produce":     {"margin": 0.45, "shelf_days": 7,   "velocity": "high"},
    "Frozen":      {"margin": 0.38, "shelf_days": 365, "velocity": "medium"},
    "Snacks":      {"margin": 0.58, "shelf_days": 90,  "velocity": "high"},
    "Cleaning":    {"margin": 0.42, "shelf_days": 730, "velocity": "low"},
    "Personal Care": {"margin": 0.52, "shelf_days": 540, "velocity": "low"},
}

PRODUCTS_RAW = [
    # (name, category, cost, price, sku_suffix, supplier, brand, min_stock, reorder_qty)
    ("Coca-Cola 330ml",        "Beverages",    0.38, 0.99,  "BEV001", "Coca-Cola Co.",      "Coca-Cola",   80, 300),
    ("Pepsi 330ml",            "Beverages",    0.35, 0.95,  "BEV002", "PepsiCo",            "Pepsi",       60, 250),
    ("Mineral Water 1.5L",     "Beverages",    0.22, 0.65,  "BEV003", "Evian Group",        "Evian",       100, 400),
    ("Orange Juice 1L",        "Beverages",    0.85, 2.49,  "BEV004", "Tropicana Inc.",     "Tropicana",   50, 150),
    ("Energy Drink 250ml",     "Beverages",    0.70, 1.89,  "BEV005", "Monster Co.",        "Monster",     40, 120),
    ("Iced Tea 500ml",         "Beverages",    0.55, 1.49,  "BEV006", "Lipton",             "Lipton",      30, 100),

    ("Full Cream Milk 1L",     "Dairy",        1.10, 2.49,  "DAI001", "Al Rawabi",          "Al Rawabi",   60, 180),
    ("Skimmed Milk 1L",        "Dairy",        1.05, 2.39,  "DAI002", "Al Rawabi",          "Al Rawabi",   40, 120),
    ("Greek Yogurt 400g",      "Dairy",        1.30, 3.29,  "DAI003", "Chobani",            "Chobani",     35, 100),
    ("Cheddar Cheese 200g",    "Dairy",        2.20, 4.99,  "DAI004", "Kraft Foods",        "Kraft",       25, 80),
    ("Butter 250g",            "Dairy",        1.80, 3.99,  "DAI005", "Lurpak",             "Lurpak",      30, 90),
    ("Heavy Cream 200ml",      "Dairy",        1.50, 3.49,  "DAI006", "President",          "President",   20, 60),

    ("White Bread 600g",       "Bakery",       0.60, 1.49,  "BAK001", "Modern Bakeries",    "Wonder",      40, 120),
    ("Whole Wheat Bread",      "Bakery",       0.75, 1.99,  "BAK002", "Modern Bakeries",    "Wonder",      30, 90),
    ("Croissant 6-pack",       "Bakery",       1.10, 2.99,  "BAK003", "Patisserie Co.",     "Fresh",       20, 60),
    ("Pita Bread 8-pack",      "Bakery",       0.50, 1.29,  "BAK004", "Sunbulah",           "Sunbulah",    35, 100),

    ("Tomatoes 1kg",           "Produce",      0.80, 1.99,  "PRO001", "Fresh Farms LLC",    "Local",       50, 150),
    ("Bananas 1kg",            "Produce",      0.55, 1.49,  "PRO002", "Chiquita",           "Chiquita",    60, 180),
    ("Apples Gala 1kg",        "Produce",      1.20, 2.99,  "PRO003", "Fresh Farms LLC",    "Local",       40, 120),
    ("Cucumber each",          "Produce",      0.20, 0.59,  "PRO004", "Fresh Farms LLC",    "Local",       80, 200),
    ("Potatoes 2kg",           "Produce",      0.90, 2.29,  "PRO005", "Fresh Farms LLC",    "Local",       40, 100),
    ("Onions 1kg",             "Produce",      0.35, 0.99,  "PRO006", "Fresh Farms LLC",    "Local",       50, 150),
    ("Lettuce head",           "Produce",      0.45, 1.29,  "PRO007", "Green Valley",       "Local",       30, 80),

    ("Frozen Peas 1kg",        "Frozen",       0.90, 2.49,  "FRZ001", "Birds Eye",          "Birds Eye",   25, 80),
    ("Frozen Pizza Margherita","Frozen",        2.50, 6.99,  "FRZ002", "Dr. Oetker",         "Dr. Oetker",  20, 60),
    ("Frozen Chicken 1kg",     "Frozen",       3.50, 7.99,  "FRZ003", "Tyson Foods",        "Tyson",       30, 80),
    ("Ice Cream 500ml",        "Frozen",       1.80, 4.49,  "FRZ004", "Baskin Robbins",     "B&R",         20, 60),

    ("Lays Chips 150g",        "Snacks",       0.55, 1.49,  "SNK001", "PepsiCo",            "Lays",        60, 200),
    ("Oreo Cookies 154g",      "Snacks",       0.80, 1.99,  "SNK002", "Mondelēz",           "Oreo",        50, 150),
    ("Pringles 200g",          "Snacks",       1.10, 2.79,  "SNK003", "Kellogg's",          "Pringles",    40, 120),
    ("KitKat 4-finger",        "Snacks",       0.55, 1.29,  "SNK004", "Nestlé",             "KitKat",      80, 250),
    ("Kinder Bueno",           "Snacks",       0.65, 1.49,  "SNK005", "Ferrero",            "Kinder",      70, 200),
    ("Mixed Nuts 200g",        "Snacks",       2.20, 5.49,  "SNK006", "Wonderful",          "Wonderful",   25, 70),

    ("Fairy Dish Soap 500ml",  "Cleaning",     1.20, 2.99,  "CLN001", "P&G",                "Fairy",       20, 60),
    ("Ariel Pods 30-wash",     "Cleaning",     4.50, 9.99,  "CLN002", "P&G",                "Ariel",       15, 40),
    ("Flash Spray 500ml",      "Cleaning",     1.10, 2.49,  "CLN003", "P&G",                "Flash",       15, 40),
    ("Dettol Antiseptic 250ml","Cleaning",     1.80, 3.99,  "CLN004", "Reckitt",            "Dettol",      20, 60),

    ("Head & Shoulders 400ml", "Personal Care",2.50, 5.99,  "PCA001", "P&G",                "H&S",         15, 40),
    ("Dove Soap 100g",         "Personal Care",0.60, 1.49,  "PCA002", "Unilever",           "Dove",        30, 80),
    ("Colgate 100ml",          "Personal Care",0.80, 2.49,  "PCA003", "Colgate",            "Colgate",     25, 70),
    ("Gillette Razor 3-pack",  "Personal Care",3.20, 7.99,  "PCA004", "P&G",                "Gillette",    10, 30),
]

STORES = [
    {"store_id": "S01", "name": "Downtown Branch",    "region": "dubai",     "size": "large",  "multiplier": 1.4},
    {"store_id": "S02", "name": "Marina Branch",      "region": "dubai",     "size": "medium", "multiplier": 1.0},
    {"store_id": "S03", "name": "Deira Branch",       "region": "dubai",     "size": "small",  "multiplier": 0.7},
]

SUPPLIERS = list(set(p[5] for p in PRODUCTS_RAW))


def generate_products() -> pd.DataFrame:
    rows = []
    for i, (name, cat, cost, price, sku_sfx, supplier, brand, min_stock, reorder_qty) in enumerate(PRODUCTS_RAW):
        cat_meta = CATEGORIES[cat]
        shelf_days = cat_meta["shelf_days"]
        expiry = (datetime.today() + timedelta(days=random.randint(1, shelf_days))).strftime("%Y-%m-%d")

        # Some items expiring very soon (waste risk)
        if random.random() < 0.12:
            expiry = (datetime.today() + timedelta(days=random.randint(1, 5))).strftime("%Y-%m-%d")

        for store in STORES:
            base_qty = int(random.uniform(0.5, 2.0) * min_stock * store["multiplier"])
            # Introduce some low-stock and overstock situations
            if random.random() < 0.15:
                base_qty = random.randint(0, int(min_stock * 0.4))  # low stock
            elif random.random() < 0.10:
                base_qty = int(min_stock * random.uniform(3, 5))    # overstock

            rows.append({
                "sku_id": f"SKU-{sku_sfx}-{store['store_id']}",
                "sku_code": f"SKU-{sku_sfx}",
                "name": name,
                "category": cat,
                "brand": brand,
                "supplier": supplier,
                "store_id": store["store_id"],
                "store_name": store["name"],
                "region": store["region"],
                "cost": round(cost, 2),
                "price": round(price, 2),
                "margin_pct": round((price - cost) / price * 100, 1),
                "quantity": base_qty,
                "min_stock": min_stock,
                "reorder_qty": reorder_qty,
                "expiry_date": expiry,
                "lot_number": f"LOT{2024}{str(i).zfill(3)}",
                "shelf_days": shelf_days,
                "barcode": f"{''.join([str(random.randint(0,9)) for _ in range(13)])}",
                "location": f"Aisle {random.randint(1,12)}-{random.choice('ABCDE')}",
                
            })
    df = pd.DataFrame(rows)
    return df


def _weekly_seasonality(day_of_week: int) -> float:
    """Friday/Saturday are highest in UAE."""
    weights = {0: 0.80, 1: 0.78, 2: 0.82, 3: 0.85, 4: 1.20, 5: 1.35, 6: 0.95}
    return weights.get(day_of_week, 1.0)


def _monthly_seasonality(month: int) -> float:
    # Ramadan (March-ish) and December holiday spikes
    weights = {1:0.85, 2:0.87, 3:1.30, 4:1.10, 5:0.90, 6:0.88,
               7:0.85, 8:0.87, 9:0.92, 10:0.95, 11:1.05, 12:1.25}
    return weights.get(month, 1.0)


def generate_sales_history(products_df: pd.DataFrame, days: int = 365) -> pd.DataFrame:
    end_date = datetime.today()
    start_date = end_date - timedelta(days=days)
    date_range = pd.date_range(start_date, end_date, freq="D")

    # Base daily demand per SKU-store (unique)
    skus = products_df[["sku_code", "name", "category", "store_id",
                         "cost", "price", "brand", "supplier"]].drop_duplicates(
        subset=["sku_code", "store_id"]
    )

    store_mult = {"S01": 1.4, "S02": 1.0, "S03": 0.7}
    cat_velocity = {"Beverages": 18, "Dairy": 20, "Bakery": 15, "Produce": 22,
                    "Frozen": 8, "Snacks": 25, "Cleaning": 5, "Personal Care": 4}

    records = []
    for _, sku_row in skus.iterrows():
        base_demand = cat_velocity.get(sku_row["category"], 10) * store_mult[sku_row["store_id"]]
        # Price sensitivity: higher price → lower volume (simple elasticity)
        price_factor = max(0.3, 1.5 - (sku_row["price"] / 10))
        base_demand *= price_factor

        for date in date_range:
            dow_factor   = _weekly_seasonality(date.dayofweek)
            month_factor = _monthly_seasonality(date.month)
            noise        = np.random.lognormal(0, 0.25)
            qty = max(0, int(base_demand * dow_factor * month_factor * noise))

            if qty > 0:
                records.append({
                    "date"     : date.strftime("%Y-%m-%d"),
                    "sku_code" : sku_row["sku_code"],
                    "name"     : sku_row["name"],
                    "category" : sku_row["category"],
                    "brand"    : sku_row["brand"],
                    "supplier" : sku_row["supplier"],
                    "store_id" : sku_row["store_id"],
                    "qty_sold" : qty,
                    "cost"     : sku_row["cost"],
                    "price"    : sku_row["price"],
                    "revenue"  : round(qty * sku_row["price"], 2),
                    "cogs"     : round(qty * sku_row["cost"], 2),
                    "profit"   : round(qty * (sku_row["price"] - sku_row["cost"]), 2),
                })

    df = pd.DataFrame(records)
    df["date"] = pd.to_datetime(df["date"])
    return df.sort_values(["store_id", "sku_code", "date"]).reset_index(drop=True)


def abc_classification(sales_df: pd.DataFrame) -> pd.DataFrame:
    """Classify SKUs by revenue contribution (Pareto)."""
    rev = (sales_df.groupby("sku_code")["revenue"].sum()
           .sort_values(ascending=False).reset_index())
    rev["cumulative_pct"] = rev["revenue"].cumsum() / rev["revenue"].sum() * 100
    def abc(pct):
        if pct <= 70: return "A"
        elif pct <= 90: return "B"
        return "C"
    rev["abc_class"] = rev["cumulative_pct"].apply(abc)
    return rev[["sku_code", "abc_class"]]


def xyz_classification(sales_df: pd.DataFrame) -> pd.DataFrame:
    """Classify SKUs by demand variability (CoV)."""
    weekly = (sales_df.groupby(["sku_code", pd.Grouper(key="date", freq="W")])["qty_sold"]
              .sum().reset_index())
    stats = weekly.groupby("sku_code")["qty_sold"].agg(["mean", "std"])
    stats["cov"] = stats["std"] / stats["mean"].clip(lower=0.01)
    def xyz(cov):
        if cov < 0.5: return "X"    # stable
        elif cov < 1.0: return "Y"  # moderate
        return "Z"                  # erratic
    stats["xyz_class"] = stats["cov"].apply(xyz)
    return stats[["xyz_class"]].reset_index()


def generate_purchases(products_df: pd.DataFrame, days: int = 180) -> pd.DataFrame:
    end = datetime.today()
    records = []
    suppliers = products_df[["supplier", "sku_code", "cost", "reorder_qty"]].drop_duplicates("sku_code")
    for _, row in suppliers.iterrows():
        n_orders = random.randint(3, 12)
        for _ in range(n_orders):
            order_date = end - timedelta(days=random.randint(0, days))
            lead_days = random.randint(1, 5)
            qty = row["reorder_qty"] * random.randint(1, 3)
            records.append({
                "po_number"    : f"PO-{random.randint(100000, 999999)}",
                "order_date"   : order_date.strftime("%Y-%m-%d"),
                "receive_date" : (order_date + timedelta(days=lead_days)).strftime("%Y-%m-%d"),
                "lead_days"    : lead_days,
                "supplier"     : row["supplier"],
                "sku_code"     : row["sku_code"],
                "qty"          : qty,
                "unit_cost"    : row["cost"],
                "total_cost"   : round(qty * row["cost"], 2),
                "status"       : random.choice(["Received", "Received", "Received", "Pending"]),
            })
    df = pd.DataFrame(records)
    df["order_date"] = pd.to_datetime(df["order_date"])
    df["receive_date"] = pd.to_datetime(df["receive_date"])
    return df.sort_values("order_date", ascending=False).reset_index(drop=True)


def generate_waste_records(products_df: pd.DataFrame, sales_df: pd.DataFrame) -> pd.DataFrame:
    """Simulate historical waste events (expired / damaged)."""
    records = []
    perishable_cats = ["Dairy", "Bakery", "Produce"]
    perishable = products_df[products_df["category"].isin(perishable_cats)]
    for _, row in perishable.iterrows():
        n_events = random.randint(0, 4)
        for _ in range(n_events):
            event_date = datetime.today() - timedelta(days=random.randint(1, 90))
            qty = random.randint(1, 15)
            records.append({
                "date"     : event_date.strftime("%Y-%m-%d"),
                "sku_code" : row["sku_code"],
                "name"     : row["name"],
                "category" : row["category"],
                "store_id" : row["store_id"],
                "qty_wasted": qty,
                "cost_wasted": round(qty * row["cost"], 2),
                "reason"   : random.choice(["Expired", "Expired", "Damaged", "Expired"]),
            })
    df = pd.DataFrame(records) if records else pd.DataFrame(columns=[
        "date","sku_code","name","category","store_id","qty_wasted","cost_wasted","reason"
    ])
    df["date"] = pd.to_datetime(df["date"])
    return df


def generate_promotions() -> pd.DataFrame:
    today = datetime.today()
    promos = [
        {"promo_id": "PROMO001", "name": "Ramadan Bundle",    "sku_code": "SKU-BEV001", "discount_pct": 15, "start": today - timedelta(days=20), "end": today + timedelta(days=10), "uplift_pct": 35},
        {"promo_id": "PROMO002", "name": "Weekend Fresh",     "sku_code": "SKU-PRO001", "discount_pct": 20, "start": today - timedelta(days=5),  "end": today + timedelta(days=2),  "uplift_pct": 45},
        {"promo_id": "PROMO003", "name": "Snack Attack",      "sku_code": "SKU-SNK001", "discount_pct": 10, "start": today - timedelta(days=30), "end": today - timedelta(days=2),  "uplift_pct": 28},
        {"promo_id": "PROMO004", "name": "Dairy Deal",        "sku_code": "SKU-DAI001", "discount_pct": 12, "start": today + timedelta(days=3),  "end": today + timedelta(days=14), "uplift_pct": 30},
        {"promo_id": "PROMO005", "name": "Cleaning Week",     "sku_code": "SKU-CLN002", "discount_pct": 25, "start": today - timedelta(days=7),  "end": today + timedelta(days=7),  "uplift_pct": 60},
    ]
    df = pd.DataFrame(promos)
    df["start"] = pd.to_datetime(df["start"])
    df["end"]   = pd.to_datetime(df["end"])
    df["is_active"] = (df["start"] <= today) & (df["end"] >= today)
    df["status"] = df.apply(lambda r: "Active" if r.is_active else ("Upcoming" if r["start"] > today else "Ended"), axis=1)
    return df


# ─── Master loader ────────────────────────────────────────────────────────────

_CACHE: dict = {}

def get_data(force_refresh: bool = False) -> dict:
    global _CACHE
    if _CACHE and not force_refresh:
        return _CACHE

    products_df = generate_products()
    sales_df    = generate_sales_history(products_df, days=365)

    abc_df = abc_classification(sales_df)
    xyz_df = xyz_classification(sales_df)

    products_df = products_df.merge(abc_df, on="sku_code", how="left")
    products_df = products_df.merge(xyz_df, on="sku_code", how="left")
    products_df["abc_class"]  = products_df["abc_class"].fillna("C")
    products_df["xyz_class"]  = products_df["xyz_class"].fillna("Z")
    products_df["abc_xyz"]    = products_df["abc_class"] + products_df["xyz_class"]
    products_df["stock_value"] = products_df["quantity"] * products_df["cost"]
    products_df["days_until_expiry"] = (
        pd.to_datetime(products_df["expiry_date"]) - pd.Timestamp.today()
    ).dt.days.clip(lower=0)
    products_df["stock_status"] = products_df.apply(
        lambda r: "Out of Stock" if r.quantity == 0
        else "Critical" if r.quantity < r.min_stock * 0.5
        else "Low" if r.quantity <= r.min_stock
        else "Overstock" if r.quantity > r.min_stock * 3
        else "OK", axis=1
    )

    _CACHE = {
        "products" : products_df,
        "sales"    : sales_df,
        "purchases": generate_purchases(products_df),
        "waste"    : generate_waste_records(products_df, sales_df),
        "promotions": generate_promotions(),
        "stores"   : STORES,
        "categories": list(CATEGORIES.keys()),
    }
    return _CACHE
