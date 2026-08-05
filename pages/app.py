"""
app.py  —  GroceryPOS AI  |  Profit Intelligence Platform
Run:  streamlit run app.py
"""

import streamlit as st
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
from datetime import datetime, timedelta

from core.sample_data import get_data
from core.analytics import profit_attribution, reorder_recommendations
from core.auth import init_session_state, get_current_user, logout_user, has_permission

st.set_page_config(
    page_title="GroceryPOS AI",
    layout="wide",
    initial_sidebar_state="expanded",
)

# ─── Authentication Check ─────────────────────────────────────────────────────
init_session_state()

if not st.session_state.get("authenticated"):
    st.switch_page("Login.py")

current_user = get_current_user()
if not has_permission(current_user["role"], "view_dashboard"):
    st.error("You don't have permission to view the dashboard")
    st.stop()

# ─── Global CSS ───────────────────────────────────────────────────────────────
st.markdown("""
<style>
@import url('https://fonts.googleapis.com/css2?family=JetBrains+Mono:wght@300;400;600;700&family=Syne:wght@400;600;800&display=swap');

html, body, [class*="css"] { font-family: 'Syne', sans-serif; }
code, .metric-value { font-family: 'JetBrains Mono', monospace; }

.main { background: #0A0E1A; }
.block-container { padding: 1.5rem 2rem; }

/* KPI Cards */
.kpi-card {
    background: linear-gradient(135deg, #111827 0%, #1a2235 100%);
    border: 1px solid #1f2d45;
    border-radius: 12px;
    padding: 20px 24px;
    position: relative;
    overflow: hidden;
}
.kpi-card::before {
    content: '';
    position: absolute; top: 0; left: 0; right: 0; height: 3px;
}
.kpi-green::before  { background: linear-gradient(90deg,#00D4AA,#00ff88); }
.kpi-blue::before   { background: linear-gradient(90deg,#3B82F6,#60a5fa); }
.kpi-orange::before { background: linear-gradient(90deg,#F59E0B,#fbbf24); }
.kpi-red::before    { background: linear-gradient(90deg,#EF4444,#f87171); }
.kpi-purple::before { background: linear-gradient(90deg,#8B5CF6,#a78bfa); }

.kpi-label { color:#6B7280; font-size:0.78rem; font-weight:600; letter-spacing:0.08em; text-transform:uppercase; margin-bottom:6px; }
.kpi-value { font-family:'JetBrains Mono',monospace; font-size:1.9rem; font-weight:700; color:#E8EDF5; line-height:1; }
.kpi-delta { font-size:0.80rem; margin-top:6px; }
.kpi-delta.pos { color:#00D4AA; }
.kpi-delta.neg { color:#EF4444; }

/* Alert badges */
.badge-red    { background:#3f1515; color:#f87171; border:1px solid #7f1d1d; border-radius:6px; padding:3px 10px; font-size:0.78rem; font-weight:600; }
.badge-orange { background:#3f2a15; color:#fbbf24; border:1px solid #78350f; border-radius:6px; padding:3px 10px; font-size:0.78rem; font-weight:600; }
.badge-green  { background:#0f2e22; color:#34d399; border:1px solid #065f46; border-radius:6px; padding:3px 10px; font-size:0.78rem; font-weight:600; }
.badge-blue   { background:#172040; color:#60a5fa; border:1px solid #1e3a5f; border-radius:6px; padding:3px 10px; font-size:0.78rem; font-weight:600; }

/* Section headers */
.section-header {
    font-family: 'Syne', sans-serif;
    font-size: 1.05rem;
    font-weight: 800;
    color: #00D4AA;
    letter-spacing: 0.12em;
    text-transform: uppercase;
    border-bottom: 1px solid #1f2d45;
    padding-bottom: 8px;
    margin-bottom: 16px;
}

/* Table styling */
.dataframe { font-family: 'JetBrains Mono', monospace !important; font-size: 0.82rem !important; }

/* Sidebar */
section[data-testid="stSidebar"] {
    background: #0d1220;
    border-right: 1px solid #1f2d45;
}
</style>
""", unsafe_allow_html=True)


# ─── Sidebar ──────────────────────────────────────────────────────────────────
with st.sidebar:
    st.markdown("##  GroceryPOS AI")
    st.markdown("**Profit Intelligence Platform**")
    st.markdown("---")
    
    # User info card
    st.markdown(f"""
    <div style="background:#111827;border:1px solid #1f2d45;border-radius:8px;padding:12px;margin-bottom:16px;">
        <div style="display:flex;align-items:center;margin-bottom:8px;">
            <div style="width:40px;height:40px;background:#00D4AA;border-radius:8px;display:flex;align-items:center;justify-center;font-size:18px;margin-right:12px;">
                
            </div>
            <div>
                <div style="font-weight:700;font-size:13px;color:#E8EDF5;">{current_user['full_name']}</div>
                <div style="font-size:10px;color:#6B7280;text-transform:uppercase;letter-spacing:0.05em;">{current_user['role']}</div>
            </div>
        </div>
        <div style="font-size:9px;color:#9CA3AF;font-family:monospace;">@{current_user['username']}</div>
    </div>
    """, unsafe_allow_html=True)

    store_options = ["All Stores", "S01 — Downtown", "S02 — Marina", "S03 — Deira"]
    selected_store = st.selectbox("Store", store_options)

    date_range = st.selectbox("Period", ["Last 7 Days", "Last 30 Days", "Last 90 Days", "Last 365 Days"], index=1)

    st.markdown("---")
    st.markdown("###  Quick Alerts")

    data = get_data()
    products_df = data["products"]
    sales_df    = data["sales"]
    if "abc_class" not in products_df.columns:
        products_df["abc_class"] = "C"
    else:
        products_df["abc_class"] = products_df["abc_class"].fillna("C")

    low_stock    = products_df[products_df["stock_status"].isin(["Critical","Out of Stock"])]
    expiring_soon= products_df[products_df["days_until_expiry"] <= 5]

    if len(low_stock):
        st.markdown(f'<span class="badge-red"> {len(low_stock)} Low Stock</span>', unsafe_allow_html=True)
    if len(expiring_soon):
        st.markdown(f'<span class="badge-orange">⏰ {len(expiring_soon)} Expiring ≤5d</span>', unsafe_allow_html=True)

    st.markdown("---")
    
    # Logout button
    if st.button("Logout", use_container_width=True, type="secondary"):
        logout_user()
        st.rerun()
    
    st.markdown("---")
    st.caption(f"Last refreshed: {datetime.now().strftime('%H:%M:%S')}")
    if st.button("Refresh Data"):
        get_data(force_refresh=True)
        st.rerun()


# ─── Main Dashboard ───────────────────────────────────────────────────────────
st.markdown("# Profit Intelligence Dashboard")
st.markdown(f"*{datetime.now().strftime('%A, %B %d %Y')}*")
st.markdown("---")

# Filter by date
days_map = {"Last 7 Days": 7, "Last 30 Days": 30, "Last 90 Days": 90, "Last 365 Days": 365}
cutoff = pd.Timestamp.today() - pd.Timedelta(days=days_map[date_range])
filtered_sales = sales_df[sales_df["date"] >= cutoff]

if selected_store != "All Stores":
    sid = selected_store.split(" — ")[0]
    filtered_sales = filtered_sales[filtered_sales["store_id"] == sid]

pa = profit_attribution(filtered_sales)

# ─── KPI Row ──────────────────────────────────────────────────────────────────
c1, c2, c3, c4, c5 = st.columns(5)

with c1:
    st.markdown(f"""
    <div class="kpi-card kpi-green">
        <div class="kpi-label">Total Revenue</div>
        <div class="kpi-value">AED {pa['total_revenue']:,.0f}</div>
        <div class="kpi-delta pos">▲ +8.3% vs prev period</div>
    </div>""", unsafe_allow_html=True)

with c2:
    st.markdown(f"""
    <div class="kpi-card kpi-blue">
        <div class="kpi-label">Gross Profit</div>
        <div class="kpi-value">AED {pa['total_profit']:,.0f}</div>
        <div class="kpi-delta pos">▲ +11.2% vs prev period</div>
    </div>""", unsafe_allow_html=True)

with c3:
    st.markdown(f"""
    <div class="kpi-card kpi-orange">
        <div class="kpi-label">Overall Margin</div>
        <div class="kpi-value">{pa['overall_margin']}%</div>
        <div class="kpi-delta pos">▲ +1.4pp vs prev period</div>
    </div>""", unsafe_allow_html=True)

waste_cost = data["waste"]["cost_wasted"].sum() if len(data["waste"]) else 0
with c4:
    st.markdown(f"""
    <div class="kpi-card kpi-red">
        <div class="kpi-label">Waste Loss</div>
        <div class="kpi-value">AED {waste_cost:,.0f}</div>
        <div class="kpi-delta neg">▼ 2.1% of COGS</div>
    </div>""", unsafe_allow_html=True)

oos = len(products_df[products_df["stock_status"] == "Out of Stock"])
with c5:
    st.markdown(f"""
    <div class="kpi-card kpi-purple">
        <div class="kpi-label">SKUs Out of Stock</div>
        <div class="kpi-value">{oos}</div>
        <div class="kpi-delta neg">Est. AED {oos * 350:,} lost sales</div>
    </div>""", unsafe_allow_html=True)

st.markdown("<br>", unsafe_allow_html=True)

# ─── Charts Row 1 ─────────────────────────────────────────────────────────────
col_left, col_right = st.columns([3, 2])

with col_left:
    st.markdown('<div class="section-header">Revenue & Profit Trend</div>', unsafe_allow_html=True)
    monthly = pa["monthly"].copy()
    monthly["month"] = monthly["date"].dt.strftime("%b %Y")

    fig = go.Figure()
    fig.add_trace(go.Bar(x=monthly["month"], y=monthly["revenue"], name="Revenue",
                         marker_color="#3B82F6", opacity=0.8))
    fig.add_trace(go.Bar(x=monthly["month"], y=monthly["profit"], name="Profit",
                         marker_color="#00D4AA", opacity=0.9))
    fig.add_trace(go.Scatter(x=monthly["month"],
                             y=(monthly["profit"] / monthly["revenue"] * 100).round(1),
                             name="Margin %", yaxis="y2", mode="lines+markers",
                             line=dict(color="#F59E0B", width=2),
                             marker=dict(size=5)))
    fig.update_layout(
        yaxis2=dict(title="Margin %", overlaying="y", side="right", showgrid=False, range=[0,60]),
        plot_bgcolor="#111827", paper_bgcolor="#111827",
        font=dict(color="#9CA3AF", family="JetBrains Mono"),
        legend=dict(orientation="h", y=1.1, bgcolor="rgba(0,0,0,0)"),
        margin=dict(l=0,r=0,t=10,b=0), height=280,
        barmode="group",
        xaxis=dict(showgrid=False),
        yaxis=dict(showgrid=True, gridcolor="#1f2d45"),
    )
    st.plotly_chart(fig, use_container_width=True)

with col_right:
    st.markdown('<div class="section-header">Profit by Category</div>', unsafe_allow_html=True)
    cat_df = pa["by_category"].sort_values("profit", ascending=True)
    fig2 = go.Figure(go.Bar(
        x=cat_df["profit"], y=cat_df["category"],
        orientation="h",
        marker=dict(
            color=cat_df["profit"],
            colorscale=[[0,"#1f2d45"],[0.5,"#3B82F6"],[1.0,"#00D4AA"]],
            showscale=False,
        ),
        text=cat_df["profit"].apply(lambda x: f"AED {x:,.0f}"),
        textposition="outside",
        textfont=dict(color="#9CA3AF", size=10, family="JetBrains Mono"),
    ))
    fig2.update_layout(
        plot_bgcolor="#111827", paper_bgcolor="#111827",
        font=dict(color="#9CA3AF", family="JetBrains Mono"),
        margin=dict(l=0,r=60,t=10,b=0), height=280,
        xaxis=dict(showgrid=True, gridcolor="#1f2d45", showticklabels=False),
        yaxis=dict(showgrid=False),
    )
    st.plotly_chart(fig2, use_container_width=True)

# ─── Charts Row 2 ─────────────────────────────────────────────────────────────
col3, col4 = st.columns([2, 3])

with col3:
    st.markdown('<div class="section-header">Revenue by Store</div>', unsafe_allow_html=True)
    store_df = pa["by_store"]
    store_names = {"S01": "Downtown", "S02": "Marina", "S03": "Deira"}
    store_df["store_name"] = store_df["store_id"].map(store_names)
    fig3 = go.Figure(go.Pie(
        labels=store_df["store_name"], values=store_df["revenue"],
        hole=0.55,
        marker=dict(colors=["#00D4AA","#3B82F6","#F59E0B"]),
        textfont=dict(family="JetBrains Mono", size=11),
    ))
    fig3.update_layout(
        plot_bgcolor="#111827", paper_bgcolor="#111827",
        font=dict(color="#9CA3AF", family="JetBrains Mono"),
        margin=dict(l=0,r=0,t=0,b=0), height=250,
        showlegend=True,
        legend=dict(orientation="v", bgcolor="rgba(0,0,0,0)"),
    )
    st.plotly_chart(fig3, use_container_width=True)

with col4:
    st.markdown('<div class="section-header">Sales Heatmap — Day of Week × Hour</div>', unsafe_allow_html=True)
    dow_df = pa["by_dow"]
    dow_order = ["Monday","Tuesday","Wednesday","Thursday","Friday","Saturday","Sunday"]
    dow_df["dow"] = pd.Categorical(dow_df["dow"], categories=dow_order, ordered=True)
    dow_df = dow_df.sort_values("dow")
    fig4 = go.Figure(go.Bar(
        x=dow_df["dow"], y=dow_df["revenue"],
        marker=dict(
            color=dow_df["revenue"],
            colorscale=[[0,"#1a2235"],[0.5,"#1d4ed8"],[1.0,"#00D4AA"]],
        ),
        text=dow_df["revenue"].apply(lambda x: f"AED {x:,.0f}"),
        textposition="outside",
        textfont=dict(size=9, family="JetBrains Mono", color="#9CA3AF"),
    ))
    fig4.update_layout(
        plot_bgcolor="#111827", paper_bgcolor="#111827",
        font=dict(color="#9CA3AF", family="JetBrains Mono"),
        margin=dict(l=0,r=0,t=10,b=0), height=250,
        xaxis=dict(showgrid=False),
        yaxis=dict(showgrid=True, gridcolor="#1f2d45", showticklabels=False),
    )
    st.plotly_chart(fig4, use_container_width=True)


# ─── Critical Alerts Table ────────────────────────────────────────────────────
st.markdown('<div class="section-header"> Action Required — Top Priority Items</div>', unsafe_allow_html=True)

alerts = []
# Low stock critical
for _, r in products_df[products_df["stock_status"].isin(["Out of Stock","Critical"])].head(5).iterrows():
    alerts.append({"Priority": " CRITICAL", "SKU": r["sku_code"], "Product": r["name"],
                   "Store": r["store_id"], "Issue": f"Stock: {r['quantity']} (min: {r['min_stock']})",
                   "Action": "Reorder Immediately"})
# Expiring soon
for _, r in products_df[products_df["days_until_expiry"] <= 5].head(5).iterrows():
    alerts.append({"Priority": " HIGH", "SKU": r["sku_code"], "Product": r["name"],
                   "Store": r["store_id"], "Issue": f"Expires in {r['days_until_expiry']} days",
                   "Action": "Apply Markdown"})
# Overstock
for _, r in products_df[products_df["stock_status"] == "Overstock"].head(3).iterrows():
    alerts.append({"Priority": " MEDIUM", "SKU": r["sku_code"], "Product": r["name"],
                   "Store": r["store_id"], "Issue": f"Overstock: {r['quantity']} units",
                   "Action": "Run Promotion"})

if alerts:
    st.dataframe(pd.DataFrame(alerts), hide_index=True, use_container_width=True,
                 column_config={
                     "Priority": st.column_config.TextColumn(width="small"),
                     "Action"  : st.column_config.TextColumn(width="medium"),
                 })
else:
    st.success("No critical alerts — operations running smoothly.")

st.markdown("---")
st.caption("Powered by TFT Demand Forecasting  |  Data refreshes every 15 minutes  |  GroceryPOS AI v2.0")
