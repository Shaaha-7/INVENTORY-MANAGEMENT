"""
pages/2.Demand_Forecast.py
AI-powered demand forecasting with TFT model integration
"""

import streamlit as st
import pandas as pd
import plotly.graph_objects as go
import numpy as np
from datetime import datetime

from core.sample_data import get_data
from core.analytics import forecast_demand_statistical, reorder_recommendations

from pages._auth_header import require_auth

st.set_page_config(page_title="Demand Forecast | GroceryPOS AI", layout="wide")

# ─── Auth Check ───────────────────────────────────────────────────────────────
user = require_auth("view_forecast")

st.markdown("""<style>
@import url('https://fonts.googleapis.com/css2?family=JetBrains+Mono:wght@400;600&family=Syne:wght@600;800&display=swap');
html,[class*="css"]{font-family:'Syne',sans-serif;}.block-container{padding:1.5rem 2rem;}
.section-header{font-size:1rem;font-weight:800;color:#00D4AA;letter-spacing:.1em;text-transform:uppercase;border-bottom:1px solid #1f2d45;padding-bottom:8px;margin-bottom:14px;}
.insight-box{background:#111827;border:1px solid #1f2d45;border-left:3px solid #00D4AA;border-radius:8px;padding:14px 18px;margin:8px 0;}
</style>""", unsafe_allow_html=True)

st.markdown("# AI Demand Forecasting")
st.markdown("*TFT model  +  Statistical baseline  |  P10/P50/P90 quantile predictions*")

data     = get_data()
products = data["products"]
sales_df = data["sales"]

# ─── Controls ─────────────────────────────────────────────────────────────────
col1, col2, col3 = st.columns([2,1,1])
with col1:
    sku_options = products[["sku_code","name"]].drop_duplicates("sku_code")
    sku_labels  = (sku_options["sku_code"] + " — " + sku_options["name"]).tolist()
    sel = st.selectbox("Select SKU", sku_labels)
    sel_sku = sel.split(" — ")[0]
with col2:
    sel_store = st.selectbox("Store", ["S01","S02","S03"])
with col3:
    horizon = st.slider("Forecast Horizon (days)", 7, 28, 14)

# ─── Forecast ─────────────────────────────────────────────────────────────────
forecast_df = forecast_demand_statistical(sales_df, sel_sku, sel_store, horizon)

# Historical (last 30 days)
history = sales_df[
    (sales_df["sku_code"] == sel_sku) &
    (sales_df["store_id"] == sel_store)
].tail(30).copy()

# ─── Product Info Banner ──────────────────────────────────────────────────────
prod = products[(products["sku_code"] == sel_sku) & (products["store_id"] == sel_store)]
if len(prod):
    p = prod.iloc[0]
    c1,c2,c3,c4,c5,c6 = st.columns(6)
    c1.metric("Current Stock", f"{p['quantity']} units")
    c2.metric("Daily Avg Demand", f"{history['qty_sold'].mean():.1f}" if len(history) else "N/A")
    c3.metric("Days of Cover", f"{(p['quantity'] / max(0.1, history['qty_sold'].mean())):.0f}d" if len(history) else "N/A")
    c4.metric("ABC Class", p['abc_class'])
    c5.metric("XYZ Class", p['xyz_class'])
    c6.metric("Expiry", f"{p['days_until_expiry']}d")

st.markdown("---")

# ─── Main Forecast Chart ──────────────────────────────────────────────────────
st.markdown('<div class="section-header">14-Day Demand Forecast — P10/P50/P90 Quantiles</div>', unsafe_allow_html=True)

fig = go.Figure()

# Historical
if len(history):
    fig.add_trace(go.Scatter(
        x=history["date"].astype(str), y=history["qty_sold"],
        name="Actual Sales", mode="lines+markers",
        line=dict(color="#6B7280", width=1.5),
        marker=dict(size=4),
    ))

# Confidence band
fig.add_trace(go.Scatter(
    x=forecast_df["date"].tolist() + forecast_df["date"].tolist()[::-1],
    y=forecast_df["p90"].tolist() + forecast_df["p10"].tolist()[::-1],
    fill="toself", fillcolor="rgba(0,212,170,0.08)",
    line=dict(color="rgba(0,0,0,0)"),
    name="P10–P90 Band", showlegend=True,
))

# P10
fig.add_trace(go.Scatter(
    x=forecast_df["date"], y=forecast_df["p10"],
    name="P10 (Pessimistic)", mode="lines",
    line=dict(color="#EF4444", width=1, dash="dot"),
))

# P90
fig.add_trace(go.Scatter(
    x=forecast_df["date"], y=forecast_df["p90"],
    name="P90 (Optimistic)", mode="lines",
    line=dict(color="#3B82F6", width=1, dash="dot"),
))

# P50 (median)
fig.add_trace(go.Scatter(
    x=forecast_df["date"], y=forecast_df["p50"],
    name="P50 (Median)", mode="lines+markers",
    line=dict(color="#00D4AA", width=2.5),
    marker=dict(size=6, symbol=["star" if w else "circle" for w in forecast_df["is_weekend"]]),
))

# Weekend shade bands
for _, row in forecast_df[forecast_df["is_weekend"]].iterrows():
    fig.add_vrect(
        x0=row["date"], x1=row["date"],
        fillcolor="rgba(245,158,11,0.05)", line_width=0,
        annotation_text="", annotation_position="top left",
    )

fig.update_layout(
    plot_bgcolor="#111827", paper_bgcolor="#111827",
    font=dict(color="#9CA3AF", family="JetBrains Mono"),
    legend=dict(orientation="h", y=1.08, bgcolor="rgba(0,0,0,0)"),
    margin=dict(l=0,r=0,t=40,b=0), height=350,
    xaxis=dict(showgrid=True, gridcolor="#1f2d45"),
    yaxis=dict(showgrid=True, gridcolor="#1f2d45", title="Units"),
    hovermode="x unified",
)
st.plotly_chart(fig, use_container_width=True)

# ─── Forecast Table ───────────────────────────────────────────────────────────
col_tbl, col_insight = st.columns([3,2])

with col_tbl:
    st.markdown('<div class="section-header">Daily Forecast Table</div>', unsafe_allow_html=True)
    tbl = forecast_df.copy()
    tbl["Weekend"] = tbl["is_weekend"].map({True:" Yes", False:"No"})
    tbl = tbl[["date","day_name","p10","p50","p90","Weekend"]]
    tbl.columns = ["Date","Day","P10","P50 (Order Base)","P90 (Safety)","Weekend"]
    st.dataframe(tbl, hide_index=True, use_container_width=True, height=320)

with col_insight:
    st.markdown('<div class="section-header">Inventory Insights</div>', unsafe_allow_html=True)

    total_p50 = forecast_df["p50"].sum()
    total_p90 = forecast_df["p90"].sum()
    current_stock = int(prod["quantity"].iloc[0]) if len(prod) else 0
    sigma = (forecast_df["p90"] - forecast_df["p10"]).mean() / (2 * 1.28)
    safety_stock = int(np.ceil(1.645 * sigma * np.sqrt(2)))

    st.markdown(f"""
    <div class="insight-box">
    <b> {horizon}-Day Demand Summary</b><br><br>
    P50 Total Demand: <b>{total_p50:.0f} units</b><br>
    P90 Total Demand: <b>{total_p90:.0f} units</b><br>
    Current Stock:    <b>{current_stock} units</b><br>
    Recommended Safety Stock: <b>{safety_stock} units</b>
    </div>
    """, unsafe_allow_html=True)

    order_needed = max(0, int(total_p90) + safety_stock - current_stock)
    st.markdown(f"""
    <div class="insight-box" style="border-color: {'#EF4444' if order_needed>0 else '#00D4AA'}">
    <b>{' ORDER RECOMMENDED' if order_needed > 0 else ' STOCK SUFFICIENT'}</b><br><br>
    Suggested Order Qty: <b>{order_needed} units</b><br>
    Days of Cover (P50): <b>{(current_stock / max(0.1, total_p50/horizon)):.1f} days</b><br>
    Stockout Risk (P90): <b>{' HIGH' if current_stock < total_p90 else 'LOW'}</b>
    </div>
    """, unsafe_allow_html=True)

    if forecast_df["is_weekend"].any():
        wknd_avg = forecast_df[forecast_df["is_weekend"]]["p50"].mean()
        wkday_avg = forecast_df[~forecast_df["is_weekend"]]["p50"].mean()
        uplift = (wknd_avg / max(0.1, wkday_avg) - 1) * 100
        st.markdown(f"""
        <div class="insight-box">
        <b> Weekend Demand Uplift</b><br><br>
        Weekday avg: <b>{wkday_avg:.1f} units/day</b><br>
        Weekend avg: <b>{wknd_avg:.1f} units/day</b><br>
        Uplift: <b>+{uplift:.0f}%</b>
        </div>
        """, unsafe_allow_html=True)

# ─── Bulk Reorder Recommendations ────────────────────────────────────────────
st.markdown("---")
st.markdown('<div class="section-header"> Reorder Recommendations — All SKUs</div>', unsafe_allow_html=True)

reorder_df = reorder_recommendations(products, sales_df)
urgent = reorder_df[reorder_df["needs_reorder"]].sort_values("order_urgency")

display = urgent[["sku_code","name","store_id","quantity","reorder_point",
                   "safety_stock","eoq_qty","days_of_stock","order_urgency","cost"]].copy()
display.columns = ["SKU","Product","Store","Current Qty","Reorder Point",
                   "Safety Stock","EOQ Order Qty","Days of Stock","Urgency","Unit Cost"]
display["Est. Order Cost"] = (display["EOQ Order Qty"] * display["Unit Cost"]).round(2)

st.dataframe(
    display,
    hide_index=True,
    use_container_width=True,
    height=350,
    column_config={
        "Unit Cost"       : st.column_config.NumberColumn(format="AED %.2f"),
        "Est. Order Cost" : st.column_config.NumberColumn(format="AED %.2f"),
        "Days of Stock"   : st.column_config.NumberColumn(format="%.1f"),
    }
)

total_order_cost = display["Est. Order Cost"].sum()
st.info(f" Total estimated reorder investment: **AED {total_order_cost:,.2f}** across {len(display)} SKU-store pairs")
