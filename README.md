# Swiggy Campus Circles — Swiggy Food for Thought 2.0

**Better meals. Shared savings. Smarter campus deliveries.**

Swiggy Campus Circles is an AI + ML powered campus food discovery, group ordering, and demand intelligence web application built on top of Swiggy's **Food MCP** ecosystem (`https://mcp.swiggy.com/food`).

Instead of treating group ordering as a simple split-bill calculator, Campus Circles acts as a **campus demand coordination and intelligence layer** — aligning students around predictable meal windows and campus pickup points while respecting Swiggy's real-world operational constraints (single-restaurant carts, ₹1000 COD cap, and explicit checkout confirmation).

---

## 1. The Problem & How Campus Circles Solves It

| Student / Campus Friction | How Campus Circles Solves It | Value to Swiggy |
|---|---|---|
| **High delivery cost on small baskets** (₹100–₹150 solo meals) | Pools students into **shared meal circles** tied to fixed campus windows (e.g., 1:00 PM lunch, 11:30 PM exam fuel) with proportional GST + delivery fee splitting | Consolidates multiple small solo orders into higher-AOV single-trip baskets |
| **WhatsApp coordination & dietary chaos** | **ML Group Compatibility Engine (Module C)** ranks restaurants for the entire group while enforcing **hard vegetarian vetoes** and per-student budgets | Reduces cart abandonment caused by single-restaurant cart conflicts |
| **Short class breaks & gate pickup bottlenecks** | Circles bind to specific **campus pickup hubs** (e.g., Hostel 15/16 Porch Rack, Main Gate Drop Bay) and scheduled windows | Predictable drop zones and reduced rider wait times |
| **Decision fatigue on tight budgets** | **CircleMate AI Copilot** (Groq) extracts intent & constraints; **ML Meal Ranker (Module B)** deterministically scores verified catalog dishes | Faster discovery-to-cart conversion without hallucinated prices or menus |
| **Unvalidated product assumptions** | Built-in **10-question consent-gated Campus Research module** with CSV import/export and empty-state validation banners | Ensures rollout decisions rely on real student evidence, not assumptions |

### Why It Is Unique

1. **Strict Separation of AI, ML, and Deterministic Business Logic** — Groq LLM handles *only* natural-language understanding and concise explanations. Custom Scikit-learn/NumPy ML handles *only* demand forecasting, meal ranking, and group compatibility. Deterministic FastAPI backend code handles *all* money, GST, delivery splits, dietary vetoes, single-restaurant locks, and validation.
2. **Faithful to Official Swiggy Food MCP Constraints** — Built against the verified `https://mcp.swiggy.com/food` Streamable HTTP JSON-RPC specification, enforcing single-restaurant cart scoping, the ₹1000 COD cap, and explicit human checkout confirmation.
3. **Zero Fabrication & Transparent Degradation** — Works end-to-end with or without live keys:
   - `SWIGGY_MCP_MODE=simulation` explicitly labels sample catalog data as simulated.
   - Missing/unavailable `GROQ_API_KEY` automatically falls back to deterministic regex + ML intent extraction.
   - ML demand forecasts remain flagged `is_preliminary: true` until ≥ 15 live campus circles accumulate.
   - Research analytics display `"Research validation pending — illustrative data only."` when `total_responses == 0`.

---

## 2. System Architecture

```mermaid
flowchart TB
    subgraph UI["Frontend — React 18 + TypeScript + Vite + Tailwind + Recharts"]
        Home["Home & Discovery\n(Filters + Active Circles + ML Picks)"]
        Workspace["Circle Workspace\n(QR/Code Join + Shared Cart + Checkout)"]
        Copilot["CircleMate AI\n(Natural-Language Food Copilot)"]
        Insights["Campus Pulse & Pilot\n(Live DB KPIs + ML Forecast + Simulator)"]
        Research["Campus Research\n(10-Q Survey + CSV I/O + Analytics)"]
    end

    subgraph API["Backend — FastAPI + Pydantic v2 + SQLAlchemy 2"]
        Router["REST API (/api/*)"]
        CircleSvc["Deterministic Circle Engine\n(Single-Rest Lock, Veg Veto, GST/Delivery Split, COD Cap)"]
        ResearchSvc["Research & Insights Service\n(Consent Gate, CSV Export/Import, Live Aggregates)"]
        MCP["Swiggy Food MCP Adapter\n(Streamable HTTP JSON-RPC | Simulation Fallback)"]
        AI["CircleMate AI Service\n(Groq LLM NLU | Deterministic Regex Fallback)"]
    end

    subgraph ML["Custom ML Engine (backend/ml/)"]
        Demand["Module A: Demand Forecaster\n(RandomForestRegressor · Chronological 80/20)"]
        Ranker["Module B: Meal Ranker\n(Budget + Diet + Satiety + Rating)"]
        Compat["Module C: Group Compatibility\n(Single-Restaurant Hard Dietary Veto)"]
    end

    subgraph Data["Storage & External APIs"]
        DB[("SQLite / PostgreSQL\n(Campuses, Circles, Carts, Orders, Research)")]
        SwiggyMCP["Swiggy Food MCP\n(mcp.swiggy.com/food)"]
        GroqAPI["Groq Inference API\n(qwen/qwen3.8-27b)"]
    end

    Home & Workspace & Copilot & Insights & Research -->|HTTP JSON / Vite Proxy| Router
    Router --> CircleSvc
    Router --> ResearchSvc
    Router --> MCP
    Router --> AI
    Router --> Demand & Ranker & Compat
    CircleSvc & ResearchSvc --> DB
    MCP -.->|Live Mode + Bearer Token| SwiggyMCP
    AI -.->|GROQ_API_KEY| GroqAPI
    AI --> Ranker
```

---

## 3. ML Benchmark & Accuracy Evaluation

All metrics below are generated reproducibly by `backend/ml/train.py` and persisted in [`backend/ml/artifacts/model_metadata.json`](backend/ml/artifacts/model_metadata.json).

### Module A: Campus Meal Demand Forecaster (`rf-demand-v1.0`)

- **Algorithm**: `RandomForestRegressor` (scikit-learn)
- **Dataset**: Deterministic chronological benchmark log (`backend/ml/data/campus_demand_benchmark.csv`) — **630 total rows**
- **Validation Strategy**: Strict **chronological 80/20 holdout split** (zero future data leakage)
  - Training rows: **504**
  - Validation rows: **126**
- **Comparison vs. Baseline** (Historical Meal-Window Mean):

| Model | Validation Split | MAE (Participants) | Relative Error Reduction |
|---|---:|---:|---:|
| Historical Meal-Window Mean (Baseline) | Chronological 20% (126 rows) | **1.039** | — |
| **RandomForestRegressor (`rf-demand-v1.0`)** | Chronological 20% (126 rows) | **0.747** | **28.1% lower MAE** |

- **Feature Importances** (`model.feature_importances_`):

| Feature | Importance | Role |
|---|---:|---|
| `rolling_prev_participants` | **0.8185** (81.85%) | Recent momentum in same campus & meal window |
| `has_campus_event` | **0.0690** (6.90%) | Demand spike for fests, hackathons, or exam nights |
| `meal_window_idx` | **0.0438** (4.38%) | Breakfast / lunch / snacks / dinner / late-night pattern |
| `day_of_week` | **0.0333** (3.33%) | Weekday vs. end-of-week ordering rhythm |
| `campus_idx` | **0.0207** (2.07%) | Campus-specific baseline scale |
| `is_weekend` | **0.0147** (1.47%) | Hostel vs. day-scholar weekend shift |

> **Honesty Note**: This model is trained and benchmarked on a deterministic benchmark log (`backend/ml/data/campus_demand_benchmark.csv`). It is **not** claimed to reflect live Swiggy order accuracy. In production/pilot mode, predictions remain explicitly flagged `is_preliminary: true` until at least **15 live campus circles** accumulate.

### Modules B & C: Deterministic Ranking & Group Compatibility

- **Module B (`recommendation_model.py`)**: Applies hard filters first (`in_stock`, `max_budget_inr`, `dietary_pref`), then scores eligible items out of 100 across `budget_fit`, `cuisine_match`, `meal_suitability`, `satiety`, and `restaurant_rating`.
- **Module C (`group_compatibility.py`)**: Scores every open restaurant for an entire circle against all participants' dietary restrictions and budgets. Enforces a **hard dietary veto** — if any vegetarian member has zero veg options, the restaurant is flagged `dietary_safe: false` and strictly capped in score.

---

## 4. Testbench & Verification Results

Every check below was executed locally prior to pushing to GitHub:

| Layer | Command | Result | What It Verifies |
|---|---|---|---|
| **Backend Lint** | `.venv/bin/ruff check app/ ml/ tests/` | **Pass** (0 errors) | Formatting, imports, unused vars, bugbear rules |
| **Backend Types** | `.venv/bin/mypy app/ ml/ tests/` | **Pass** (`31 source files`, 0 issues) | Strict type safety across API, services, ML, and tests |
| **Backend Tests** | `.venv/bin/pytest -v` | **8 / 8 Passed** (`0.83s`) | Simulation/live MCP guards, duplicate join (`409`), participant limit (`409`), veg hard filter (`422`), single-restaurant cart lock (`409`), GST/delivery bill split accuracy, explicit checkout confirmation (`422`/`200`), ML chronological training & MAE ≤ baseline, hard dietary veto, CircleMate fallback, consent-gated research & CSV export |
| **Frontend Build** | `npm run build` (`tsc && vite build`) | **Pass** (`1.71s`, `dist/` clean) | Full TypeScript compilation + Vite production bundle |
| **Frontend Lint** | `npm run lint` (`eslint --max-warnings 0`) | **Pass** (0 errors, 0 warnings) | React Hooks, TypeScript ESLint rules |
| **Frontend Tests** | `npm test` (Node test runner) | **2 / 2 Passed** (`54.9ms`) | Per-student bill-split total conservation & ₹1000 COD cap guard |
| **Security Scan** | `gitleaks detect --source . --verbose` | **Pass** (`no leaks found`) | Scans full commit history for API keys, tokens, and credentials |
| **Live Smoke Test** | `GET /api/health` + `POST /api/copilot/circlemate` | **200 OK** | End-to-end Vite proxy → FastAPI → SQLite + CircleMate verified |

---

## 5. Key API Endpoints

| Method | Endpoint | Purpose |
|---|---|---|
| `GET` | `/api/health` | DB status, `mcp_mode`, `ai_mode`, and active circle count |
| `GET` | `/api/campuses` | Pilot campuses and designated pickup points |
| `GET` | `/api/meal-windows` | Scheduled campus ordering windows |
| `GET` | `/api/discovery` | Swiggy MCP (or simulation) restaurants, menu items, and coupons |
| `GET / POST` | `/api/circles` | List active circles or create a new meal circle |
| `GET` | `/api/circles/{circle_ref}` | Full circle detail, participants, selections, and bill breakdown |
| `POST` | `/api/circles/{circle_ref}/join` | Join circle (enforces duplicate & capacity guards) |
| `POST / DELETE` | `/api/circles/{circle_ref}/selections[/{id}]` | Manage shared cart (enforces single-restaurant lock, veg veto, budget cap) |
| `POST` | `/api/circles/{circle_ref}/checkout` | Confirm circle order (requires `explicit_confirmation: true`, ₹1000 COD cap) |
| `POST` | `/api/copilot/circlemate` | Groq AI intent extraction & grounded meal recommendations |
| `GET` | `/api/ml/demand-forecast` | Chronological RandomForest demand prediction + model metadata |
| `GET` | `/api/ml/recommendations` | Hard-filtered, scored meal recommendations |
| `GET` | `/api/ml/group-compatibility/{circle_ref}` | Single-restaurant group compatibility scores |
| `GET` | `/api/insights/pulse` | Live DB pilot metrics & meal-window demand breakdown |
| `POST` | `/api/research/responses` | Store consent-gated 10-question student survey response |
| `POST / GET` | `/api/research/import-csv` · `/api/research/export-csv` | Bulk CSV import & export for field research |
| `GET` | `/api/research/dashboard` | Live aggregated survey analytics (empty-state disclaimer when 0 rows) |

---

## 6. Local Setup & Running

### Backend
```bash
cd backend
python3 -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
python -m ml.train
uvicorn app.main:app --host 127.0.0.1 --port 8010
```

### Frontend
```bash
cd frontend
npm install
npm run dev
```
Open `http://127.0.0.1:5173/`.

### Environment Variables
Copy `.env.example` to `.env` (never commit `.env`):
- `DATABASE_URL` — SQLite local default (`sqlite:///./swiggy_campus.db`) or PostgreSQL (`postgresql+psycopg://...`)
- `GROQ_API_KEY` — Optional; enables live Groq NLU in CircleMate (defaults to deterministic fallback when blank)
- `GROQ_MODEL` — Defaults to `qwen/qwen3.8-27b`
- `SWIGGY_MCP_MODE` — `simulation` (default) or `live`
- `SWIGGY_MCP_ACCESS_TOKEN` — Required only when `SWIGGY_MCP_MODE=live`
- `CORS_ORIGINS` — Comma-separated allowed frontend origins
- `VITE_API_BASE_URL` — Frontend API base (defaults to `/api` for Vite proxy; set to `https://<backend>/api` on Vercel)

---

## 7. Deployment on Vercel

Deploy as **two Vercel projects** from this repository:
1. **Backend (`Root Directory: backend`)**: FastAPI (`app/main.py`). Set `DATABASE_URL` (Neon/Postgres recommended), `GROQ_API_KEY`, `GROQ_MODEL`, `SWIGGY_MCP_MODE=simulation`, and `CORS_ORIGINS`. *(If `scikit-learn`/`pandas` exceed Vercel serverless bundle limits, host `backend/` on Render/Railway/Fly.io.)*
2. **Frontend (`Root Directory: frontend`)**: Vite (`npm run build` → `dist/`). Set `VITE_API_BASE_URL=https://<your-backend-url>/api`.

---

## 8. Further Documentation
- [Product Research & Differentiation](docs/PRODUCT_RESEARCH.md)
- [System Architecture](docs/ARCHITECTURE.md)
- [Business Model & Pilot Rollout](docs/BUSINESS_MODEL.md)
