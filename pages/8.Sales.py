"""
pages/8.Sales.py
Sales history, transaction drill-down, revenue trends
"""

import streamlit as st
import pandas as pd
import plotly.graph_objects as go
import plotly.express as px

from core.sample_data import get_data

from pages._auth_header import require_auth

st.set_page_config(page_title="Sales | GroceryPOS AI", layout="wide")

# ─── Auth Check ───────────────────────────────────────────────────────────────
user = require_auth("view_sales")

st.markdown("""<style>
@import url('https://fonts.googleapis.com/css2?family=JetBrains+Mono:wght@400;600&family=Syne:wght@600;800&display=swap');
html,[class*="css"]{font-family:'Syne',sans-serif;}.block-container{padding:1.5rem 2rem;}
.section-header{font-size:1rem;font-weight:800;color:#00D4AA;letter-spacing:.1em;text-transform:uppercase;border-bottom:1px solid #1f2d45;padding-bottom:8px;margin-bottom:14px;}
</style>""", unsafe_allow_html=True)

st.markdown("# Sales History")

data     = get_data()
sales_df = data["sales"]

# ─── Filters ──────────────────────────────────────────────────────────────────
col1, col2, col3, col4 = st.columns(4)
with col1:
    period = st.selectbox("Period", ["Last 7 Days","Last 30 Days","Last 90 Days","All Time"], index=1)
with col2:
    cats = ["All"] + sorted(sales_df["category"].unique().tolist())
    sel_cat = st.selectbox("Category", cats)
with col3:
    stores = ["All"] + sorted(sales_df["store_id"].unique().tolist())
    sel_store = st.selectbox("Store", stores)
with col4:
    brands = ["All"] + sorted(sales_df["brand"].unique().tolist())[:20]
    sel_brand = st.selectbox("Brand", brands)

days_map = {"Last 7 Days":7,"Last 30 Days":30,"Last 90 Days":90,"All Time":365}
cutoff = pd.Timestamp.today() - pd.Timedelta(days=days_map[period])

filt = sales_df[sales_df["date"] >= cutoff]
if sel_cat   != "All": filt = filt[filt["category"]  == sel_cat]
if sel_store != "All": filt = filt[filt["store_id"]   == sel_store]
if sel_brand != "All": filt = filt[filt["brand"]      == sel_brand]

# ─── KPIs ─────────────────────────────────────────────────────────────────────
k1,k2,k3,k4,k5 = st.columns(5)
k1.metric("Revenue",      f"AED {filt['revenue'].sum():,.0f}")
k2.metric("Profit",       f"AED {filt['profit'].sum():,.0f}")
k3.metric("Margin",       f"{(filt['profit'].sum()/max(1,filt['revenue'].sum())*100):.1f}%")
k4.metric("Units Sold",   f"{filt['qty_sold'].sum():,}")
k5.metric("Transactions", f"{len(filt):,}")

st.markdown("---")

# ─── Revenue Trend ────────────────────────────────────────────────────────────
st.markdown('<div class="section-header">Revenue & Profit Trend</div>', unsafe_allow_html=True)

daily = filt.groupby("date")[["revenue","profit","qty_sold"]].sum().reset_index()
daily["rolling_rev"] = daily["revenue"].rolling(7, min_periods=1).mean()

fig = go.Figure()
fig.add_trace(go.Bar(x=daily["date"], y=daily["revenue"], name="Daily Revenue",
                     marker_color="#1d4ed8", opacity=0.6))
fig.add_trace(go.Scatter(x=daily["date"], y=daily["rolling_rev"], name="7-Day Avg",
                          line=dict(color="#00D4AA", width=2.5)))
fig.add_trace(go.Scatter(x=daily["date"], y=daily["profit"], name="Profit",
                          line=dict(color="#F59E0B", width=1.5, dash="dot"),
                          yaxis="y2"))
fig.update_layout(
    yaxis2=dict(overlaying="y", side="right", showgrid=False),
    plot_bgcolor="#111827",paper_bgcolor="#111827",
    font=dict(color="#9CA3AF",family="JetBrains Mono"),
    margin=dict(l=0,r=50,t=10,b=0),height=280,
    xaxis=dict(showgrid=False),
    yaxis=dict(showgrid=True,gridcolor="#1f2d45"),
    legend=dict(bgcolor="rgba(0,0,0,0)"),
    barmode="overlay",
)
st.plotly_chart(fig, use_container_width=True)

# ─── Top SKUs ─────────────────────────────────────────────────────────────────
col_top, col_map = st.columns([3,2])

with col_top:
    st.markdown('<div class="section-header">Top 15 Products by Revenue</div>', unsafe_allow_html=True)
    top = (filt.groupby(["sku_code","name","category"])
           .agg(revenue=("revenue","sum"), profit=("profit","sum"), qty=("qty_sold","sum"))
           .reset_index()
           .sort_values("revenue", ascending=False)
           .head(15))
    top["margin"] = (top["profit"]/top["revenue"]*100).round(1)

    fig_top = go.Figure(go.Bar(
        y=top["name"].str[:22], x=top["revenue"],
        orientation="h",
        marker=dict(color=top["margin"],
                    colorscale=[[0,"#1a2235"],[0.5,"#3B82F6"],[1.0,"#00D4AA"]]),
        text=top["revenue"].apply(lambda x: f"AED {x:,.0f}"),
        textposition="outside",
        textfont=dict(size=9, family="JetBrains Mono"),
    ))
    fig_top.update_layout(
        plot_bgcolor="#111827",paper_bgcolor="#111827",
        font=dict(color="#9CA3AF",family="JetBrains Mono"),
        margin=dict(l=0,r=60,t=0,b=0),height=380,
        xaxis=dict(showgrid=True,gridcolor="#1f2d45",showticklabels=False),
        yaxis=dict(showgrid=False,autorange="reversed"),
    )
    st.plotly_chart(fig_top, use_container_width=True)

with col_map:
    st.markdown('<div class="section-header">Revenue Share by Category</div>', unsafe_allow_html=True)
    cat_rev = filt.groupby("category")["revenue"].sum().reset_index()
    fig_pie = go.Figure(go.Pie(
        labels=cat_rev["category"], values=cat_rev["revenue"],
        hole=0.5,
        textfont=dict(family="JetBrains Mono",size=10),
    ))
    fig_pie.update_layout(
        plot_bgcolor="#111827",paper_bgcolor="#111827",
        font=dict(color="#9CA3AF",family="JetBrains Mono"),
        margin=dict(l=0,r=0,t=0,b=0),height=380,
        legend=dict(bgcolor="rgba(0,0,0,0)", font=dict(size=9)),
    )
    st.plotly_chart(fig_pie, use_container_width=True)

# ─── Sales Table ──────────────────────────────────────────────────────────────
st.markdown('<div class="section-header">Transaction Detail</div>', unsafe_allow_html=True)

disp = filt[["date","sku_code","name","category","store_id","qty_sold",
             "price","cost","revenue","profit"]].copy()
disp["date"] = disp["date"].astype(str).str[:10]
disp["margin"] = (disp["profit"]/disp["revenue"]*100).round(1)
disp.columns = ["Date","SKU","Product","Category","Store","Qty","Price","Cost",
                "Revenue","Profit","Margin %"]

st.dataframe(
    disp.sort_values("Date",ascending=False).head(500),
    hide_index=True, use_container_width=True, height=360,
    column_config={
        "Price"    : st.column_config.NumberColumn(format="AED %.2f"),
        "Cost"     : st.column_config.NumberColumn(format="AED %.2f"),
        "Revenue"  : st.column_config.NumberColumn(format="AED %.2f"),
        "Profit"   : st.column_config.NumberColumn(format="AED %.2f"),
        "Margin %" : st.column_config.NumberColumn(format="%.1f%%"),
    }
)

csv = disp.to_csv(index=False)
st.download_button("Export Sales Data", csv, "sales_export.csv", "text/csv")
