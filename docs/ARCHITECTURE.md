# Architecture — Swiggy Campus Circles

## 1. System Overview
- **Frontend**: React 18, TypeScript, Vite, Tailwind CSS, Recharts, Lucide Icons (`frontend/`).
- **Backend**: FastAPI, SQLAlchemy 2, Pydantic v2, SQLite/PostgreSQL (`backend/app/`).
- **Custom ML**: Pandas, NumPy, Scikit-learn (`backend/ml/`), strictly separated from LLM inference.
- **AI Copilot (CircleMate)**: Groq (`GROQ_API_KEY`) for NLU & concise explanations, with a deterministic regex + ML fallback when no key is configured or Groq is unreachable.
- **Swiggy Food MCP Adapter**: `backend/app/services/swiggy_mcp.py` supporting `simulation` (default, clearly labeled sample campus catalog) and `live` Streamable HTTP JSON-RPC (`https://mcp.swiggy.com/food`) when `SWIGGY_MCP_ACCESS_TOKEN` is supplied.

## 2. Separation of Responsibilities
| Layer | Responsibility |
|---|---|
| **Groq AI (`circlemate_ai.py`)** | Natural-language intent extraction, constraint parsing, and explanation phrasing |
| **Custom ML (`backend/ml/`)** | Chronological RandomForest demand prediction, deterministic meal ranking, and single-restaurant group compatibility scoring |
| **Deterministic Backend (`circle_service.py`)** | Single-restaurant cart lock, veg hard filter, budget validation, GST/delivery splitting, ₹1000 COD cap, explicit checkout confirmation |

## 3. ML Evaluation & Cold-Start Safeguards
- **ML Module A (`demand_model.py`)**: Trained in `ml/train.py` using a strict **chronological 80/20 holdout split** (zero future leakage) comparing `RandomForestRegressor` against a historical meal-window mean baseline (`baseline_mae=1.039`, `model_mae=0.747` on deterministic benchmark data).
- **Preliminary Flag**: While live campus circle history is below 15 circles, predictions are explicitly marked `is_preliminary: true`.
