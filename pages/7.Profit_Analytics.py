"""
pages/7.Profit_Analytics.py
Deep P&L analysis: margin leaders, category contribution, cash flow projection
"""

import streamlit as st
import pandas as pd
import plotly.graph_objects as go
import plotly.express as px
import numpy as np

from core.sample_data import get_data
from core.analytics import profit_attribution, cash_flow_projection

from pages._auth_header import require_auth

st.set_page_config(page_title="Profit Analytics | GroceryPOS AI", layout="wide")

# ─── Auth Check ───────────────────────────────────────────────────────────────
user = require_auth("view_analytics")

st.markdown("""<style>
@import url('https://fonts.googleapis.com/css2?family=JetBrains+Mono:wght@400;600&family=Syne:wght@600;800&display=swap');
html,[class*="css"]{font-family:'Syne',sans-serif;}.block-container{padding:1.5rem 2rem;}
.section-header{font-size:1rem;font-weight:800;color:#00D4AA;letter-spacing:.1em;text-transform:uppercase;border-bottom:1px solid #1f2d45;padding-bottom:8px;margin-bottom:14px;}
</style>""", unsafe_allow_html=True)

st.markdown("# Profit Analytics")
st.markdown("*Full P&L breakdown, margin champions, cash flow projection, and contribution analysis*")

data       = get_data()
sales_df   = data["sales"]
purchases  = data["purchases"]
waste_df   = data["waste"]

# Date filter
period = st.selectbox("Period", ["Last 30 Days","Last 90 Days","Last 365 Days"], index=1)
days   = {"Last 30 Days":30,"Last 90 Days":90,"Last 365 Days":365}[period]
cutoff = pd.Timestamp.today() - pd.Timedelta(days=days)
filtered = sales_df[sales_df["date"] >= cutoff]

pa = profit_attribution(filtered)

# ─── P&L Summary ──────────────────────────────────────────────────────────────
st.markdown('<div class="section-header">P&L Summary</div>', unsafe_allow_html=True)

waste_period = waste_df[pd.to_datetime(waste_df["date"]) >= cutoff]["cost_wasted"].sum() if len(waste_df) else 0
net_profit   = pa["total_profit"] - waste_period

c1,c2,c3,c4,c5,c6 = st.columns(6)
c1.metric("Gross Revenue",    f"AED {pa['total_revenue']:,.0f}")
c2.metric("COGS",             f"AED {pa['total_cogs']:,.0f}",           delta_color="inverse")
c3.metric("Gross Profit",     f"AED {pa['total_profit']:,.0f}")
c4.metric("Gross Margin",     f"{pa['overall_margin']}%")
c5.metric("Waste Loss",       f"AED {waste_period:,.0f}",               delta_color="inverse")
c6.metric("Net Operating Profit", f"AED {net_profit:,.0f}")

st.markdown("---")

# ─── Waterfall Chart ──────────────────────────────────────────────────────────
st.markdown('<div class="section-header">Profit Waterfall</div>', unsafe_allow_html=True)

fig_wf = go.Figure(go.Waterfall(
    orientation="v",
    measure=["absolute","relative","relative","relative","total"],
    x=["Revenue","COGS","Gross Profit","Waste Loss","Net Profit"],
    textposition="outside",
    text=[f"AED {pa['total_revenue']:,.0f}",
          f"-AED {pa['total_cogs']:,.0f}",
          f"AED {pa['total_profit']:,.0f}",
          f"-AED {waste_period:,.0f}",
          f"AED {net_profit:,.0f}"],
    y=[pa["total_revenue"], -pa["total_cogs"], 0, -waste_period, 0],
    connector=dict(line=dict(color="#1f2d45")),
    increasing=dict(marker=dict(color="#00D4AA")),
    decreasing=dict(marker=dict(color="#EF4444")),
    totals=dict(marker=dict(color="#3B82F6")),
))
fig_wf.update_layout(
    plot_bgcolor="#111827",paper_bgcolor="#111827",
    font=dict(color="#9CA3AF",family="JetBrains Mono"),
    margin=dict(l=0,r=0,t=10,b=0),height=300,
    xaxis=dict(showgrid=False),
    yaxis=dict(showgrid=True,gridcolor="#1f2d45"),
    showlegend=False,
)
st.plotly_chart(fig_wf, use_container_width=True)

# ─── Margin Leaders & Laggards ────────────────────────────────────────────────
col_lead, col_lag = st.columns(2)

with col_lead:
    st.markdown('<div class="section-header"> Margin Champions (Top 10)</div>', unsafe_allow_html=True)
    leaders = pa["margin_leaders"].copy()
    leaders["margin_pct"] = leaders["margin_pct"].astype(str) + "%"
    leaders["profit"] = leaders["profit"].round(2)
    leaders["revenue"] = leaders["revenue"].round(2)
    st.dataframe(
        leaders[["sku_code","profit","revenue","margin_pct","qty"]],
        hide_index=True, use_container_width=True, height=280,
        column_config={
            "profit"     : st.column_config.NumberColumn("Profit",  format="AED %.2f"),
            "revenue"    : st.column_config.NumberColumn("Revenue", format="AED %.2f"),
            "margin_pct" : st.column_config.TextColumn("Margin"),
        }
    )

with col_lag:
    st.markdown('<div class="section-header"> Margin Laggards (Bottom 10)</div>', unsafe_allow_html=True)
    laggards = pa["margin_laggards"].copy()
    laggards["margin_pct"] = laggards["margin_pct"].astype(str) + "%"
    laggards["profit"] = laggards["profit"].round(2)
    st.dataframe(
        laggards[["sku_code","profit","revenue","margin_pct","qty"]],
        hide_index=True, use_container_width=True, height=280,
        column_config={
            "profit"     : st.column_config.NumberColumn("Profit",  format="AED %.2f"),
            "revenue"    : st.column_config.NumberColumn("Revenue", format="AED %.2f"),
            "margin_pct" : st.column_config.TextColumn("Margin"),
        }
    )

# ─── Category Contribution (Pareto) ───────────────────────────────────────────
st.markdown('<div class="section-header">Category Contribution Analysis</div>', unsafe_allow_html=True)

cat_df = pa["by_category"].copy()
cat_df = cat_df.sort_values("profit", ascending=False)
cat_df["cum_profit_pct"] = cat_df["profit"].cumsum() / cat_df["profit"].sum() * 100
cat_df["margin_pct"] = (cat_df["profit"] / cat_df["revenue"] * 100).round(1)

fig_pareto = go.Figure()
fig_pareto.add_trace(go.Bar(
    x=cat_df["category"], y=cat_df["profit"],
    name="Profit",
    marker=dict(color=cat_df["profit"],
                colorscale=[[0,"#1a2235"],[1.0,"#00D4AA"]]),
    yaxis="y",
))
fig_pareto.add_trace(go.Scatter(
    x=cat_df["category"], y=cat_df["cum_profit_pct"],
    name="Cumulative %", mode="lines+markers",
    line=dict(color="#F59E0B", width=2.5),
    yaxis="y2",
))
fig_pareto.add_hline(y=80, line_dash="dash", line_color="#6B7280",
                     yref="y2", annotation_text="80% threshold")
fig_pareto.update_layout(
    yaxis2=dict(title="Cumulative %", overlaying="y", side="right",
                showgrid=False, range=[0,110]),
    plot_bgcolor="#111827",paper_bgcolor="#111827",
    font=dict(color="#9CA3AF",family="JetBrains Mono"),
    margin=dict(l=0,r=50,t=10,b=0),height=300,
    xaxis=dict(showgrid=False),
    yaxis=dict(showgrid=True,gridcolor="#1f2d45",title="Profit (AED)"),
    legend=dict(bgcolor="rgba(0,0,0,0)"),
)
st.plotly_chart(fig_pareto, use_container_width=True)

# ─── Cash Flow Projection ──────────────────────────────────────────────────────
st.markdown('<div class="section-header"> 8-Week Cash Flow Projection</div>', unsafe_allow_html=True)

cf_df = cash_flow_projection(sales_df, purchases)

fig_cf = go.Figure()
fig_cf.add_trace(go.Bar(
    x=cf_df["week"], y=cf_df["inflow"],
    name="Inflow (Sales)", marker_color="#00D4AA", opacity=0.8
))
fig_cf.add_trace(go.Bar(
    x=cf_df["week"], y=[-v for v in cf_df["outflow"]],
    name="Outflow (Purchases)", marker_color="#EF4444", opacity=0.8
))
fig_cf.add_trace(go.Scatter(
    x=cf_df["week"], y=cf_df["cumulative_cash"],
    name="Cumulative Net Cash", mode="lines+markers",
    line=dict(color="#F59E0B", width=2.5),
    yaxis="y2",
))
fig_cf.update_layout(
    yaxis2=dict(title="Cumulative (AED)", overlaying="y", side="right", showgrid=False),
    plot_bgcolor="#111827",paper_bgcolor="#111827",
    font=dict(color="#9CA3AF",family="JetBrains Mono"),
    margin=dict(l=0,r=50,t=10,b=0),height=300,
    barmode="relative",
    xaxis=dict(showgrid=False,tickangle=-30),
    yaxis=dict(showgrid=True,gridcolor="#1f2d45",title="Weekly AED"),
    legend=dict(bgcolor="rgba(0,0,0,0)"),
)
st.plotly_chart(fig_cf, use_container_width=True)

st.caption("Projection based on 8-week trailing averages with ±10% noise simulation. Use for working capital planning only.")

# ─── Brand Performance ────────────────────────────────────────────────────────
st.markdown('<div class="section-header">Brand Performance Ranking</div>', unsafe_allow_html=True)
brand_df = pa["by_brand"].copy()
brand_df["margin_pct"] = (brand_df["profit"] / brand_df["revenue"] * 100).round(1)

fig_brand = px.bar(
    brand_df.head(15), x="profit", y="brand", orientation="h",
    color="margin_pct",
    color_continuous_scale=[[0,"#1a2235"],[0.5,"#3B82F6"],[1.0,"#00D4AA"]],
    text=brand_df.head(15)["profit"].apply(lambda x: f"AED {x:,.0f}"),
    labels={"profit":"Total Profit (AED)","brand":"Brand","margin_pct":"Margin %"},
)
fig_brand.update_traces(textposition="outside")
fig_brand.update_layout(
    plot_bgcolor="#111827",paper_bgcolor="#111827",
    font=dict(color="#9CA3AF",family="JetBrains Mono"),
    margin=dict(l=0,r=60,t=10,b=0),height=400,
    xaxis=dict(showgrid=True,gridcolor="#1f2d45",showticklabels=False),
    yaxis=dict(showgrid=False),
    coloraxis_colorbar=dict(title="Margin %"),
)
st.plotly_chart(fig_brand, use_container_width=True)
