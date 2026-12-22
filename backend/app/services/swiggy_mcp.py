"""Swiggy Food MCP Client Adapter supporting Live Streamable HTTP JSON-RPC and Simulation Mode."""

import asyncio
import logging
from typing import Any

import httpx
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.config import Settings, get_settings
from app.core.errors import AppError
from app.models.entities import MenuItem, Restaurant

logger = logging.getLogger("swiggy_campus.mcp")

OFFICIAL_FOOD_MCP_TOOLS: tuple[str, ...] = (
    "get_addresses",
    "search_restaurants",
    "get_restaurant_menu",
    "search_menu",
    "update_food_cart",
    "flush_food_cart",
    "fetch_food_coupons",
    "apply_food_coupon",
    "get_food_cart",
    "place_food_order",
    "track_food_order",
)

SIMULATED_COUPONS: dict[str, dict[str, Any]] = {
    "CAMPUS30": {
        "code": "CAMPUS30",
        "description": "₹30 off on group orders above ₹250 (Simulation Offer)",
        "min_cart_inr": 250.0,
        "discount_inr": 30.0,
    },
    "CIRCLE50": {
        "code": "CIRCLE50",
        "description": "₹50 off on orders above ₹450 (Simulation Offer)",
        "min_cart_inr": 450.0,
        "discount_inr": 50.0,
    },
}


class SwiggyMCPAdapter:
    """Adapter around Swiggy Food MCP (`https://mcp.swiggy.com/food`) with clear simulation fallback."""

    def __init__(self, settings: Settings | None = None) -> None:
        self.settings = settings or get_settings()

    @property
    def mode(self) -> str:
        return self.settings.effective_mcp_mode

    async def invoke_live_tool(self, tool_name: str, arguments: dict[str, Any]) -> dict[str, Any]:
        """Invoke an official Swiggy Food MCP tool via Streamable HTTP JSON-RPC."""
        if tool_name not in OFFICIAL_FOOD_MCP_TOOLS:
            raise AppError("MCP_INVALID_TOOL", f"Tool '{tool_name}' is not in Swiggy Food MCP catalog.")

        token = self.settings.swiggy_mcp_access_token.strip()
        if not token:
            raise AppError(
                "MCP_NOT_AUTHENTICATED",
                "Swiggy MCP live access token is not configured; using simulation mode instead.",
                status_code=503,
            )

        payload = {
            "jsonrpc": "2.0",
            "id": f"campus-{tool_name}",
            "method": "tools/call",
            "params": {"name": tool_name, "arguments": arguments},
        }
        headers = {
            "Content-Type": "application/json",
            "Accept": "application/json, text/event-stream",
            "Authorization": f"Bearer {token}",
        }

        last_exc: Exception | None = None
        async with httpx.AsyncClient(timeout=self.settings.swiggy_mcp_timeout_seconds) as client:
            for attempt in range(2):
                try:
                    resp = await client.post(self.settings.swiggy_mcp_url, headers=headers, json=payload)
                except (httpx.TimeoutException, httpx.HTTPError) as exc:
                    last_exc = exc
                    if attempt == 0:
                        await asyncio.sleep(0.4)
                        continue
                    raise AppError(
                        "MCP_UNAVAILABLE",
                        "Unable to reach Swiggy Food MCP endpoint.",
                        status_code=503,
                    ) from exc

                if resp.status_code == 401:
                    raise AppError(
                        "MCP_UNAUTHORIZED",
                        "Swiggy MCP OAuth token was rejected or expired.",
                        status_code=401,
                    )
                if resp.status_code == 429:
                    raise AppError(
                        "MCP_RATE_LIMITED",
                        "Swiggy MCP rate limit reached. Please retry shortly.",
                        status_code=429,
                    )
                if resp.status_code >= 500 and attempt == 0:
                    await asyncio.sleep(0.4)
                    continue
                if resp.status_code >= 400:
                    raise AppError(
                        "MCP_TOOL_ERROR",
                        f"Swiggy MCP returned status {resp.status_code}.",
                        status_code=502,
                    )

                body = resp.json()
                if "error" in body:
                    raise AppError(
                        "MCP_RPC_ERROR",
                        str(body["error"].get("message", "Swiggy MCP tool returned an error.")),
                        status_code=502,
                    )
                result = body.get("result", {})
                if result.get("isError"):
                    raise AppError("MCP_TOOL_FAILED", "Swiggy MCP tool execution failed.", status_code=502)
                structured = result.get("structuredContent")
                if isinstance(structured, dict):
                    return structured
                return {"content": result.get("content", [])}

        raise AppError(
            "MCP_UNAVAILABLE",
            f"Swiggy MCP call failed: {last_exc.__class__.__name__ if last_exc else 'unknown'}",
            status_code=503,
        )

    def discover_restaurants(
        self,
        db: Session,
        *,
        cuisine: str | None = None,
        max_budget: float | None = None,
        query: str | None = None,
        veg_only: bool = False,
    ) -> dict[str, Any]:
        """Discover open restaurants & matching menu items from local simulation DB (or live MCP descriptor)."""
        rest_stmt = select(Restaurant).where(Restaurant.availability_status == "OPEN")
        if veg_only:
            rest_stmt = rest_stmt.where(Restaurant.veg_friendly.is_(True))
        restaurants = list(db.scalars(rest_stmt.order_by(Restaurant.rating.desc())).all())

        item_stmt = select(MenuItem).where(MenuItem.in_stock.is_(True))
        if veg_only:
            item_stmt = item_stmt.where(MenuItem.is_veg.is_(True))
        if max_budget is not None:
            item_stmt = item_stmt.where(MenuItem.price_inr <= max_budget)
        if cuisine and cuisine.strip() and cuisine.lower() != "any":
            item_stmt = item_stmt.where(MenuItem.cuisine.ilike(f"%{cuisine.strip()}%"))
        if query and query.strip():
            term = f"%{query.strip()}%"
            item_stmt = item_stmt.where(MenuItem.name.ilike(term) | MenuItem.cuisine.ilike(term))

        items = list(db.scalars(item_stmt.order_by(MenuItem.price_inr.asc())).all())
        if cuisine and cuisine.strip() and cuisine.lower() != "any":
            restaurants = [r for r in restaurants if cuisine.strip().lower() in r.cuisine.lower()]

        return {
            "mode": self.mode,
            "is_simulated": self.mode != "live",
            "disclaimer": (
                "Connected to live Swiggy Food MCP."
                if self.mode == "live"
                else (
                    "Simulation Mode — Sample campus catalog mirroring Swiggy Food MCP schemas "
                    "(no live Swiggy orders placed)."
                )
            ),
            "supported_mcp_tools": list(OFFICIAL_FOOD_MCP_TOOLS),
            "restaurants": restaurants,
            "menu_items": items,
            "coupons": list(SIMULATED_COUPONS.values()),
        }
