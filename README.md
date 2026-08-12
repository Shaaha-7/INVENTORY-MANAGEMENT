# GroceryPOS AI

A full-stack **Streamlit** inventory and profit-intelligence platform for grocery retail, with real authentication, a SQLite-backed user/session/audit system, and role-based access control.

[![License](https://img.shields.io/badge/license-MIT-green.svg)](LICENSE)
[![Docker](https://img.shields.io/badge/docker-ready-brightgreen.svg)](Dockerfile)
[![Python](https://img.shields.io/badge/python-3.11+-blue.svg)](https://python.org)

---

## Quick Start

### Docker

```bash
git clone https://github.com/Shaaha-7/grocerypos-ai.git
cd grocerypos-ai
cp .env.example .env
# edit .env and set SECRET_KEY (openssl rand -hex 32)
docker-compose up -d
```

Open `http://localhost:8501`.

### Manual

```bash
pip install -r requirements.txt
streamlit run Login.py
```

A SQLite database is created automatically on first run, seeded with the demo accounts below.

---

## What It Does

| Module | What it computes |
|---|---|
| **Demand Forecast** | Statistical P10/P50/P90 demand bands per SKU |
| **Dynamic Pricing** | Price elasticity from historical sales, optimal-price recommendation |
| **ABC-XYZ Matrix** | Revenue-contribution (ABC) × demand-variability (XYZ) classification |
| **Waste Engine** | Markdown depth needed to clear stock before expiry |
| **Promotions ROI** | Breakeven uplift calculator, blocks loss-making promos |
| **Supplier Scorecard** | On-time rate, lead-time consistency, weighted reliability score |
| **Profit Analytics** | P&L waterfall, Pareto view, cash flow |
| **Admin Panel** | User management, role assignment, audit log viewer |

Data is synthetic (120 SKUs, 3 stores, 365 days, seeded for UAE seasonality) — this is a demo/portfolio build, not a system with real transaction history.

---

## Authentication & Roles

Demo accounts (change on first login):

| Username | Password | Role |
|---|---|---|
| `admin` | `admin123` | Full access + user management |
| `manager` | `manager123` | All stores, no user management |
| `cashier` | `cashier123` | POS + inventory view (single store) |

Four roles (Admin / Manager / Cashier / Viewer) are enforced via a permissions table in `core/auth.py` (`has_permission`, `require_permission`), checked on every page.

---

## Security

- **bcrypt** password hashing (per-user salt, deliberately slow — not raw SHA-256)
- Session tokens with 8-hour expiry, stored server-side in SQLite
- Role-based access control enforced per-page
- Audit log of logins, logouts, and user-management actions
- Parameterized SQL throughout (no string-built queries)
- nginx config includes TLS 1.2/1.3, HSTS, X-Frame-Options, CSP, and rate limiting on the login endpoint (5 req/min)

---

## Project Structure

```
grocerypos-ai/
├── Login.py                    # Entry point with auth
├── pages/
│   ├── app.py                  # Main dashboard
│   ├── 1.Inventory.py          # ABC-XYZ matrix + stock health
│   ├── 2.Demand_Forecast.py    # P10/P50/P90 forecast
│   ├── 3.Pricing_Optimizer.py  # Elasticity + optimal pricing
│   ├── 4.Waste_Reduction.py    # Expiry + dead stock
│   ├── 5.Promotions.py         # Promo ROI simulator
│   ├── 6.Suppliers.py          # Supplier scorecard
│   ├── 7.Profit_Analytics.py   # P&L waterfall
│   ├── 8.Sales.py              # Sales history
│   ├── 9.Admin_Panel.py        # User management + audit log
│   └── _auth_header.py         # Shared auth/permission check
├── core/
│   ├── auth.py                 # Auth, sessions, RBAC, audit log
│   ├── sample_data.py          # Synthetic data generator
│   └── analytics.py            # Pricing/forecast/waste/ABC-XYZ logic
├── .streamlit/config.toml      # Dark theme
├── data/                       # SQLite database (created at runtime)
├── Dockerfile
├── docker-compose.yml          # App + Postgres + Redis + nginx
├── nginx.conf                  # TLS termination + rate limiting
├── DEPLOYMENT.md               # Deployment runbook
└── requirements.txt
```

`docker-compose.yml` provisions Postgres and Redis containers alongside the app, but the application itself currently talks to SQLite directly — those two services aren't wired into the Python code yet.

---

## Analytics Engine (`core/analytics.py`)

- **Price elasticity**: log-log regression on historical sales; optimal price via the monopoly pricing rule `P* = C × (|ε| / (|ε| − 1))`
- **Markdown depth**: `required_velocity = stock / days_remaining`, scaled to shortfall
- **EOQ**: `√(2DS / HC)`, with safety stock at a 95% service level
- **ABC classification**: revenue-contribution Pareto split (A = top 70%, B = 70–90%, C = rest)
- **XYZ classification**: coefficient-of-variation on weekly demand (X < 0.5, Y < 1.0, Z ≥ 1.0)
- **Promotion ROI**: incremental profit vs. baseline, with a breakeven-uplift gate
- **Supplier scorecard**: weighted score from on-time rate (50%), speed (30%), consistency (20%)

---

## Connecting to Real Data

Replace `core/sample_data.py::get_data()` with a real data source (e.g. a warehouse query or API call) returning the same schema the pages expect — `products_df` with `abc_class`/`xyz_class`/`stock_value` columns, plus a `sales_df` history.

---

## Deployment

See [DEPLOYMENT.md](DEPLOYMENT.md) for Docker, manual (systemd), SSL/Let's Encrypt, backup/restore, and troubleshooting instructions.

---

## Author

**Shabeer Ahamed.K**
