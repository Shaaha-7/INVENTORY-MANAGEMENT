"""
pages/3.Pricing_Optimizer.py
Dynamic pricing engine: elasticity estimation, optimal price, markdown engine
"""

import streamlit as st
import pandas as pd
import plotly.graph_objects as go
import plotly.express as px
import numpy as np

from core.sample_data import get_data
from core.analytics import price_elasticity, optimal_price, markdown_price

from pages._auth_header import require_auth

st.set_page_config(page_title="Pricing | GroceryPOS AI", layout="wide")

# ─── Auth Check ───────────────────────────────────────────────────────────────
user = require_auth("view_pricing")

st.markdown("""<style>
@import url('https://fonts.googleapis.com/css2?family=JetBrains+Mono:wght@400;600&family=Syne:wght@600;800&display=swap');
html,[class*="css"]{font-family:'Syne',sans-serif;}.block-container{padding:1.5rem 2rem;}
.section-header{font-size:1rem;font-weight:800;color:#00D4AA;letter-spacing:.1em;text-transform:uppercase;border-bottom:1px solid #1f2d45;padding-bottom:8px;margin-bottom:14px;}
.insight-box{background:#111827;border:1px solid #1f2d45;border-radius:8px;padding:16px 20px;margin:6px 0;}
.rec-increase{border-left:4px solid #00D4AA;} .rec-decrease{border-left:4px solid #F59E0B;} .rec-markdown{border-left:4px solid #EF4444;}
</style>""", unsafe_allow_html=True)

st.markdown("# Dynamic Pricing Optimizer")
st.markdown("*Maximise margin using price elasticity + markup optimisation + markdown clearance*")

data     = get_data()
products = data["products"]
sales_df = data["sales"]

tabs = st.tabs([" Price Optimiser", " Markdown Engine", " Price Sensitivity Map"])

# ─── Tab 1: Price Optimiser ───────────────────────────────────────────────────
with tabs[0]:
    col_left, col_right = st.columns([2,3])

    with col_left:
        st.markdown('<div class="section-header">Configure</div>', unsafe_allow_html=True)

        skus = products[["sku_code","name","category"]].drop_duplicates("sku_code")
        sku_labels = (skus["sku_code"] + " — " + skus["name"]).tolist()
        sel = st.selectbox("Product", sku_labels)
        sel_sku = sel.split(" — ")[0]

        prod_row = products[products["sku_code"] == sel_sku].iloc[0]
        elasticity = price_elasticity(sales_df, sel_sku)

        current_price = st.number_input("Current Selling Price (AED)",
                                        value=float(prod_row["price"]),
                                        step=0.05, format="%.2f")
        cost = st.number_input("Cost Price (AED)",
                               value=float(prod_row["cost"]),
                               step=0.05, format="%.2f")
        manual_elasticity = st.slider("Price Elasticity (override)",
                                      min_value=-4.0, max_value=-0.5,
                                      value=float(round(elasticity, 1)), step=0.1,
                                      help="Estimated from historical data. More negative = more price-sensitive")

        result = optimal_price(current_price, cost, manual_elasticity)

    with col_right:
        st.markdown('<div class="section-header">Optimisation Result</div>', unsafe_allow_html=True)

        c1,c2,c3 = st.columns(3)
        c1.metric("Current Price", f"AED {result['current_price']}")
        c2.metric("Optimal Price", f"AED {result['optimal_price']}",
                  delta=f"{'▲' if result['optimal_price'] > result['current_price'] else '▼'} {abs(result['optimal_price']-result['current_price']):.2f}")
        c3.metric("Margin Uplift",
                  f"{result['new_margin']}%",
                  delta=f"+{result['new_margin']-result['current_margin']:.1f}pp")

        rec_class = "rec-increase" if result["recommendation"] == "Increase" else "rec-decrease"
        st.markdown(f"""
        <div class="insight-box {rec_class}">
        <b>{' RECOMMENDATION: Increase Price' if result['recommendation']=='Increase' else ' RECOMMENDATION: Decrease Price'}</b><br><br>
        Price Elasticity: <b>{result['elasticity']}</b> (a 10% price change  {abs(result['elasticity']*10):.0f}% qty change)<br>
        Current Margin: <b>{result['current_margin']}%</b>  New Margin: <b>{result['new_margin']}%</b><br>
        Estimated Revenue Change: <b>{'+' if result['rev_change_pct']>0 else ''}{result['rev_change_pct']}%</b>
        </div>
        """, unsafe_allow_html=True)

        # Revenue curve
        prices = np.linspace(cost * 1.05, current_price * 1.8, 80)
        pct_changes = (prices - current_price) / current_price
        qty_changes = 1 + manual_elasticity * pct_changes
        base_qty = sales_df[sales_df["sku_code"] == sel_sku]["qty_sold"].mean() * 30
        revenues  = prices * base_qty * qty_changes
        profits   = (prices - cost) * base_qty * qty_changes

        fig = go.Figure()
        fig.add_trace(go.Scatter(x=prices, y=revenues, name="Revenue",
                                 line=dict(color="#3B82F6", width=2)))
        fig.add_trace(go.Scatter(x=prices, y=profits, name="Profit",
                                 line=dict(color="#00D4AA", width=2.5)))
        fig.add_vline(x=result["optimal_price"], line_dash="dash",
                      line_color="#F59E0B", annotation_text=f"Optimal: AED {result['optimal_price']}")
        fig.add_vline(x=current_price, line_dash="dot",
                      line_color="#6B7280", annotation_text=f"Current: AED {current_price}")
        fig.update_layout(
            title="Revenue & Profit vs. Price",
            plot_bgcolor="#111827",paper_bgcolor="#111827",
            font=dict(color="#9CA3AF",family="JetBrains Mono"),
            margin=dict(l=0,r=0,t=40,b=0),height=280,
            xaxis=dict(showgrid=True,gridcolor="#1f2d45",title="Price (AED)"),
            yaxis=dict(showgrid=True,gridcolor="#1f2d45",title="30-Day Value (AED)"),
            legend=dict(bgcolor="rgba(0,0,0,0)"),
        )
        st.plotly_chart(fig, use_container_width=True)


# ─── Tab 2: Markdown Engine ───────────────────────────────────────────────────
with tabs[1]:
    st.markdown('<div class="section-header">Markdown Engine — Prevent Waste, Recover Value</div>', unsafe_allow_html=True)
    st.markdown("*Auto-calculates markdown depth needed to clear expiring stock before waste occurs*")

    # Auto-suggest markdowns for expiring items
    expiring = products[products["days_until_expiry"] <= 14].copy()

    if len(expiring) == 0:
        st.success("No items require markdown action within 14 days.")
    else:
        # Calculate daily velocity for each SKU
        daily_vel = (sales_df.groupby(["sku_code","store_id"])["qty_sold"]
                     .mean().reset_index().rename(columns={"qty_sold":"daily_velocity"}))
        expiring = expiring.merge(daily_vel, on=["sku_code","store_id"], how="left")
        expiring["daily_velocity"] = expiring["daily_velocity"].fillna(0.5)

        md_results = []
        for _, row in expiring.iterrows():
            md = markdown_price(row["price"], row["cost"],
                                row["days_until_expiry"],
                                row["quantity"], row["daily_velocity"])
            md["sku_code"] = row["sku_code"]
            md["name"] = row["name"]
            md["store_id"] = row["store_id"]
            md["category"] = row["category"]
            md["current_price"] = row["price"]
            md_results.append(md)

        md_df = pd.DataFrame(md_results)
        total_waste_avoided = md_df["waste_cost_avoided"].sum()
        critical_count = len(md_df[md_df["urgency"] == "CRITICAL"])

        k1,k2,k3 = st.columns(3)
        k1.metric("Items Needing Markdown", len(md_df))
        k2.metric("Potential Waste Avoided", f"AED {total_waste_avoided:,.0f}")
        k3.metric("CRITICAL (≤2 days)", critical_count)

        # Sort by urgency
        urgency_order = {"CRITICAL":0,"HIGH":1,"MEDIUM":2}
        md_df["urgency_rank"] = md_df["urgency"].map(urgency_order)
        md_df = md_df.sort_values("urgency_rank")

        display_cols = ["urgency","sku_code","name","store_id","days_to_expiry",
                        "current_stock","daily_velocity","required_velocity",
                        "markdown_pct","markdown_price","waste_risk_qty","waste_cost_avoided"]
        disp = md_df[display_cols].copy()
        disp.columns = ["Urgency","SKU","Product","Store","Days Left",
                        "Stock","Daily Vel","Req Vel",
                        "Markdown %","New Price","Waste Risk Qty","Cost Saved (AED)"]

        st.dataframe(
            disp, hide_index=True, use_container_width=True, height=350,
            column_config={
                "Markdown %"     : st.column_config.NumberColumn(format="%.1f%%"),
                "New Price"      : st.column_config.NumberColumn(format="AED %.2f"),
                "Cost Saved (AED)": st.column_config.NumberColumn(format="AED %.2f"),
            }
        )

        # Waterfall: waste value at risk
        fig_md = go.Figure(go.Bar(
            x=md_df.head(12)["name"],
            y=md_df.head(12)["waste_cost_avoided"],
            marker=dict(
                color=md_df.head(12)["markdown_pct"],
                colorscale=[[0,"#3B82F6"],[0.5,"#F59E0B"],[1.0,"#EF4444"]],
                colorbar=dict(title="Markdown %"),
            ),
            text=md_df.head(12)["markdown_pct"].apply(lambda x: f"{x:.0f}%"),
            textposition="outside",
        ))
        fig_md.update_layout(
            title="Waste Cost Recoverable by Markdown",
            plot_bgcolor="#111827",paper_bgcolor="#111827",
            font=dict(color="#9CA3AF",family="JetBrains Mono"),
            margin=dict(l=0,r=0,t=40,b=0),height=280,
            xaxis=dict(showgrid=False,tickangle=-30),
            yaxis=dict(showgrid=True,gridcolor="#1f2d45",title="AED Saved"),
        )
        st.plotly_chart(fig_md, use_container_width=True)


# ─── Tab 3: Price Sensitivity Map ─────────────────────────────────────────────
with tabs[2]:
    st.markdown('<div class="section-header">Price Sensitivity Heatmap — Category × Brand</div>', unsafe_allow_html=True)

    # Compute elasticity for a sample of SKUs
    sample_skus = products[["sku_code","name","category","brand","price","cost"]].drop_duplicates("sku_code").head(30)
    elasticities = []
    for _, row in sample_skus.iterrows():
        e = price_elasticity(sales_df, row["sku_code"])
        elasticities.append({"sku_code": row["sku_code"], "name": row["name"],
                              "category": row["category"], "brand": row["brand"],
                              "price": row["price"], "cost": row["cost"],
                              "elasticity": round(e, 2)})

    el_df = pd.DataFrame(elasticities)
    el_df["margin_pct"] = ((el_df["price"] - el_df["cost"]) / el_df["price"] * 100).round(1)
    el_df["price_sensitivity"] = el_df["elasticity"].abs()

    fig_scatter = px.scatter(
        el_df, x="margin_pct", y="price_sensitivity",
        color="category", size="price",
        hover_data=["name","brand","price","elasticity"],
        labels={"margin_pct":"Current Margin %","price_sensitivity":"Price Sensitivity (|ε|)"},
        color_discrete_sequence=px.colors.qualitative.Bold,
    )
    fig_scatter.add_hline(y=1.0, line_dash="dash", line_color="#6B7280",
                          annotation_text="Elasticity = 1 (unit elastic)")
    fig_scatter.update_layout(
        plot_bgcolor="#111827",paper_bgcolor="#111827",
        font=dict(color="#9CA3AF",family="JetBrains Mono"),
        margin=dict(l=0,r=0,t=10,b=0),height=380,
        xaxis=dict(showgrid=True,gridcolor="#1f2d45"),
        yaxis=dict(showgrid=True,gridcolor="#1f2d45"),
        legend=dict(bgcolor="rgba(0,0,0,0)"),
    )
    st.plotly_chart(fig_scatter, use_container_width=True)
    st.caption("**Top-right**: High margin + inelastic  pricing power available. **Bottom-left**: Price-sensitive, thin margin  optimise via volume.")

    st.dataframe(
        el_df[["sku_code","name","category","price","cost","margin_pct","elasticity"]],
        hide_index=True, use_container_width=True, height=300,
        column_config={
            "price"      : st.column_config.NumberColumn(format="AED %.2f"),
            "cost"       : st.column_config.NumberColumn(format="AED %.2f"),
            "margin_pct" : st.column_config.NumberColumn(format="%.1f%%"),
            "elasticity" : st.column_config.NumberColumn(format="%.2f"),
        }
    )
