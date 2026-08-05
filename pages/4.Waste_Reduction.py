"""
pages/4.Waste_Reduction.py
Waste analysis, dead stock detection, and clearance recommendations
"""

import streamlit as st
import pandas as pd
import plotly.graph_objects as go
import plotly.express as px
from datetime import datetime

from core.sample_data import get_data
from core.analytics import detect_dead_stock

from pages._auth_header import require_auth

st.set_page_config(page_title="Waste Reduction | GroceryPOS AI", layout="wide")

# ─── Auth Check ───────────────────────────────────────────────────────────────
user = require_auth("view_waste")

st.markdown("""<style>
@import url('https://fonts.googleapis.com/css2?family=JetBrains+Mono:wght@400;600&family=Syne:wght@600;800&display=swap');
html,[class*="css"]{font-family:'Syne',sans-serif;}.block-container{padding:1.5rem 2rem;}
.section-header{font-size:1rem;font-weight:800;color:#00D4AA;letter-spacing:.1em;text-transform:uppercase;border-bottom:1px solid #1f2d45;padding-bottom:8px;margin-bottom:14px;}
</style>""", unsafe_allow_html=True)

st.markdown("# Waste Reduction & Dead Stock")
st.markdown("*Recover margin lost to expiry, damage, and slow-moving inventory*")

data = get_data()
products  = data["products"]
sales_df  = data["sales"]
waste_df  = data["waste"]

# ─── KPIs ─────────────────────────────────────────────────────────────────────
total_waste_cost = waste_df["cost_wasted"].sum() if len(waste_df) else 0
total_waste_qty  = waste_df["qty_wasted"].sum()  if len(waste_df) else 0
waste_pct_cogs   = total_waste_cost / max(1, sales_df["cogs"].sum()) * 100
total_at_risk    = products[products["days_until_expiry"] <= 14]["stock_value"].sum()

k1,k2,k3,k4 = st.columns(4)
k1.metric("Total Waste (90d)",        f"AED {total_waste_cost:,.0f}", delta=f"{total_waste_qty:.0f} units wasted", delta_color="inverse")
k2.metric("Waste % of COGS",          f"{waste_pct_cogs:.2f}%", delta="Industry avg: 3–5%")
k3.metric("Stock At Risk (≤14d)",     f"AED {total_at_risk:,.0f}")
k4.metric("Dead Stock (30d no sale)", f"{len(detect_dead_stock(products, sales_df))} SKUs")

st.markdown("---")
tabs = st.tabs([" Waste Analysis", " Dead Stock", " Waste Trend"])

# ─── Tab 1: Waste Analysis ────────────────────────────────────────────────────
with tabs[0]:
    if len(waste_df) == 0:
        st.info("No waste records found.")
    else:
        col1, col2 = st.columns(2)
        with col1:
            st.markdown('<div class="section-header">Waste by Category</div>', unsafe_allow_html=True)
            by_cat = waste_df.groupby("category")[["qty_wasted","cost_wasted"]].sum().reset_index().sort_values("cost_wasted", ascending=True)
            fig = go.Figure(go.Bar(
                y=by_cat["category"], x=by_cat["cost_wasted"],
                orientation="h",
                marker=dict(color=by_cat["cost_wasted"],
                            colorscale=[[0,"#1a2235"],[1.0,"#EF4444"]]),
                text=by_cat["cost_wasted"].apply(lambda x: f"AED {x:.0f}"),
                textposition="outside",
                textfont=dict(family="JetBrains Mono",size=10),
            ))
            fig.update_layout(
                plot_bgcolor="#111827",paper_bgcolor="#111827",
                font=dict(color="#9CA3AF",family="JetBrains Mono"),
                margin=dict(l=0,r=60,t=10,b=0),height=260,
                xaxis=dict(showgrid=True,gridcolor="#1f2d45",showticklabels=False),
                yaxis=dict(showgrid=False),
            )
            st.plotly_chart(fig, use_container_width=True)

        with col2:
            st.markdown('<div class="section-header">Waste by Reason</div>', unsafe_allow_html=True)
            by_reason = waste_df.groupby("reason")["cost_wasted"].sum().reset_index()
            fig2 = go.Figure(go.Pie(
                labels=by_reason["reason"], values=by_reason["cost_wasted"],
                hole=0.55,
                marker=dict(colors=["#EF4444","#F59E0B","#8B5CF6"]),
                textfont=dict(family="JetBrains Mono",size=10),
            ))
            fig2.update_layout(
                plot_bgcolor="#111827",paper_bgcolor="#111827",
                font=dict(color="#9CA3AF",family="JetBrains Mono"),
                margin=dict(l=0,r=0,t=0,b=0),height=260,
                legend=dict(bgcolor="rgba(0,0,0,0)"),
            )
            st.plotly_chart(fig2, use_container_width=True)

        st.markdown('<div class="section-header">Waste Log</div>', unsafe_allow_html=True)
        disp = waste_df[["date","sku_code","name","category","store_id","qty_wasted","cost_wasted","reason"]].copy()
        disp.columns = ["Date","SKU","Product","Category","Store","Qty Wasted","Cost Wasted","Reason"]
        disp["Date"] = disp["Date"].astype(str).str[:10]
        st.dataframe(
            disp.sort_values("Date",ascending=False),
            hide_index=True, use_container_width=True, height=320,
            column_config={"Cost Wasted": st.column_config.NumberColumn(format="AED %.2f")}
        )


# ─── Tab 2: Dead Stock ────────────────────────────────────────────────────────
with tabs[1]:
    st.markdown('<div class="section-header"> Dead Stock — Zero Sales in Last 30 Days</div>', unsafe_allow_html=True)
    st.markdown("These items tie up working capital with no revenue. Act immediately.")

    dead = detect_dead_stock(products, sales_df, no_sale_days=30)

    if len(dead) == 0:
        st.success("No dead stock detected — all SKUs have sold in the past 30 days!")
    else:
        total_tied = dead["tied_capital"].sum()
        st.warning(f" **AED {total_tied:,.0f}** of working capital is tied up in {len(dead)} dead-stock SKU-store pairs.")

        action_counts = dead["suggested_action"].value_counts()
        col_a,col_b,col_c,col_d = st.columns(4)
        for i, (action, count) in enumerate(action_counts.items()):
            [col_a,col_b,col_c,col_d][i % 4].metric(action, count)

        disp = dead[["sku_code","name","category","store_id","quantity",
                     "cost","tied_capital","days_until_expiry","suggested_action"]].copy()
        disp.columns = ["SKU","Product","Category","Store","Qty","Unit Cost",
                        "Tied Capital","Days to Expiry","Suggested Action"]

        st.dataframe(
            disp,
            hide_index=True, use_container_width=True, height=400,
            column_config={
                "Unit Cost"    : st.column_config.NumberColumn(format="AED %.2f"),
                "Tied Capital" : st.column_config.NumberColumn(format="AED %.2f"),
            }
        )

        # Treemap of tied capital
        fig_tree = px.treemap(
            dead.head(20), path=["category","name"],
            values="tied_capital",
            color="days_until_expiry",
            color_continuous_scale=[[0,"#EF4444"],[0.5,"#F59E0B"],[1.0,"#3B82F6"]],
            color_continuous_midpoint=30,
            title="Dead Stock — Tied Capital by Category",
        )
        fig_tree.update_layout(
            plot_bgcolor="#111827",paper_bgcolor="#111827",
            font=dict(color="#9CA3AF",family="JetBrains Mono"),
            margin=dict(l=0,r=0,t=40,b=0),height=320,
        )
        st.plotly_chart(fig_tree, use_container_width=True)


# ─── Tab 3: Waste Trend ───────────────────────────────────────────────────────
with tabs[2]:
    st.markdown('<div class="section-header">Waste Trend Over Time</div>', unsafe_allow_html=True)

    if len(waste_df) == 0:
        st.info("Insufficient waste data for trend analysis.")
    else:
        waste_df["week"] = pd.to_datetime(waste_df["date"]).dt.to_period("W").dt.start_time
        weekly_waste = waste_df.groupby("week")["cost_wasted"].sum().reset_index()

        fig_trend = go.Figure()
        fig_trend.add_trace(go.Bar(
            x=weekly_waste["week"].astype(str),
            y=weekly_waste["cost_wasted"],
            name="Weekly Waste Cost",
            marker_color="#EF4444",
            opacity=0.8,
        ))
        # Rolling average
        weekly_waste["rolling_avg"] = weekly_waste["cost_wasted"].rolling(4, min_periods=1).mean()
        fig_trend.add_trace(go.Scatter(
            x=weekly_waste["week"].astype(str),
            y=weekly_waste["rolling_avg"],
            name="4-Week Rolling Avg",
            line=dict(color="#F59E0B", width=2),
        ))
        fig_trend.update_layout(
            plot_bgcolor="#111827",paper_bgcolor="#111827",
            font=dict(color="#9CA3AF",family="JetBrains Mono"),
            margin=dict(l=0,r=0,t=10,b=0),height=300,
            xaxis=dict(showgrid=False,tickangle=-30),
            yaxis=dict(showgrid=True,gridcolor="#1f2d45",title="AED"),
            legend=dict(bgcolor="rgba(0,0,0,0)"),
        )
        st.plotly_chart(fig_trend, use_container_width=True)

        # Waste reduction opportunity
        avg_weekly = weekly_waste["cost_wasted"].mean()
        target_reduction = 0.30
        annual_saving = avg_weekly * 52 * target_reduction
        st.success(
            f" **Waste Reduction Opportunity**: Achieving industry-best 2% waste rate "
            f"would save approximately **AED {annual_saving:,.0f}/year** based on current trend."
        )
