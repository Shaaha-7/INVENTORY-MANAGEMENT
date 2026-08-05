"""
pages/1.Inventory.py
Complete inventory management with ABC-XYZ matrix, stock health, expiry tracking
"""

import streamlit as st
import pandas as pd
import plotly.graph_objects as go
import plotly.express as px
from datetime import datetime

from core.sample_data import get_data
from pages._auth_header import require_auth

st.set_page_config(page_title="Inventory | GroceryPOS AI", layout="wide")

# ─── Auth Check ───────────────────────────────────────────────────────────────
user = require_auth("view_inventory")

st.markdown("""<style>
@import url('https://fonts.googleapis.com/css2?family=JetBrains+Mono:wght@400;600&family=Syne:wght@600;800&display=swap');
html,[class*="css"]{font-family:'Syne',sans-serif;}
.block-container{padding:1.5rem 2rem;}
.section-header{font-size:1rem;font-weight:800;color:#00D4AA;letter-spacing:.1em;text-transform:uppercase;border-bottom:1px solid #1f2d45;padding-bottom:8px;margin-bottom:14px;}
</style>""", unsafe_allow_html=True)

st.markdown("# Inventory Management")

data = get_data()
products_df = data["products"].copy()

# ─── Filters ──────────────────────────────────────────────────────────────────
col_f1, col_f2, col_f3, col_f4 = st.columns(4)
with col_f1:
    cats = ["All"] + sorted(products_df["category"].unique().tolist())
    sel_cat = st.selectbox("Category", cats)
with col_f2:
    stores = ["All"] + sorted(products_df["store_id"].unique().tolist())
    sel_store = st.selectbox("Store", stores)
with col_f3:
    statuses = ["All", "Out of Stock", "Critical", "Low", "OK", "Overstock"]
    sel_status = st.selectbox("Stock Status", statuses)
with col_f4:
    abc_filter = st.multiselect("ABC Class", ["A","B","C"], default=["A","B","C"])

filt = products_df.copy()
if sel_cat   != "All": filt = filt[filt["category"] == sel_cat]
if sel_store != "All": filt = filt[filt["store_id"] == sel_store]
if sel_status!= "All": filt = filt[filt["stock_status"] == sel_status]
if abc_filter: filt = filt[filt["abc_class"].isin(abc_filter)]

# ─── KPIs ─────────────────────────────────────────────────────────────────────
k1,k2,k3,k4,k5 = st.columns(5)
k1.metric("Total SKUs",       f"{len(filt):,}")
k2.metric("Stock Value (AED)",f"AED {filt['stock_value'].sum():,.0f}")
k3.metric("Out of Stock",     f"{len(filt[filt['stock_status']=='Out of Stock'])}",
          delta=f"-{len(filt[filt['stock_status']=='Out of Stock'])} units needed", delta_color="inverse")
k4.metric("Expiring ≤7d",     f"{len(filt[filt['days_until_expiry']<=7])}")
k5.metric("Overstock Items",  f"{len(filt[filt['stock_status']=='Overstock'])}")

st.markdown("---")

# ─── ABC-XYZ Matrix ───────────────────────────────────────────────────────────
col_left, col_right = st.columns([3,2])

with col_left:
    st.markdown('<div class="section-header">ABC-XYZ Matrix — Inventory Strategy</div>', unsafe_allow_html=True)

    matrix = filt.groupby(["abc_class","xyz_class"]).agg(
        count=("sku_code","nunique"),
        stock_value=("stock_value","sum"),
    ).reset_index()

    pivot_count = matrix.pivot(index="abc_class", columns="xyz_class", values="count").fillna(0)
    pivot_value = matrix.pivot(index="abc_class", columns="xyz_class", values="stock_value").fillna(0)

    for cls in ["A","B","C"]:
        if cls not in pivot_count.index:
            pivot_count.loc[cls] = 0
            pivot_value.loc[cls] = 0
    for col in ["X","Y","Z"]:
        if col not in pivot_count.columns:
            pivot_count[col] = 0
            pivot_value[col] = 0

    pivot_count = pivot_count.loc[["A","B","C"], ["X","Y","Z"]]
    pivot_value = pivot_value.loc[["A","B","C"], ["X","Y","Z"]]

    text = [[f"<b>{int(pivot_count.loc[r,c])} SKUs</b><br>AED {pivot_value.loc[r,c]:,.0f}"
             for c in ["X","Y","Z"]] for r in ["A","B","C"]]

    strategy_labels = {
        ("A","X"): "High-Priority / Tight Control",
        ("A","Y"): "Close Monitor / Buffer Stock",
        ("A","Z"): "Critical — Needs Forecasting",
        ("B","X"): "Periodic Review",
        ("B","Y"): "Standard EOQ",
        ("B","Z"): "Safety Stock + Review",
        ("C","X"): "Simple Reorder Point",
        ("C","Y"): "Periodic / Low Priority",
        ("C","Z"): "Consider Discontinue",
    }

    fig_matrix = go.Figure(go.Heatmap(
        z=pivot_count.values,
        x=["X — Stable","Y — Variable","Z — Erratic"],
        y=["A — High Value","B — Mid Value","C — Low Value"],
        colorscale=[[0,"#1a2235"],[0.4,"#1d4ed8"],[1.0,"#00D4AA"]],
        text=text,
        texttemplate="%{text}",
        textfont=dict(size=11, family="JetBrains Mono"),
        hoverinfo="skip",
    ))
    fig_matrix.update_layout(
        plot_bgcolor="#111827", paper_bgcolor="#111827",
        font=dict(color="#9CA3AF", family="JetBrains Mono"),
        margin=dict(l=0,r=0,t=10,b=0), height=260,
        xaxis=dict(side="top"), yaxis=dict(autorange="reversed"),
    )
    st.plotly_chart(fig_matrix, use_container_width=True)

    st.caption("**AX** = Tight control + daily review | **CZ** = Consider discontinue or supplier return")

with col_right:
    st.markdown('<div class="section-header">Stock Health Distribution</div>', unsafe_allow_html=True)
    health = filt["stock_status"].value_counts().reset_index()
    health.columns = ["status","count"]
    colors = {"Out of Stock":"#EF4444","Critical":"#F97316","Low":"#F59E0B","OK":"#00D4AA","Overstock":"#8B5CF6"}
    fig_h = go.Figure(go.Pie(
        labels=health["status"], values=health["count"],
        hole=0.6,
        marker=dict(colors=[colors.get(s,"#6B7280") for s in health["status"]]),
        textfont=dict(family="JetBrains Mono",size=10),
    ))
    fig_h.update_layout(
        plot_bgcolor="#111827",paper_bgcolor="#111827",
        font=dict(color="#9CA3AF",family="JetBrains Mono"),
        margin=dict(l=0,r=0,t=0,b=0),height=260,
        legend=dict(orientation="v",bgcolor="rgba(0,0,0,0)"),
    )
    st.plotly_chart(fig_h, use_container_width=True)

# ─── Expiry Timeline ──────────────────────────────────────────────────────────
st.markdown('<div class="section-header">⏰ Expiry Risk Timeline</div>', unsafe_allow_html=True)

expiry_df = filt[filt["days_until_expiry"] < 30].copy()
if len(expiry_df):
    expiry_df["urgency"] = expiry_df["days_until_expiry"].apply(
        lambda d: "CRITICAL (≤2d)" if d<=2 else "HIGH (3-7d)" if d<=7 else "MEDIUM (8-30d)"
    )
    expiry_df["waste_value"] = (expiry_df["quantity"] * expiry_df["cost"]).round(2)

    fig_exp = px.scatter(
        expiry_df, x="days_until_expiry", y="waste_value",
        color="urgency", size="quantity",
        hover_data=["name","store_id","quantity","expiry_date"],
        color_discrete_map={
            "CRITICAL (≤2d)":"#EF4444",
            "HIGH (3-7d)":"#F59E0B",
            "MEDIUM (8-30d)":"#3B82F6"
        },
        labels={"days_until_expiry":"Days Until Expiry","waste_value":"Potential Waste Value (AED)"},
    )
    fig_exp.update_layout(
        plot_bgcolor="#111827",paper_bgcolor="#111827",
        font=dict(color="#9CA3AF",family="JetBrains Mono"),
        margin=dict(l=0,r=0,t=10,b=0),height=250,
        xaxis=dict(showgrid=True,gridcolor="#1f2d45"),
        yaxis=dict(showgrid=True,gridcolor="#1f2d45"),
        legend=dict(bgcolor="rgba(0,0,0,0)"),
    )
    st.plotly_chart(fig_exp, use_container_width=True)
else:
    st.success("No items expiring within 30 days in this selection.")

# ─── Product Table ────────────────────────────────────────────────────────────
st.markdown('<div class="section-header">Product Catalog</div>', unsafe_allow_html=True)

display_cols = ["sku_code","name","category","store_id","quantity","min_stock",
                "cost","price","margin_pct","stock_status","abc_class","xyz_class",
                "days_until_expiry","stock_value"]

display_df = filt[display_cols].copy()
display_df.columns = ["SKU","Product","Category","Store","Qty","Min Stock",
                       "Cost","Price","Margin %","Status","ABC","XYZ",
                       "Days to Expiry","Stock Value"]

st.dataframe(
    display_df,
    hide_index=True,
    use_container_width=True,
    height=400,
    column_config={
        "Status"       : st.column_config.TextColumn(),
        "Margin %"     : st.column_config.NumberColumn(format="%.1f%%"),
        "Cost"         : st.column_config.NumberColumn(format="AED %.2f"),
        "Price"        : st.column_config.NumberColumn(format="AED %.2f"),
        "Stock Value"  : st.column_config.NumberColumn(format="AED %.2f"),
        "Days to Expiry": st.column_config.NumberColumn(),
    }
)

csv = display_df.to_csv(index=False)
st.download_button("Export CSV", csv, "inventory.csv", "text/csv")
