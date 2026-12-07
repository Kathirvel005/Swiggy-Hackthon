"""BiteBot AI conversational assistant grounded in database records & Python optimizer."""

import json
import re
from decimal import Decimal
from typing import Any, Dict, List, Optional

from sqlalchemy.orm import Session

from app.ai.optimizer import optimize_group_budget
from app.core.config import get_settings
from app.models.group import Group, GroupMember
from app.models.restaurant import MenuItem, Restaurant
from app.models.user import User
from app.schemas.ai import BiteBotChatResponse, OptimizationPlanOut, OptimizerMemberInput
from app.services.bill_splitter import preview_group_bill
from app.services.cart_service import build_group_cart_snapshot
from app.utils.money import quantize_money, to_decimal

WORD_NUMBERS = {
    "one": 1,
    "two": 2,
    "three": 3,
    "four": 4,
    "five": 5,
    "six": 6,
    "seven": 7,
    "eight": 8,
    "nine": 9,
    "ten": 10,
}


def _extract_group_size(text: str) -> Optional[int]:
    lower = text.lower()
    m = re.search(r"(?:group\s+of|for|are)\s+(\d+|one|two|three|four|five|six|seven|eight|nine|ten)\b", lower)
    if m:
        raw = m.group(1)
        return int(raw) if raw.isdigit() else WORD_NUMBERS.get(raw)
    m2 = re.search(r"(\d+|one|two|three|four|five|six|seven|eight|nine|ten)\s+(?:students|members|friends|people)", lower)
    if m2:
        raw = m2.group(1)
        return int(raw) if raw.isdigit() else WORD_NUMBERS.get(raw)
    return None


def _extract_budget(text: str) -> Optional[Decimal]:
    cleaned = text.replace(",", "")
    m = re.search(r"(?:₹|rs\.?|inr|budget(?:\s+of)?|under|within)\s*(\d{2,6})", cleaned, re.IGNORECASE)
    if m:
        return to_decimal(m.group(1))
    m2 = re.search(r"(\d{3,6})\s*(?:₹|rs\.?|inr|rupees|budget)", cleaned, re.IGNORECASE)
    if m2:
        return to_decimal(m2.group(1))
    return None


def _extract_veg_count(text: str, total: int) -> Optional[int]:
    lower = text.lower()
    if "all veg" in lower or "only veg" in lower or "vegetarian food" in lower:
        return total
    m = re.search(
        r"(\d+|one|two|three|four|five|six|seven|eight|nine|ten)\s+(?:members?\s+are\s+|are\s+)?veg(?:etarian)?",
        lower,
    )
    if m:
        raw = m.group(1)
        val = int(raw) if raw.isdigit() else WORD_NUMBERS.get(raw, 0)
        return min(val, total)
    if "vegetarian" in lower or "veg" in lower:
        return total
    return None


def _maybe_openai_explain(
    user_message: str,
    structured_context: Dict[str, Any],
) -> Optional[str]:
    settings = get_settings()
    if not settings.OPENAI_API_KEY:
        return None
    try:
        from openai import OpenAI

        client = OpenAI(api_key=settings.OPENAI_API_KEY)
        resp = client.chat.completions.create(
            model=settings.OPENAI_MODEL,
            temperature=0.3,
            max_tokens=320,
            messages=[
                {
                    "role": "system",
                    "content": (
                        "You are BiteBot AI, a helpful group food ordering assistant for GroupBite AI. "
                        "Explain the grounded database and optimizer numbers clearly and concisely in INR (₹). "
                        "NEVER invent prices, discounts, or items not present in the provided JSON context."
                    ),
                },
                {
                    "role": "user",
                    "content": f"User question: {user_message}\n\nGrounded backend data:\n{json.dumps(structured_context, default=str)}",
                },
            ],
        )
        content = resp.choices[0].message.content
        return content.strip() if content else None
    except Exception:
        return None


def run_bitebot_chat(
    db: Session,
    message: str,
    current_user: User,
    group_id: Optional[str] = None,
) -> BiteBotChatResponse:
    lower = message.lower()

    # 1. Bill / Cart questions for a specific group
    if group_id and any(
        kw in lower for kw in ("how much", "pay", "split", "bill", "cart", "each member", "best combination")
    ):
        group = db.query(Group).filter(Group.id == group_id).first()
        if group:
            cart = build_group_cart_snapshot(db, group_id)
            if ("how much" in lower or "pay" in lower or "split" in lower or "bill" in lower) and cart.total_items_count > 0:
                bill = preview_group_bill(db, group_id, group.split_method)
                bill_rows = [
                    {
                        "member_name": b["user_name"],
                        "item_subtotal": str(b["item_subtotal"]),
                        "discount_share": str(b["discount_share"]),
                        "delivery_share": str(b["delivery_share"]),
                        "tax_share": str(b["tax_share"]),
                        "final_amount": str(b["final_amount"]),
                    }
                    for b in bill["allocations"]
                ]
                lines = [
                    f"Here is the live bill split for **{group.name}** ({group.split_method} shared charges):",
                    f"- Total Group Payable: **₹{bill['total_amount']}** (Subtotal ₹{bill['items_subtotal']}, Discount -₹{bill['discount_amount']}, Delivery ₹{bill['delivery_fee']}, Tax ₹{bill['tax_amount']})",
                ]
                for row in bill_rows:
                    lines.append(
                        f"- **{row['member_name']}**: ₹{row['final_amount']} (Items ₹{row['item_subtotal']})"
                    )
                fallback_reply = "\n".join(lines)
                llm_reply = _maybe_openai_explain(message, {"bill": bill, "cart_items": len(cart.items)})
                return BiteBotChatResponse(
                    reply=llm_reply or fallback_reply,
                    engine_mode="openai" if llm_reply else "python_fallback",
                    intent="bill_split_query",
                    bill_summary=bill_rows,
                )

    # 2. Cheapest vegetarian / specific menu search queries
    if "cheapest" in lower and ("veg" in lower or "food" in lower or "option" in lower) and not _extract_group_size(lower):
        veg_only = "veg" in lower
        q = db.query(MenuItem).filter(MenuItem.is_available.is_(True))
        if veg_only:
            q = q.filter(MenuItem.is_veg.is_(True))
        items = q.order_by(MenuItem.price.asc()).limit(6).all()
        suggestions = []
        lines = ["Here are the cheapest available menu options from our sample restaurants:"]
        for it in items:
            rest = db.query(Restaurant).filter(Restaurant.id == it.restaurant_id).first()
            r_name = rest.name if rest else "Sample Restaurant"
            suggestions.append(
                {
                    "menu_item_id": it.id,
                    "name": it.name,
                    "price": str(it.price),
                    "is_veg": it.is_veg,
                    "restaurant_id": it.restaurant_id,
                    "restaurant_name": r_name,
                }
            )
            lines.append(f"- **{it.name}** — ₹{it.price} ({'Veg' if it.is_veg else 'Non-Veg'}) from {r_name}")
        fallback_reply = "\n".join(lines)
        llm_reply = _maybe_openai_explain(message, {"cheapest_items": suggestions})
        return BiteBotChatResponse(
            reply=llm_reply or fallback_reply,
            engine_mode="openai" if llm_reply else "python_fallback",
            intent="cheapest_menu_search",
            suggested_items=suggestions,
        )

    # 3. Group Order Optimization Query (either from prompt params or active group)
    group_size = _extract_group_size(lower)
    budget = _extract_budget(lower)

    members_input: List[OptimizerMemberInput] = []
    restaurant_id: Optional[str] = None

    if group_id and group_size is None:
        group = db.query(Group).filter(Group.id == group_id).first()
        if group:
            restaurant_id = group.restaurant_id
            if budget is None:
                budget = to_decimal(group.total_budget)
            gms = (
                db.query(GroupMember)
                .filter(GroupMember.group_id == group_id, GroupMember.status == "active")
                .all()
            )
            for gm in gms:
                u = db.query(User).filter(User.id == gm.user_id).first()
                if not u:
                    continue
                pref = u.preference
                members_input.append(
                    OptimizerMemberInput(
                        user_id=u.id,
                        name=u.full_name,
                        dietary_type=pref.dietary_type if pref else "veg",
                        allergies=pref.allergies if pref else [],
                        favorite_cuisines=pref.favorite_cuisines if pref else [],
                        spice_level=pref.spice_level if pref else "medium",
                        individual_budget=gm.individual_budget or group.individual_budget_limit,
                    )
                )

    if not members_input:
        size = group_size or 4
        veg_count = _extract_veg_count(lower, size)
        if veg_count is None:
            veg_count = size // 2
        for idx in range(size):
            diet = "veg" if idx < veg_count else "non_veg"
            members_input.append(
                OptimizerMemberInput(
                    user_id=f"guest-{idx + 1}",
                    name=f"Student {idx + 1} ({'Veg' if diet == 'veg' else 'Non-Veg'})",
                    dietary_type=diet,
                    allergies=[],
                    favorite_cuisines=[],
                    spice_level="medium",
                )
            )

    if budget is None:
        budget = Decimal("1000.00")

    mode = "cheapest" if "cheap" in lower or "lowest" in lower else ("best_match" if "best" in lower else "balanced")
    plan: OptimizationPlanOut = optimize_group_budget(
        db=db,
        members=members_input,
        total_budget=budget,
        restaurant_id=restaurant_id,
        mode=mode,
    )

    suggested = [
        {
            "member_name": a.member_name,
            "menu_item_id": a.menu_item_id,
            "item_name": a.item_name,
            "price": str(a.unit_price),
            "payable": str(a.total_member_payable),
            "is_veg": a.is_veg,
        }
        for a in plan.allocations
    ]

    if plan.feasible:
        lines = [
            f"I found a **{plan.mode.replace('_', ' ').title()}** group order from **{plan.restaurant_name}** within your **₹{plan.total_budget}** budget:",
            f"- **Total Payable:** ₹{plan.total_cost} (Items ₹{plan.items_subtotal}, Discount -₹{plan.discount_amount}, Delivery ₹{plan.delivery_fee}, Tax ₹{plan.tax_amount})",
            f"- **Remaining Budget:** ₹{plan.remaining_budget} | **Estimated Savings:** ₹{plan.estimated_savings}",
            "",
            "**Member-wise Allocation:**",
        ]
        for a in plan.allocations:
            lines.append(
                f"- **{a.member_name}**: {a.item_name} (₹{a.unit_price} + ₹{a.shared_charge_share} shared = **₹{a.total_member_payable}**)"
            )
        fallback_reply = "\n".join(lines)
    else:
        fallback_reply = (
            f"I couldn't fit all {len(members_input)} meals under ₹{budget}: {plan.reason}\n"
            + "\n".join(f"- Suggestion: {alt}" for alt in plan.alternatives)
        )

    llm_reply = _maybe_openai_explain(
        message,
        {"optimization_plan": plan.model_dump(mode="json")},
    )
    return BiteBotChatResponse(
        reply=llm_reply or fallback_reply,
        engine_mode="openai" if llm_reply else "python_fallback",
        intent="group_budget_optimization",
        optimization=plan,
        suggested_items=suggested,
    )
