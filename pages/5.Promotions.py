"""
pages/5.Promotions.py
Promotion ROI calculator, active/planned promotions, uplift analysis
"""

import streamlit as st
import pandas as pd
import plotly.graph_objects as go
import plotly.express as px
import numpy as np
from datetime import datetime, timedelta

from core.sample_data import get_data
from core.analytics import promo_roi

from pages._auth_header import require_auth

st.set_page_config(page_title="Promotions | GroceryPOS AI", layout="wide")

# ─── Auth Check ───────────────────────────────────────────────────────────────
user = require_auth("view_promotions")

st.markdown("""<style>
@import url('https://fonts.googleapis.com/css2?family=JetBrains+Mono:wght@400;600&family=Syne:wght@600;800&display=swap');
html,[class*="css"]{font-family:'Syne',sans-serif;}.block-container{padding:1.5rem 2rem;}
.section-header{font-size:1rem;font-weight:800;color:#00D4AA;letter-spacing:.1em;text-transform:uppercase;border-bottom:1px solid #1f2d45;padding-bottom:8px;margin-bottom:14px;}
.roi-pos{color:#00D4AA;font-weight:700;font-family:'JetBrains Mono',monospace;}
.roi-neg{color:#EF4444;font-weight:700;font-family:'JetBrains Mono',monospace;}
</style>""", unsafe_allow_html=True)

st.markdown("# Promotions ROI Manager")
st.markdown("*Model promotion profitability before launch. Only run promos with positive incremental profit.*")

data       = get_data()
products   = data["products"]
sales_df   = data["sales"]
promos_df  = data["promotions"]

tabs = st.tabs([" Active Promotions", " ROI Calculator", " Promo Performance"])

# ─── Tab 1: Active Promotions ─────────────────────────────────────────────────
with tabs[0]:
    col_act, col_up, col_end = st.columns(3)

    active   = promos_df[promos_df["status"] == "Active"]
    upcoming = promos_df[promos_df["status"] == "Upcoming"]
    ended    = promos_df[promos_df["status"] == "Ended"]

    col_act.metric("Active Promotions", len(active))
    col_up.metric("Upcoming",           len(upcoming))
    col_end.metric("Ended",             len(ended))

    st.markdown("---")
    st.markdown('<div class="section-header">Current Promotions</div>', unsafe_allow_html=True)

    for _, promo in promos_df.sort_values("status").iterrows():
        color = {"Active":"#00D4AA","Upcoming":"#3B82F6","Ended":"#6B7280"}[promo["status"]]
        badge_color = {"Active":"#0f2e22","Upcoming":"#172040","Ended":"#1a1a1a"}[promo["status"]]

        with st.container():
            c1,c2,c3,c4,c5 = st.columns([2,1.5,1,1,1])
            with c1:
                st.markdown(f"**{promo['name']}**")
                st.caption(f"{promo['sku_code']} | {promo['start'].strftime('%d %b')} – {promo['end'].strftime('%d %b %Y')}")
            c2.markdown(f"<span style='color:{color};font-weight:700'> {promo['status']}</span>", unsafe_allow_html=True)
            c3.metric("Discount", f"{promo['discount_pct']}%")
            c4.metric("Exp. Uplift", f"+{promo['uplift_pct']}%")
            with c5:
                days_left = (promo["end"] - pd.Timestamp.today()).days
                st.metric("Days Left", max(0, days_left))
        st.divider()


# ─── Tab 2: ROI Calculator ────────────────────────────────────────────────────
with tabs[1]:
    st.markdown('<div class="section-header">Promotion ROI Simulator</div>', unsafe_allow_html=True)

    col_form, col_result = st.columns([1,1])

    with col_form:
        skus = products[["sku_code","name","cost","price"]].drop_duplicates("sku_code")
        sku_labels = (skus["sku_code"] + " — " + skus["name"]).tolist()
        sel = st.selectbox("Product", sku_labels, key="promo_sku")
        sel_sku = sel.split(" — ")[0]
        prod_row = skus[skus["sku_code"] == sel_sku].iloc[0]

        cost_price    = st.number_input("Cost Price (AED)",    value=float(prod_row["cost"]),  step=0.05)
        regular_price = st.number_input("Regular Price (AED)", value=float(prod_row["price"]), step=0.05)
        discount_pct  = st.slider("Discount (%)", 5, 60, 20)
        baseline_qty  = st.number_input(
            "Baseline Daily Qty",
            value=float(sales_df[sales_df["sku_code"]==sel_sku]["qty_sold"].mean() or 10),
            step=1.0
        )
        uplift_pct    = st.slider("Expected Demand Uplift (%)", 5, 150, 35,
                                  help="% increase in quantity sold during promotion")
        duration_days = st.slider("Promotion Duration (days)", 3, 30, 7)

    with col_result:
        result = promo_roi(cost_price, regular_price, discount_pct,
                           baseline_qty, duration_days, uplift_pct)

        promo_price = regular_price * (1 - discount_pct/100)

        c1,c2 = st.columns(2)
        c1.metric("Promo Price", f"AED {promo_price:.2f}",
                  delta=f"-AED {regular_price - promo_price:.2f}")
        c2.metric("ROI", f"{result['roi_pct']:.1f}%",
                  delta="Profitable " if result["profitable"] else "Loss ",
                  delta_color="normal" if result["profitable"] else "inverse")

        c3,c4 = st.columns(2)
        c3.metric("Incremental Profit",
                  f"AED {result['incremental_profit']:.2f}",
                  delta="vs baseline" )
        c4.metric("Total Units Sold", f"{result['total_qty_sold']:.0f}",
                  delta=f"+{result['uplift_qty']:.0f} uplift units")

        color = "#00D4AA" if result["profitable"] else "#EF4444"
        st.markdown(f"""
        <div style="background:#111827;border:1px solid #1f2d45;border-left:4px solid {color};
                    border-radius:8px;padding:16px 20px;margin-top:12px;">
        <b>{' PROFITABLE — RUN THIS PROMOTION' if result['profitable'] else ' NOT PROFITABLE — DO NOT RUN'}</b><br><br>
        Baseline Profit (no promo): AED {result['baseline_profit']:.2f}<br>
        Promo Period Profit: AED {result['promo_profit']:.2f}<br>
        Incremental Profit: <b>AED {result['incremental_profit']:.2f}</b><br>
        Breakeven Uplift Needed: <b>{result['breakeven_uplift_pct']:.1f}%</b> (you entered {uplift_pct}%)
        </div>
        """, unsafe_allow_html=True)

    # Sensitivity chart — ROI vs discount
    st.markdown('<div class="section-header">ROI Sensitivity — Discount % vs Uplift %</div>', unsafe_allow_html=True)
    discounts = list(range(5, 55, 5))
    uplifts   = [15, 25, 40, 60, 80]

    z_data = []
    for u in uplifts:
        row = []
        for d in discounts:
            r = promo_roi(cost_price, regular_price, d, baseline_qty, duration_days, u)
            row.append(r["roi_pct"])
        z_data.append(row)

    fig_heat = go.Figure(go.Heatmap(
        z=z_data,
        x=[f"{d}%" for d in discounts],
        y=[f"{u}% uplift" for u in uplifts],
        colorscale=[[0,"#EF4444"],[0.4,"#1a2235"],[0.6,"#1a2235"],[1.0,"#00D4AA"]],
        zmid=0,
        text=[[f"{v:.0f}%" for v in row] for row in z_data],
        texttemplate="%{text}",
        textfont=dict(size=10,family="JetBrains Mono"),
        hoverinfo="skip",
    ))
    fig_heat.update_layout(
        plot_bgcolor="#111827",paper_bgcolor="#111827",
        font=dict(color="#9CA3AF",family="JetBrains Mono"),
        margin=dict(l=0,r=0,t=10,b=0),height=280,
        xaxis=dict(title="Discount %"),
        yaxis=dict(title="Demand Uplift %"),
    )
    st.plotly_chart(fig_heat, use_container_width=True)
    st.caption("Green = profitable |  Red = loss-making | Use this to find the safe discount zone for each SKU")


# ─── Tab 3: Promo Performance ─────────────────────────────────────────────────
with tabs[2]:
    st.markdown('<div class="section-header">Historical Promotion Impact</div>', unsafe_allow_html=True)

    # Simulate comparing promo vs non-promo periods for existing promos
    perf_rows = []
    for _, promo in promos_df.iterrows():
        sku_sales = sales_df[sales_df["sku_code"] == promo["sku_code"]]
        promo_period = sku_sales[
            (sku_sales["date"] >= promo["start"]) &
            (sku_sales["date"] <= promo["end"])
        ]
        non_promo = sku_sales[sku_sales["date"] < promo["start"]].tail(
            max(1, len(promo_period))
        )
        avg_promo  = promo_period["qty_sold"].mean() if len(promo_period) else 0
        avg_before = non_promo["qty_sold"].mean()    if len(non_promo)    else 1
        actual_uplift = (avg_promo / max(0.1, avg_before) - 1) * 100

        rev_promo   = promo_period["revenue"].sum() if len(promo_period) else 0
        profit_promo= promo_period["profit"].sum()  if len(promo_period) else 0

        perf_rows.append({
            "Promo Name"      : promo["name"],
            "SKU"             : promo["sku_code"],
            "Status"          : promo["status"],
            "Discount %"      : promo["discount_pct"],
            "Expected Uplift" : promo["uplift_pct"],
            "Actual Uplift %"  : round(actual_uplift, 1),
            "Promo Revenue"   : round(rev_promo, 2),
            "Promo Profit"    : round(profit_promo, 2),
            "Performance"     : " Exceeded" if actual_uplift > promo["uplift_pct"]
                                else " Below Target" if actual_uplift > 0
                                else " No Uplift",
        })

    perf_df = pd.DataFrame(perf_rows)
    st.dataframe(
        perf_df, hide_index=True, use_container_width=True,
        column_config={
            "Promo Revenue" : st.column_config.NumberColumn(format="AED %.2f"),
            "Promo Profit"  : st.column_config.NumberColumn(format="AED %.2f"),
            "Actual Uplift %": st.column_config.NumberColumn(format="%.1f%%"),
        }
    )
