"""
pages/6.Suppliers.py
Supplier scorecard, spend analysis, lead time reliability
"""

import streamlit as st
import pandas as pd
import plotly.graph_objects as go
import plotly.express as px

from core.sample_data import get_data
from core.analytics import supplier_scorecard

from pages._auth_header import require_auth

st.set_page_config(page_title="Suppliers | GroceryPOS AI", layout="wide")

# ─── Auth Check ───────────────────────────────────────────────────────────────
user = require_auth("view_suppliers")

st.markdown("""<style>
@import url('https://fonts.googleapis.com/css2?family=JetBrains+Mono:wght@400;600&family=Syne:wght@600;800&display=swap');
html,[class*="css"]{font-family:'Syne',sans-serif;}.block-container{padding:1.5rem 2rem;}
.section-header{font-size:1rem;font-weight:800;color:#00D4AA;letter-spacing:.1em;text-transform:uppercase;border-bottom:1px solid #1f2d45;padding-bottom:8px;margin-bottom:14px;}
</style>""", unsafe_allow_html=True)

st.markdown("# Supplier Intelligence")
st.markdown("*Scorecard, spend concentration, lead time reliability, negotiation leverage*")

data     = get_data()
purchases= data["purchases"]
products = data["products"]

if len(purchases) == 0:
    st.warning("No purchase records found.")
    st.stop()

scorecard = supplier_scorecard(purchases)

# ─── KPIs ─────────────────────────────────────────────────────────────────────
k1,k2,k3,k4 = st.columns(4)
k1.metric("Total Suppliers",        scorecard["supplier"].nunique())
k2.metric("Total Spend (AED)",      f"AED {scorecard['total_spend'].sum():,.0f}")
k3.metric("Avg On-Time Rate",       f"{scorecard['on_time_rate'].mean():.1f}%")
k4.metric("Avg Lead Time",          f"{scorecard['avg_lead_days'].mean():.1f} days")

st.markdown("---")

col_left, col_right = st.columns([3,2])

with col_left:
    st.markdown('<div class="section-header">Supplier Scorecard</div>', unsafe_allow_html=True)

    score_disp = scorecard.copy()
    score_disp.columns = ["Supplier","Orders","Total Spend","Avg Lead (d)","On-Time %","Lead Std","Score","Grade"]

    st.dataframe(
        score_disp,
        hide_index=True, use_container_width=True, height=300,
        column_config={
            "Total Spend"  : st.column_config.NumberColumn(format="AED {:,.0f}"),
            "On-Time %"    : st.column_config.NumberColumn(format="%.1f%%"),
            "Score"        : st.column_config.ProgressColumn("Score", min_value=0, max_value=100, format="%.1f"),
        }
    )

with col_right:
    st.markdown('<div class="section-header">Spend Concentration</div>', unsafe_allow_html=True)
    top_suppliers = scorecard.nlargest(8, "total_spend")
    fig = go.Figure(go.Pie(
        labels=top_suppliers["supplier"],
        values=top_suppliers["total_spend"],
        hole=0.5,
        textfont=dict(family="JetBrains Mono", size=9),
    ))
    fig.update_layout(
        plot_bgcolor="#111827",paper_bgcolor="#111827",
        font=dict(color="#9CA3AF",family="JetBrains Mono"),
        margin=dict(l=0,r=0,t=0,b=0),height=280,
        legend=dict(bgcolor="rgba(0,0,0,0)", font=dict(size=9)),
    )
    st.plotly_chart(fig, use_container_width=True)

# ─── Lead Time vs On-Time Scatter ─────────────────────────────────────────────
st.markdown('<div class="section-header">Reliability Matrix — Lead Time vs On-Time Rate</div>', unsafe_allow_html=True)

fig2 = px.scatter(
    scorecard,
    x="avg_lead_days", y="on_time_rate",
    size="total_spend", color="reliability_score",
    hover_name="supplier",
    hover_data={"total_spend": ":,.0f", "reliability_score": ":.1f"},
    color_continuous_scale=[[0,"#EF4444"],[0.5,"#F59E0B"],[1.0,"#00D4AA"]],
    labels={"avg_lead_days":"Average Lead Time (days)","on_time_rate":"On-Time Delivery Rate (%)"},
    size_max=40,
)
fig2.add_hline(y=90, line_dash="dash", line_color="#6B7280", annotation_text="90% SLA target")
fig2.add_vline(x=3,  line_dash="dash", line_color="#6B7280", annotation_text="3d target")
fig2.update_layout(
    plot_bgcolor="#111827",paper_bgcolor="#111827",
    font=dict(color="#9CA3AF",family="JetBrains Mono"),
    margin=dict(l=0,r=0,t=10,b=0),height=340,
    xaxis=dict(showgrid=True,gridcolor="#1f2d45"),
    yaxis=dict(showgrid=True,gridcolor="#1f2d45",range=[50,105]),
    coloraxis_showscale=True,
)
st.plotly_chart(fig2, use_container_width=True)
st.caption("**Top-right quadrant** = Best suppliers (fast + reliable) | **Bottom-left** = Renegotiate or switch")

# ─── Purchase History ──────────────────────────────────────────────────────────
st.markdown('<div class="section-header">Purchase Order History</div>', unsafe_allow_html=True)

sel_sup = st.selectbox("Filter by Supplier", ["All"] + sorted(purchases["supplier"].unique().tolist()))
pur_disp = purchases.copy() if sel_sup == "All" else purchases[purchases["supplier"] == sel_sup]

pur_disp = pur_disp[["po_number","order_date","receive_date","lead_days",
                       "supplier","sku_code","qty","unit_cost","total_cost","status"]].copy()
pur_disp["order_date"]   = pur_disp["order_date"].astype(str).str[:10]
pur_disp["receive_date"] = pur_disp["receive_date"].astype(str).str[:10]
pur_disp.columns = ["PO #","Order Date","Receive Date","Lead (d)",
                    "Supplier","SKU","Qty","Unit Cost","Total Cost","Status"]

st.dataframe(
    pur_disp.head(100),
    hide_index=True, use_container_width=True, height=350,
    column_config={
        "Unit Cost"  : st.column_config.NumberColumn(format="AED %.2f"),
        "Total Cost" : st.column_config.NumberColumn(format="AED %.2f"),
    }
)

csv = pur_disp.to_csv(index=False)
st.download_button("Export Purchase History", csv, "purchases.csv", "text/csv")
