"""
core/analytics.py
Profit-maximisation analytics engine:
  - Dynamic pricing (elasticity-based)
  - EOQ / Reorder optimisation
  - Waste / markdown engine
  - Demand forecasting (statistical proxy, TFT hooks)
  - Promotion ROI calculator
  - Dead stock detection
  - Supplier scorecard
  - Cash flow projection
"""

import math
import numpy as np
import pandas as pd
from datetime import datetime, timedelta


# ─── 1. DYNAMIC PRICING ENGINE ────────────────────────────────────────────────

def price_elasticity(sales_df: pd.DataFrame, sku_code: str) -> float:
    """
    Estimate price elasticity of demand from sales history.
    Uses weekly aggregation + log-log regression proxy.
    Returns elasticity (negative number; e.g. -1.8 means 10% price ↑ → 18% qty ↓)
    """
    sku_sales = sales_df[sales_df["sku_code"] == sku_code].copy()
    if len(sku_sales) < 30:
        return -1.5  # default assumption

    sku_sales["week"] = sku_sales["date"].dt.isocalendar().week
    weekly = sku_sales.groupby("week").agg(qty=("qty_sold","sum"), price=("price","mean"))
    weekly = weekly[weekly["qty"] > 0]

    if len(weekly) < 4:
        return -1.5

    log_p = np.log(weekly["price"])
    log_q = np.log(weekly["qty"])
    cov_pq = np.cov(log_p, log_q)
    if cov_pq[0, 0] == 0:
        return -1.5
    return float(cov_pq[0, 1] / cov_pq[0, 0])


def optimal_price(current_price: float, cost: float, elasticity: float) -> dict:
    """
    Compute profit-maximising price using monopoly pricing rule:
        P* = cost × (|ε| / (|ε| - 1))
    Only valid when |ε| > 1.
    """
    e = abs(elasticity)
    if e <= 1.0:
        e = 1.5  # constrain to elastic range

    optimal = cost * (e / (e - 1))
    optimal = max(cost * 1.10, min(optimal, current_price * 1.5))  # guardrails

    # Revenue uplift estimate
    pct_change = (optimal - current_price) / current_price
    qty_change = elasticity * pct_change  # elastic response
    current_margin = (current_price - cost) / current_price
    new_margin = (optimal - cost) / optimal
    rev_change_pct = (1 + pct_change) * (1 + qty_change) - 1

    return {
        "current_price"   : round(current_price, 2),
        "optimal_price"   : round(optimal, 2),
        "elasticity"      : round(elasticity, 2),
        "current_margin"  : round(current_margin * 100, 1),
        "new_margin"      : round(new_margin * 100, 1),
        "rev_change_pct"  : round(rev_change_pct * 100, 1),
        "recommendation"  : "Increase" if optimal > current_price else "Decrease",
    }


def markdown_price(current_price: float, cost: float, days_to_expiry: int,
                   current_stock: int, daily_velocity: float) -> dict:
    """
    Recommend markdown to clear perishable stock before expiry.
    Target: sell all stock with ≥1 day buffer.
    """
    buffer_days = max(1, days_to_expiry - 1)
    required_velocity = current_stock / max(buffer_days, 1)

    if daily_velocity <= 0:
        markdown_pct = 50  # drastic if no movement
    else:
        velocity_ratio = required_velocity / daily_velocity
        # More markdown needed as ratio increases (demand shortfall)
        markdown_pct = min(70, max(0, (velocity_ratio - 1) * 25))

    markdown_price = max(cost * 0.95, current_price * (1 - markdown_pct / 100))
    projected_qty  = int(daily_velocity * buffer_days * (1 + markdown_pct * 0.015))
    waste_risk_qty = max(0, current_stock - projected_qty)
    waste_cost     = round(waste_risk_qty * cost, 2)
    markdown_revenue = round(min(current_stock, projected_qty) * markdown_price, 2)
    full_revenue     = round(min(current_stock, projected_qty) * current_price, 2)

    return {
        "days_to_expiry"    : days_to_expiry,
        "current_stock"     : current_stock,
        "daily_velocity"    : round(daily_velocity, 1),
        "required_velocity" : round(required_velocity, 1),
        "markdown_pct"      : round(markdown_pct, 1),
        "markdown_price"    : round(markdown_price, 2),
        "projected_sold"    : projected_qty,
        "waste_risk_qty"    : waste_risk_qty,
        "waste_cost_avoided": round(waste_risk_qty * cost, 2),
        "urgency"           : "CRITICAL" if days_to_expiry <= 2 else
                              "HIGH" if days_to_expiry <= 5 else "MEDIUM",
    }


# ─── 2. REORDER / EOQ OPTIMISATION ───────────────────────────────────────────

HOLDING_COST_RATE = 0.25   # 25% of unit cost per year
ORDERING_COST     = 50.0   # fixed cost per purchase order (AED)


def eoq(annual_demand: float, unit_cost: float,
        holding_rate: float = HOLDING_COST_RATE,
        ordering_cost: float = ORDERING_COST) -> dict:
    """
    Economic Order Quantity formula.
    EOQ = √(2 × D × S / (H × C))
    """
    H = holding_rate * unit_cost
    if H <= 0 or annual_demand <= 0:
        return {"eoq": 0, "order_frequency_days": 0, "annual_holding_cost": 0, "annual_ordering_cost": 0}

    q = math.sqrt(2 * annual_demand * ordering_cost / H)
    order_freq_days = max(1, int(365 / max(1, annual_demand / q)))
    annual_holding  = (q / 2) * H
    annual_ordering = (annual_demand / q) * ordering_cost

    return {
        "eoq"                    : math.ceil(q),
        "order_frequency_days"   : order_freq_days,
        "annual_holding_cost"    : round(annual_holding, 2),
        "annual_ordering_cost"   : round(annual_ordering, 2),
        "total_annual_cost"      : round(annual_holding + annual_ordering, 2),
    }


def reorder_recommendations(products_df: pd.DataFrame,
                             sales_df: pd.DataFrame) -> pd.DataFrame:
    """Generate reorder recommendations for all products."""
    # Daily demand per SKU-store
    daily = (sales_df.groupby(["sku_code", "store_id"])["qty_sold"]
             .mean().reset_index().rename(columns={"qty_sold": "avg_daily_demand"}))

    df = products_df.merge(daily, on=["sku_code", "store_id"], how="left")
    df["avg_daily_demand"] = df["avg_daily_demand"].fillna(1)

    # Safety stock (z=1.65, lead_time=2 days, std ≈ 30% of mean)
    df["safety_stock"]   = np.ceil(1.65 * df["avg_daily_demand"] * 0.3 * math.sqrt(2))
    df["reorder_point"]  = np.ceil(df["avg_daily_demand"] * 2 + df["safety_stock"])
    df["needs_reorder"]  = df["quantity"] <= df["reorder_point"]
    df["days_of_stock"]  = (df["quantity"] / df["avg_daily_demand"].clip(lower=0.1)).round(1)

    # EOQ
    df["annual_demand"]  = df["avg_daily_demand"] * 365
    df["eoq_qty"]        = df.apply(
        lambda r: eoq(r.annual_demand, r.cost)["eoq"], axis=1
    )
    df["order_urgency"] = df.apply(
        lambda r: "URGENT" if r.quantity <= 0
        else "HIGH" if r.needs_reorder and r.days_of_stock < 3
        else "MEDIUM" if r.needs_reorder
        else "OK", axis=1
    )
    return df


# ─── 3. DEMAND FORECASTING (Statistical baseline + TFT hook) ─────────────────

def forecast_demand_statistical(
    sales_df: pd.DataFrame,
    sku_code: str,
    store_id: str,
    horizon_days: int = 14,
) -> pd.DataFrame:
    """
    Statistical demand forecast using Exponential Smoothing + seasonality.
    This is the fallback when TFT model is not loaded.
    Alpha = 0.3 (smooth), seasonal factors from empirical weekly pattern.
    """
    sku_sales = sales_df[
        (sales_df["sku_code"] == sku_code) &
        (sales_df["store_id"] == store_id)
    ].copy().sort_values("date")

    if len(sku_sales) < 7:
        avg = 10.0
    else:
        # Exponential smoothing
        alpha = 0.3
        smoothed = float(sku_sales["qty_sold"].iloc[0])
        for val in sku_sales["qty_sold"].values[1:]:
            smoothed = alpha * val + (1 - alpha) * smoothed
        avg = smoothed

    # Weekly seasonality factors (UAE: Fri/Sat peak)
    dow_factors = {0: 0.80, 1: 0.78, 2: 0.82, 3: 0.85, 4: 1.20, 5: 1.35, 6: 0.95}

    forecast_rows = []
    today = datetime.today()
    for i in range(1, horizon_days + 1):
        date = today + timedelta(days=i)
        factor = dow_factors[date.weekday()]
        p50 = avg * factor
        p10 = max(0, p50 * 0.65)
        p90 = p50 * 1.45
        noise_seed = np.random.normal(1.0, 0.08)
        forecast_rows.append({
            "date"     : date.strftime("%Y-%m-%d"),
            "day_name" : date.strftime("%a"),
            "p10"      : round(p10 * noise_seed, 1),
            "p50"      : round(p50 * noise_seed, 1),
            "p90"      : round(p90 * noise_seed, 1),
            "is_weekend": date.weekday() >= 4,
        })

    return pd.DataFrame(forecast_rows)


# ─── 4. PROMOTION ROI ────────────────────────────────────────────────────────

def promo_roi(
    cost_price: float,
    regular_price: float,
    discount_pct: float,
    baseline_daily_qty: float,
    promo_duration_days: int,
    uplift_pct: float = 30.0,
) -> dict:
    """
    Calculate promotion ROI and whether it's profitable.
    ROI = (incremental_profit - lost_margin) / total_investment
    """
    promo_price    = regular_price * (1 - discount_pct / 100)
    margin_loss_pu = regular_price - promo_price     # margin given up per unit on baseline
    baseline_total = baseline_daily_qty * promo_duration_days
    uplift_qty     = baseline_total * uplift_pct / 100
    total_qty      = baseline_total + uplift_qty

    # Profit at promo price
    promo_profit   = total_qty * (promo_price - cost_price)
    # Counterfactual profit (no promo)
    baseline_profit= baseline_total * (regular_price - cost_price)
    # Net incremental profit
    incremental    = promo_profit - baseline_profit
    roi_pct        = (incremental / max(1, baseline_profit)) * 100

    return {
        "promo_price"         : round(promo_price, 2),
        "total_qty_sold"      : round(total_qty, 1),
        "baseline_qty"        : round(baseline_total, 1),
        "uplift_qty"          : round(uplift_qty, 1),
        "promo_profit"        : round(promo_profit, 2),
        "baseline_profit"     : round(baseline_profit, 2),
        "incremental_profit"  : round(incremental, 2),
        "roi_pct"             : round(roi_pct, 1),
        "profitable"          : incremental > 0,
        "breakeven_uplift_pct": round(
            max(0, (baseline_total * margin_loss_pu) /
                max(0.01, baseline_total * (promo_price - cost_price)) * 100), 1
        ),
    }


# ─── 5. DEAD STOCK DETECTION ──────────────────────────────────────────────────

def detect_dead_stock(
    products_df: pd.DataFrame,
    sales_df: pd.DataFrame,
    no_sale_days: int = 30,
) -> pd.DataFrame:
    """
    Flag SKUs with zero sales in the last `no_sale_days` and positive stock.
    These tie up working capital.
    """
    cutoff = pd.Timestamp.today() - pd.Timedelta(days=no_sale_days)
    recent_sold = (sales_df[sales_df["date"] >= cutoff]
                   .groupby(["sku_code", "store_id"])["qty_sold"].sum()
                   .reset_index().rename(columns={"qty_sold": "recent_qty"}))

    dead = products_df.merge(recent_sold, on=["sku_code","store_id"], how="left")
    dead["recent_qty"] = dead["recent_qty"].fillna(0)
    dead = dead[(dead["recent_qty"] == 0) & (dead["quantity"] > 0)].copy()
    dead["tied_capital"] = (dead["quantity"] * dead["cost"]).round(2)
    dead["suggested_action"] = dead.apply(
        lambda r: "Urgent Markdown" if r.days_until_expiry < 14
        else "Markdown 30%" if r.days_until_expiry < 60
        else "Supplier Return" if r.quantity > r.reorder_qty * 2
        else "Bundle Promotion", axis=1
    )
    return dead.sort_values("tied_capital", ascending=False)


# ─── 6. SUPPLIER SCORECARD ───────────────────────────────────────────────────

def supplier_scorecard(purchases_df: pd.DataFrame) -> pd.DataFrame:
    """Score suppliers on: on-time delivery, lead time consistency, total spend."""
    purchases_df = purchases_df.copy()
    purchases_df["promised_lead"] = 3   # assumed SLA (days)
    purchases_df["on_time"] = purchases_df["lead_days"] <= purchases_df["promised_lead"]

    score = purchases_df.groupby("supplier").agg(
        total_orders  = ("po_number", "count"),
        total_spend   = ("total_cost", "sum"),
        avg_lead_days = ("lead_days", "mean"),
        on_time_rate  = ("on_time", "mean"),
        lead_std      = ("lead_days", "std"),
    ).reset_index()

    score["avg_lead_days"]  = score["avg_lead_days"].round(1)
    score["on_time_rate"]   = (score["on_time_rate"] * 100).round(1)
    score["lead_std"]       = score["lead_std"].fillna(0).round(2)
    score["reliability_score"] = (
        score["on_time_rate"] * 0.5 +
        (5 - score["avg_lead_days"].clip(1, 5)) / 5 * 30 +
        (1 - score["lead_std"].clip(0, 2) / 2) * 20
    ).round(1)
    score["grade"] = pd.cut(score["reliability_score"],
                            bins=[0,50,65,80,90,100],
                            labels=["F","D","C","B","A"])
    return score.sort_values("reliability_score", ascending=False)


# ─── 7. CASH FLOW PROJECTION ──────────────────────────────────────────────────

def cash_flow_projection(
    sales_df: pd.DataFrame,
    purchases_df: pd.DataFrame,
    weeks_ahead: int = 8,
) -> pd.DataFrame:
    """Project weekly cash inflows (sales) and outflows (purchases) forward."""
    # Historical weekly sales revenue
    sales_weekly = (sales_df.groupby(pd.Grouper(key="date", freq="W"))["revenue"]
                    .sum().reset_index().rename(columns={"date":"week","revenue":"inflow"}))
    avg_weekly_inflow = sales_weekly["inflow"].tail(8).mean()
    # Historical weekly purchase outflows
    if len(purchases_df):
        pur = purchases_df.copy()
        pur["week"] = pd.to_datetime(pur["order_date"]).dt.to_period("W").dt.start_time
        pur_weekly  = pur.groupby("week")["total_cost"].sum().reset_index()
        avg_weekly_outflow = pur_weekly["total_cost"].tail(8).mean()
    else:
        avg_weekly_outflow = avg_weekly_inflow * 0.55

    rows = []
    today = pd.Timestamp.today()
    cumulative = 0.0
    for w in range(weeks_ahead):
        week_start = today + timedelta(weeks=w)
        noise_in   = np.random.normal(1.0, 0.08)
        noise_out  = np.random.normal(1.0, 0.10)
        inflow     = avg_weekly_inflow  * noise_in
        outflow    = avg_weekly_outflow * noise_out
        net        = inflow - outflow
        cumulative += net
        rows.append({
            "week"           : week_start.strftime("%Y-%m-%d"),
            "inflow"         : round(inflow, 2),
            "outflow"        : round(outflow, 2),
            "net_cashflow"   : round(net, 2),
            "cumulative_cash": round(cumulative, 2),
        })
    return pd.DataFrame(rows)


# ─── 8. PROFIT ATTRIBUTION ───────────────────────────────────────────────────

def profit_attribution(sales_df: pd.DataFrame) -> dict:
    """Break down total profit by category, brand, store, day-of-week."""
    by_cat   = sales_df.groupby("category")[["revenue","cogs","profit"]].sum().reset_index()
    by_brand = sales_df.groupby("brand")[["revenue","profit"]].sum().reset_index().sort_values("profit", ascending=False).head(15)
    by_store = sales_df.groupby("store_id")[["revenue","profit"]].sum().reset_index()
    by_dow   = sales_df.copy()
    by_dow["dow"] = pd.to_datetime(by_dow["date"]).dt.day_name()
    by_dow   = by_dow.groupby("dow")[["revenue","profit"]].mean().reset_index()

    # Monthly trend
    monthly  = (sales_df.groupby(pd.Grouper(key="date", freq="M"))
                [["revenue","profit"]].sum().reset_index())

    # Margin leaderboard
    margin_df = sales_df.groupby("sku_code").agg(
        revenue=("revenue","sum"), profit=("profit","sum"), qty=("qty_sold","sum")
    ).reset_index()
    margin_df["margin_pct"] = (margin_df["profit"] / margin_df["revenue"] * 100).round(1)

    return {
        "by_category": by_cat,
        "by_brand"   : by_brand,
        "by_store"   : by_store,
        "by_dow"     : by_dow,
        "monthly"    : monthly,
        "margin_leaders" : margin_df.nlargest(10, "margin_pct"),
        "margin_laggards": margin_df.nsmallest(10, "margin_pct"),
        "total_revenue"  : round(sales_df["revenue"].sum(), 2),
        "total_profit"   : round(sales_df["profit"].sum(), 2),
        "total_cogs"     : round(sales_df["cogs"].sum(), 2),
        "overall_margin" : round(sales_df["profit"].sum() / max(1,sales_df["revenue"].sum()) * 100, 1),
    }
