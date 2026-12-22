# Business Model & Pilot Strategy — Swiggy Campus Circles

## 1. Value Proposition
- **For Students**: Lower effective per-person delivery fees via shared single-restaurant carts, transparent per-student bill splitting, and group-compatible meal discovery.
- **For Swiggy**: Demand consolidation into predictable campus meal windows (1:00 PM lunch, 8:00 PM dinner, 11:30 PM exam fuel) and fixed campus pickup points, enabling higher basket sizes per courier trip.

## 2. Pilot Rollout Plan (Phased & Low-Risk)
1. **Phase 1 — Single-Campus Validation (Weeks 1–4)**: Deploy at 1 pilot campus (e.g., IIT Bombay Hostel 15/16 & Main Gate) focusing on 1:00 PM Lunch and 11:30 PM Late Night windows.
2. **Phase 2 — Multi-Campus Expansion (Weeks 5–10)**: Expand to 3 campuses (IIT Bombay, Delhi University North Campus, IIIT Bangalore) using actual retention and consolidation metrics.

## 3. Metrics Integrity
- **Actual Metrics** (`/api/insights/pulse`): Computed live from database circles, participants, selections, and confirmed orders.
- **Projected Metrics** (`PulseAndPilotPage.tsx`): Conservative / Base / Optimistic scenarios are explicitly labeled as **assumption-driven simulations**. No Swiggy internal unit-margin or delivery-cost savings figures are fabricated.

## 4. Risks & Mitigations
- **Single-restaurant lock friction**: Mitigated by ML Group Compatibility scoring that surfaces restaurants fitting all participants' budgets and dietary constraints.
- **Cold-start demand data**: Mitigated by heuristic fallback + `is_preliminary` labeling until >= 15 live circles accumulate.
- **MCP / AI unavailability**: Core discovery, circle creation, cart splitting, and fallback NLU work locally without external keys.
