"""Transparent bill-splitting engine with exact paise remainder reconciliation."""

from collections import defaultdict
from decimal import Decimal
from typing import Any, Dict, List

from sqlalchemy.orm import Session

from app.models.cart import CartItem
from app.models.group import Group, GroupMember
from app.models.restaurant import MenuItem, Restaurant
from app.models.user import User
from app.services.cart_service import calculate_cart_charges
from app.utils.money import ZERO, money_to_paise, paise_to_money, quantize_money, to_decimal


def _distribute_paise(total_paise: int, weights: List[int]) -> List[int]:
    """Distribute integer paise across members proportionally to weights with exact sum."""
    n = len(weights)
    if n == 0:
        return []
    total_weight = sum(weights)
    if total_weight <= 0:
        weights = [1] * n
        total_weight = n

    sign = 1 if total_paise >= 0 else -1
    abs_total = abs(total_paise)
    raw = [(abs_total * w) for w in weights]
    shares = [r // total_weight for r in raw]
    remainders = [(r % total_weight, idx) for idx, r in enumerate(raw)]
    deficit = abs_total - sum(shares)
    remainders.sort(key=lambda x: (-x[0], x[1]))
    for i in range(deficit):
        shares[remainders[i][1]] += 1
    return [sign * s for s in shares]


def compute_bill_split(
    member_subtotals: List[Dict[str, Any]],
    restaurant: Restaurant | None,
    split_method: str = "proportional",
) -> Dict[str, Any]:
    """Compute exact individual bills whose sum equals the final group total."""
    items_subtotal = sum((to_decimal(m["item_subtotal"]) for m in member_subtotals), ZERO)
    items_subtotal = quantize_money(items_subtotal)
    discount_amount, delivery_fee, tax_amount, total_amount = calculate_cart_charges(
        items_subtotal, restaurant
    )

    active = [m for m in member_subtotals if to_decimal(m["item_subtotal"]) > ZERO]
    if not active:
        return {
            "split_method": split_method,
            "items_subtotal": ZERO,
            "discount_amount": ZERO,
            "delivery_fee": ZERO,
            "tax_amount": ZERO,
            "total_amount": ZERO,
            "allocations": [],
        }

    if split_method == "equal":
        weights = [1 for _ in active]
    else:
        weights = [money_to_paise(to_decimal(m["item_subtotal"])) for m in active]

    discount_shares_p = _distribute_paise(money_to_paise(discount_amount), weights)
    delivery_shares_p = _distribute_paise(money_to_paise(delivery_fee), weights)
    tax_shares_p = _distribute_paise(money_to_paise(tax_amount), weights)

    allocations: List[Dict[str, Any]] = []
    running_sum = ZERO

    for idx, m in enumerate(active):
        sub = quantize_money(to_decimal(m["item_subtotal"]))
        disc = paise_to_money(discount_shares_p[idx])
        deliv = paise_to_money(delivery_shares_p[idx])
        tax = paise_to_money(tax_shares_p[idx])
        final_amt = quantize_money(sub - disc + deliv + tax)
        running_sum = quantize_money(running_sum + final_amt)

        allocations.append(
            {
                "user_id": m["user_id"],
                "user_name": m["user_name"],
                "items": m.get("items", []),
                "item_subtotal": sub,
                "discount_share": disc,
                "delivery_share": deliv,
                "tax_share": tax,
                "extra_charges": ZERO,
                "final_amount": final_amt,
                "status": "pending",
            }
        )

    # Guarantee exact penny/paisa reconciliation
    diff_paise = money_to_paise(total_amount) - money_to_paise(running_sum)
    if diff_paise != 0 and allocations:
        allocations[0]["final_amount"] = quantize_money(
            allocations[0]["final_amount"] + paise_to_money(diff_paise)
        )

    return {
        "split_method": split_method,
        "items_subtotal": items_subtotal,
        "discount_amount": discount_amount,
        "delivery_fee": delivery_fee,
        "tax_amount": tax_amount,
        "total_amount": total_amount,
        "allocations": allocations,
    }


def preview_group_bill(db: Session, group_id: str, split_method: str | None = None) -> Dict[str, Any]:
    group = db.query(Group).filter(Group.id == group_id).first()
    method = split_method or (group.split_method if group else "proportional")
    cart_rows = db.query(CartItem).filter(CartItem.group_id == group_id).all()

    by_user: Dict[str, List[Dict[str, Any]]] = defaultdict(list)
    sub_by_user: Dict[str, Decimal] = defaultdict(lambda: ZERO)
    rest_id = group.restaurant_id if group else None

    for row in cart_rows:
        mi = db.query(MenuItem).filter(MenuItem.id == row.menu_item_id).first()
        if not mi:
            continue
        if rest_id is None:
            rest_id = mi.restaurant_id
        line_total = quantize_money(to_decimal(row.unit_price) * row.quantity)
        sub_by_user[row.user_id] = quantize_money(sub_by_user[row.user_id] + line_total)
        by_user[row.user_id].append(
            {
                "menu_item_id": mi.id,
                "item_name": mi.name,
                "quantity": row.quantity,
                "unit_price": to_decimal(row.unit_price),
                "total_price": line_total,
                "is_veg": mi.is_veg,
            }
        )

    restaurant = db.query(Restaurant).filter(Restaurant.id == rest_id).first() if rest_id else None
    members = (
        db.query(GroupMember)
        .filter(GroupMember.group_id == group_id, GroupMember.status == "active")
        .all()
    )
    member_inputs: List[Dict[str, Any]] = []
    for gm in members:
        u = db.query(User).filter(User.id == gm.user_id).first()
        if not u:
            continue
        member_inputs.append(
            {
                "user_id": u.id,
                "user_name": u.full_name,
                "item_subtotal": sub_by_user.get(u.id, ZERO),
                "items": by_user.get(u.id, []),
            }
        )

    return compute_bill_split(member_inputs, restaurant, method)
