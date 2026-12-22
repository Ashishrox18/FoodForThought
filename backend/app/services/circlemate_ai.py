"""CircleMate — Groq-powered Campus Food Copilot with deterministic intent fallback."""

import asyncio
import json
import logging
import re
from typing import Any, Literal

import httpx
from pydantic import BaseModel, Field, ValidationError
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.config import Settings, get_settings
from app.models.entities import MealCircle, MenuItem, Restaurant
from app.services.circle_service import build_circle_detail
from ml.recommendation_model import rank_menu_items

logger = logging.getLogger("swiggy_campus.ai")

BUDGET_RE = re.compile(r"(?:₹|rs\.?|inr|under|budget(?:\s+of)?)\s*(\d{2,4})", re.IGNORECASE)
GROUP_SIZE_RE = re.compile(r"(\d{1,2})\s*(?:people|friends|students|members|persons)", re.IGNORECASE)


class CircleMateRequest(BaseModel):
    message: str = Field(..., min_length=1, max_length=600)
    circle_code: str | None = Field(default=None, max_length=24)
    campus_id: str | None = Field(default="campus-iitb", max_length=36)


class ExtractedIntent(BaseModel):
    intent: Literal[
        "recommend_meals",
        "group_match",
        "summarize_circle",
        "explain_bill",
        "create_circle_draft",
    ] = "recommend_meals"
    max_budget_inr: float = Field(default=160.0, ge=40.0, le=1000.0)
    dietary_pref: Literal["veg", "non_veg", "any"] = "any"
    cuisine: str = Field(default="Any", max_length=64)
    meal_type: str | None = Field(default=None, max_length=32)
    group_size: int = Field(default=1, ge=1, le=25)
    prefer_filling: bool = True


class CircleMateResponse(BaseModel):
    answer: str
    intent: str
    provider: str
    is_fallback: bool
    extracted_constraints: dict[str, Any]
    recommendations: list[dict[str, Any]] = Field(default_factory=list)
    circle_draft: dict[str, Any] | None = None
    disclaimer: str


def _deterministic_intent_extract(text: str) -> ExtractedIntent:
    lower = text.lower()
    budget_match = BUDGET_RE.search(text)
    budget = float(budget_match.group(1)) if budget_match else 160.0
    budget = max(40.0, min(1000.0, budget))

    group_match = GROUP_SIZE_RE.search(text)
    group_size = int(group_match.group(1)) if group_match else 1

    dietary: Literal["veg", "non_veg", "any"] = "any"
    if any(k in lower for k in ("veg", "vegetarian", "paneer", "pure veg")):
        if "non-veg" not in lower and "non veg" not in lower and "chicken" not in lower:
            dietary = "veg"

    cuisine = "Any"
    for c in ("North Indian", "South Indian", "Biryani", "Chinese", "Healthy"):
        if c.lower() in lower:
            cuisine = c
            break

    meal_type: str | None = None
    for m in ("breakfast", "lunch", "snacks", "dinner"):
        if m in lower:
            meal_type = m
            break
    if "late night" in lower or "midnight" in lower:
        meal_type = "late_night"

    intent: Literal[
        "recommend_meals",
        "group_match",
        "summarize_circle",
        "explain_bill",
        "create_circle_draft",
    ] = "recommend_meals"
    if "bill" in lower or "split" in lower or "payable" in lower:
        intent = "explain_bill"
    elif "summarize" in lower or "circle status" in lower:
        intent = "summarize_circle"
    elif "create" in lower and "circle" in lower:
        intent = "create_circle_draft"
    elif group_size > 1 or "group" in lower or "friends" in lower:
        intent = "group_match"

    return ExtractedIntent(
        intent=intent,
        max_budget_inr=budget,
        dietary_pref=dietary,
        cuisine=cuisine,
        meal_type=meal_type,
        group_size=group_size,
        prefer_filling=("filling" in lower or "heavy" in lower or "meal" in lower),
    )


async def _call_groq_json(prompt: str, settings: Settings, max_tokens: int = 260) -> str | None:
    api_key = settings.groq_api_key.strip()
    if not api_key:
        return None
    headers = {"Content-Type": "application/json", "Authorization": f"Bearer {api_key}"}
    body = {
        "model": settings.groq_model or "qwen/qwen3.8-27b",
        "messages": [
            {"role": "system", "content": "Output concise valid JSON only. Never invent prices or items."},
            {"role": "user", "content": prompt},
        ],
        "response_format": {"type": "json_object"},
        "temperature": 0.1,
        "max_tokens": max_tokens,
    }
    async with httpx.AsyncClient(timeout=settings.groq_timeout_seconds) as client:
        for attempt in range(2):
            try:
                resp = await client.post(
                    "https://api.groq.com/openai/v1/chat/completions", headers=headers, json=body
                )
            except (httpx.TimeoutException, httpx.HTTPError):
                if attempt == 0:
                    await asyncio.sleep(0.4)
                    continue
                return None
            if resp.status_code == 429 or resp.status_code >= 500:
                if attempt == 0:
                    await asyncio.sleep(0.5)
                    continue
                return None
            if resp.status_code >= 400:
                return None
            try:
                return str(resp.json()["choices"][0]["message"]["content"])
            except (KeyError, IndexError, TypeError):
                return None
    return None


async def handle_circlemate_chat(
    db: Session,
    req: CircleMateRequest,
    settings: Settings | None = None,
) -> CircleMateResponse:
    """Process student natural-language query using Groq NLU + deterministic catalog/ML ranking."""
    cfg = settings or get_settings()
    provider = "fallback"
    is_fallback = True
    extracted: ExtractedIntent | None = None

    if cfg.effective_ai_mode == "groq":
        nlu_prompt = (
            "Extract structured intent JSON from this campus student food query. "
            'Keys: intent ("recommend_meals"|"group_match"|"summarize_circle"|"explain_bill"|"create_circle_draft"), '
            'max_budget_inr (number 40..1000), dietary_pref ("veg"|"non_veg"|"any"), '
            'cuisine (string), meal_type (breakfast|lunch|snacks|dinner|late_night|null), '
            'group_size (int), prefer_filling (bool).\n'
            f'QUERY: "{req.message}"'
        )
        raw_nlu = await _call_groq_json(nlu_prompt, cfg, max_tokens=200)
        if raw_nlu:
            try:
                extracted = ExtractedIntent.model_validate(json.loads(raw_nlu))
                provider = f"groq ({cfg.groq_model})"
                is_fallback = False
            except (json.JSONDecodeError, ValidationError):
                extracted = None

    if extracted is None:
        extracted = _deterministic_intent_extract(req.message)

    # Execute grounded backend logic (never LLM arithmetic!)
    recommendations: list[dict[str, Any]] = []
    circle_draft: dict[str, Any] | None = None
    answer = ""

    if extracted.intent in {"summarize_circle", "explain_bill"} and req.circle_code:
        circle = db.scalar(select(MealCircle).where(MealCircle.circle_code == req.circle_code.upper()))
        if circle is None:
            answer = f"Circle '{req.circle_code}' was not found."
        else:
            detail = build_circle_detail(db, circle)
            if extracted.intent == "explain_bill":
                bills_txt = ", ".join(
                    f"{b.display_name}: ₹{b.payable_inr:.0f} "
                    f"(items ₹{b.items_subtotal_inr:.0f} + delivery ₹{b.share_delivery_fee_inr:.0f} "
                    f"+ GST ₹{b.share_taxes_inr:.0f})"
                    for b in detail.cart.participant_bills
                    if b.items_subtotal_inr > 0
                )
                answer = (
                    f"Circle {detail.circle_code} total bill is ₹{detail.cart.total_payable_inr:.0f} "
                    f"(Subtotal ₹{detail.cart.subtotal_inr:.0f}, 5% GST ₹{detail.cart.taxes_inr:.0f}, "
                    f"Delivery ₹{detail.cart.delivery_fee_inr:.0f}). "
                    f"Per-student split: {bills_txt or 'No meals selected yet.'}"
                )
            else:
                answer = (
                    f"Circle '{detail.name}' ({detail.circle_code}) for {detail.meal_window}: "
                    f"{detail.participants_selected_count}/{detail.participants_count} "
                    f"participants selected meals, group subtotal ₹{detail.cart.subtotal_inr:.0f}, "
                    f"avg ₹{detail.average_individual_spend:.0f}/person."
                )

    elif extracted.intent == "create_circle_draft":
        m_type = extracted.meal_type or "lunch"
        circle_draft = {
            "name": f"Campus {m_type.replace('_', ' ').title()} Circle",
            "meal_type": m_type,
            "max_individual_budget": extracted.max_budget_inr,
            "participant_limit": max(4, extracted.group_size),
            "campus_id": req.campus_id or "campus-iitb",
        }
        answer = (
            f"Prepared a {m_type.replace('_', ' ')} circle draft with ₹{extracted.max_budget_inr:.0f} max budget "
            f"and limit {circle_draft['participant_limit']} students. Review and confirm in Create Circle."
        )

    else:
        restaurants = {r.id: r for r in db.scalars(select(Restaurant)).all()}
        items = list(db.scalars(select(MenuItem)).all())
        ranked = rank_menu_items(
            items,
            restaurants,
            max_budget_inr=extracted.max_budget_inr,
            dietary_pref=extracted.dietary_pref,
            preferred_cuisine=extracted.cuisine,
            meal_type=extracted.meal_type,
            prefer_filling=extracted.prefer_filling,
        )
        recommendations = ranked[:4]
        if not recommendations:
            answer = (
                f"No {extracted.dietary_pref} menu items in the current catalog fit "
                f"under ₹{extracted.max_budget_inr:.0f}. "
                "Try increasing your budget or relaxing cuisine filters."
            )
        else:
            top_names = ", ".join(
                f"{r['name']} (₹{r['price_inr']:.0f} at {r['restaurant_name']})"
                for r in recommendations[:3]
            )
            if extracted.intent == "group_match":
                answer = (
                    f"For a group of {extracted.group_size} within ₹{extracted.max_budget_inr:.0f}/person, "
                    f"compatible catalog picks include: {top_names}. "
                    "Note: Swiggy carts belong to one restaurant per circle."
                )
            else:
                answer = f"Top catalog matches within ₹{extracted.max_budget_inr:.0f}: {top_names}."

        # Optional Groq natural-language polish on verified items only
        if not is_fallback and recommendations:
            explain_prompt = (
                "Summarize why these grounded menu items fit the student's request in 2 crisp sentences. "
                "Use ONLY the provided names and prices.\n"
                f"QUERY: {req.message}\nITEMS: {json.dumps(recommendations[:3])}\n"
                'Output JSON: {"answer": "string"}'
            )
            polished = await _call_groq_json(explain_prompt, cfg, max_tokens=160)
            if polished:
                try:
                    p_ans = str(json.loads(polished).get("answer", "")).strip()
                    if p_ans:
                        answer = p_ans
                except json.JSONDecodeError:
                    pass

    return CircleMateResponse(
        answer=answer,
        intent=extracted.intent,
        provider=provider,
        is_fallback=is_fallback,
        extracted_constraints=extracted.model_dump(),
        recommendations=recommendations,
        circle_draft=circle_draft,
        disclaimer="Recommendations strictly reflect verified catalog prices and deterministic ML ranking.",
    )
