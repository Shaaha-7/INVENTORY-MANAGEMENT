# GroceryPOS AI — Profit Intelligence Platform

A full-stack **Streamlit** inventory management system built with a Data Scientist + AI Engineer mindset. Every feature is designed around one goal: **maximising profit**.

---

## Quick Start

```bash
git clone https://github.com/Shaaha-7/grocerypos-ai.git
cd grocerypos-ai

# 1. Install dependencies (Python 3.10+)
pip install -r requirements.txt

# 2. Launch the app
streamlit run app.py
```

Open http://localhost:8501 in your browser.

> Works completely standalone — no database or API keys needed. All data is synthetically generated with realistic seasonality, demand patterns, and events.

---

## Profit Levers Implemented

| Module | Profit Lever | How |
|--------|-------------|-----|
| **Dashboard** | Situational awareness | Real-time KPIs + action alerts |
| **Inventory** | Reduce overstock + stockout cost | ABC-XYZ matrix, stock health |
| **Demand Forecast** | Right stock at right time | TFT/statistical P10/P50/P90 |
| **Pricing Optimizer** | Maximise margin per unit | Price elasticity + optimal price |
| **Markdown Engine** | Recover value before expiry | Dynamic markdown depth |
| **Waste Reduction** | Eliminate 100% loss items | Dead stock + waste tracking |
| **Promotions ROI** | Only run profitable promos | Breakeven uplift calculator |
| **Supplier Analytics** | Reduce input costs | Scorecard + negotiation leverage |
| **Profit Analytics** | Full P&L visibility | Waterfall, Pareto, cash flow |
| **Sales History** | Identify revenue drivers | Top SKU, category, trend |

---

## Project Structure

```
grocerypos-ai/
├── app.py                       # Main dashboard (entry point)
├── pages/
│   ├── 1_Inventory.py           # Stock management + ABC-XYZ
│   ├── 2_Demand_Forecast.py     # TFT + statistical forecasting
│   ├── 3_Pricing_Optimizer.py   # Elasticity + optimal pricing
│   ├── 4_Waste_Reduction.py     # Expiry + dead stock
│   ├── 5_Promotions.py          # Promo ROI simulator
│   ├── 6_Suppliers.py           # Supplier scorecard
│   ├── 7_Profit_Analytics.py    # Full P&L + cash flow
│   └── 8_Sales.py               # Sales history + drill-down
├── core/
│   ├── sample_data.py           # Realistic synthetic data generator
│   └── analytics.py             # All analytics & ML logic
├── .streamlit/
│   └── config.toml              # Dark theme config
└── requirements.txt
```

---

## Analytics Engine (core/analytics.py)

### 1. Dynamic Pricing
- **Price Elasticity** estimated from historical sales using log-log regression
- **Optimal Price** via monopoly pricing rule: `P* = C × (|ε| / (|ε| - 1))`
- Revenue-profit curve visualisation per SKU

### 2. Markdown Engine
- Calculates markdown depth to clear perishable stock before expiry
- Formula: `required_velocity = stock / days_remaining`
- Markdown % scales with velocity shortfall ratio

### 3. EOQ (Economic Order Quantity)
- `EOQ = √(2DS / HC)` where D=annual demand, S=ordering cost, H=holding cost
- Generates reorder points with safety stock for 95% service level

### 4. Safety Stock
- `SS = z × σ_demand × √(lead_time)`
- z = 1.645 (95% service level)

### 5. Demand Forecasting
- **Statistical baseline**: Exponential smoothing (α=0.3) + UAE weekly/monthly seasonality
- **TFT integration**: Plug in `model.py` + `inference.py` from the TFT package for full ML forecasting

### 6. ABC-XYZ Classification
- **ABC**: Revenue contribution (A=top 70%, B=70-90%, C=rest)
- **XYZ**: Demand variability via Coefficient of Variation (X<0.5, Y<1.0, Z≥1.0)

### 7. Promotion ROI
- Incremental profit = `(promo_qty × promo_margin) - (baseline_qty × regular_margin)`
- Breakeven uplift = minimum demand increase needed to justify the discount

### 8. Supplier Scorecard
- On-time delivery rate, average lead time, lead time consistency (std dev)
- Weighted reliability score (50% on-time, 30% speed, 20% consistency)

---

## Sample Data

The app generates **120 SKUs** across **8 categories** in **3 stores** (Dubai market):
- 365 days of sales with UAE seasonality (Ramadan spike, Fri/Sat weekend peak)
- Realistic price sensitivity by category
- Supplier purchase orders with lead times
- Simulated waste/expiry events
- Active promotions

---

## Connecting to Real Data

Replace the data loading in `core/sample_data.py::get_data()` with:

```python
from core.data_loader import build_dataset   # from TFT package

data = build_dataset(
    db_url="postgresql://user:pw@host/db",
    start_date="2024-01-01",
    end_date="2025-02-14",
)
```

---

## Key Business Insights Built In

1. **Pareto Alert**: Which 20% of SKUs drive 80% of profit?
2. **Waste ROI**: Every 1% reduction in waste = direct bottom-line saving
3. **Price Power**: Inelastic SKUs (|ε| < 1) = safe margin expansion zone
4. **Dead Capital**: Dead stock frees working capital when cleared
5. **Promo Discipline**: The ROI simulator prevents loss-making promotions

---

## Author

**Shabeer Ahamed K**
