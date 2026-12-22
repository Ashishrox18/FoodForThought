# Swiggy Campus Circles (Swiggy Food for Thought 2.0)

**Better meals. Shared savings. Smarter campus deliveries.**

Swiggy Campus Circles is an AI + ML powered campus food discovery, group ordering, and demand intelligence platform built on top of Swiggy's Food MCP ecosystem.

## Key Capabilities
1. **Home & Swiggy Food Discovery**: Campus-scoped meal windows, active circles, cuisine/budget/veg filters, and ML-ranked affordable meals.
2. **Circle Workspace & Shared Cart**: Create or join circles via code/QR, enforce Swiggy's single-restaurant cart rule and hard vegetarian constraints, split GST + delivery fees per participant, and require explicit confirmation before checkout (respecting the ₹1000 COD cap).
3. **CircleMate AI Copilot**: Groq-powered (`GROQ_API_KEY`) NLU & meal advisor with a deterministic local fallback when offline or unconfigured.
4. **Custom ML Demand & Compatibility (`backend/ml/`)**:
   - **Module A**: Chronologically validated Random Forest meal demand forecaster (labeled preliminary until >= 15 live circles accumulate).
   - **Module B**: Budget, dietary, and filling-score meal ranker.
   - **Module C**: Single-restaurant group compatibility scorer with hard dietary veto.
5. **Campus Pulse, Pilot Simulator & Primary Research**: Live DB metrics separated from assumption-driven pilot projections, plus a consent-gated 10-question student survey with CSV import/export.

## Transparency & Honesty Guarantees
- **Swiggy MCP Mode**: Defaults to `SWIGGY_MCP_MODE=simulation` with a clearly labeled sample catalog mirroring official Swiggy Food MCP schemas (`https://mcp.swiggy.com/food`). No live Swiggy orders are placed in simulation mode.
- **Research Validation**: Until real consented student responses are submitted or imported, the research dashboard displays `"Research validation pending — illustrative data only."`
- **No Secrets**: `.env` is gitignored; configure keys via `.env.example`.

## Local Setup & Running

### Backend
```bash
cd backend
.venv/bin/python -m ml.train
.venv/bin/uvicorn app.main:app --host 127.0.0.1 --port 8000
```

### Frontend
```bash
cd frontend
npm run dev
```
Open `http://localhost:5173/`.

## Verification Commands
```bash
# Backend lint, type-check, and tests
cd backend
.venv/bin/ruff check app/ ml/ tests/
.venv/bin/mypy app/ ml/ tests/
.venv/bin/pytest -v

# Frontend build, lint, and tests
cd frontend
npm run build
npm run lint
npm test
```

See [PRODUCT_RESEARCH.md](docs/PRODUCT_RESEARCH.md), [ARCHITECTURE.md](docs/ARCHITECTURE.md), and [BUSINESS_MODEL.md](docs/BUSINESS_MODEL.md) for product, technical, and pilot details.
