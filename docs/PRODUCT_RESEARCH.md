# Product Research & Campus Differentiation — Swiggy Campus Circles

## 1. Existing Swiggy Capabilities (Verified via Official MCP Docs)
Based on `https://mcp.swiggy.com/builders/docs/`:
- **Swiggy Food MCP (`https://mcp.swiggy.com/food`)** exposes Streamable HTTP JSON-RPC tools: `get_addresses`, `search_restaurants`, `get_restaurant_menu`, `search_menu`, `update_food_cart`, `flush_food_cart`, `fetch_food_coupons`, `apply_food_coupon`, `get_food_cart`, `place_food_order`, and `track_food_order`.
- **Technical constraints**: Swiggy Food carts are scoped to a **single restaurant** at a time, and Cash on Delivery (COD) is capped at **₹1000**.

## 2. Unmet Student Needs (Hypotheses to Validate via Primary Research)
1. **Small-basket delivery fee friction**: Individual ₹100–₹150 student meals incur disproportionate delivery fees.
2. **Group coordination overhead**: Friends coordinate orders in WhatsApp chats, manually calculate splits, and struggle to find one restaurant that satisfies both vegetarian and non-vegetarian budgets.
3. **Short class-break timing**: 45-minute lunch windows and hostel gate pickup bottlenecks cause missed or delayed deliveries.

> **Evidence Status**: These are product hypotheses until primary survey and interview responses are collected via the **Campus Research** module. Before responses are recorded, the dashboard displays `"Research validation pending — illustrative data only."`

## 3. Differentiation
Campus Circles is **not** a generic split-bill calculator:
- It adds a **campus demand coordination & intelligence layer** (ML demand forecasting, group dietary/budget compatibility scoring, and meal-window consolidation) on top of Swiggy's single-restaurant cart model.
- It enforces hard vegetarian/budget constraints deterministically and requires explicit user confirmation before checkout.

## 4. Interview & Observation Guide (5–10 Students)
- **Interview targets**: 1st–4th year UG hostelers, PG students, and day scholars.
- **Key questions**: Ordering frequency, typical meal budget, group vs solo frequency, top frustration (fees vs coordination vs gate handoff), willingness to join a 1:00 PM or 11:30 PM circle.
- **Observation checklist**: Observe 1:00 PM hostel gate rider congestion and measure time spent coordinating group orders.
