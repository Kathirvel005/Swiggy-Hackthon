"""Constrained Python combinatorial budget optimizer using exact Decimal arithmetic."""

from decimal import Decimal
from typing import Dict, List, Optional, Tuple

from sqlalchemy.orm import Session

from app.models.restaurant import MenuCategory, MenuItem, Restaurant
from app.schemas.ai import AllocatedItemOut, OptimizationPlanOut, OptimizerMemberInput
from app.services.cart_service import calculate_cart_charges
from app.utils.money import ZERO, money_to_paise, paise_to_money, quantize_money, to_decimal


def _is_item_compatible(item: MenuItem, member: OptimizerMemberInput) -> bool:
    if not item.is_available:
        return False
    diet = member.dietary_type.lower()
    if diet == "vegan" and item.dietary_type != "vegan":
        return False
    if diet == "veg" and not item.is_veg:
        return False
    if diet == "eggetarian":
        has_egg = "egg" in [a.lower() for a in (item.allergens or [])] or "egg" in item.name.lower()
        if not item.is_veg and not has_egg:
            return False

    member_allergies = {a.strip().lower() for a in (member.allergies or []) if a.strip()}
    item_allergens = {a.strip().lower() for a in (item.allergens or []) if a.strip()}
    if member_allergies & item_allergens:
        return False
    return True


def _score_item_for_member(
    item: MenuItem,
    restaurant: Restaurant,
    category_name: str,
    member: OptimizerMemberInput,
) -> float:
    score = float(item.rating) * 10.0
    if item.is_bestseller:
        score += 12.0
    if member.dietary_type == "non_veg" and not item.is_veg:
        score += 14.0
    if member.dietary_type in ("veg", "vegan") and item.is_veg:
        score += 10.0
    if item.spice_level == member.spice_level:
        score += 12.0

    fav_cuisines = [c.lower() for c in (member.favorite_cuisines or [])]
    if any(c in restaurant.cuisine_type.lower() or restaurant.cuisine_type.lower() in c for c in fav_cuisines):
        score += 22.0

    tags = [t.lower() for t in (item.tags or [])]
    # Prefer substantial meal items over beverages-only when optimizing meals
    if "beverage" in tags or "dessert" in tags:
        score -= 18.0
    if "bestseller" in tags or "combo" in tags or "biryani" in tags or "pizza" in tags:
        score += 8.0
    if "main" in category_name.lower() or "bowl" in category_name.lower() or "thali" in category_name.lower():
        score += 6.0
    return score


def _beam_optimize_restaurant(
    restaurant: Restaurant,
    items_with_cat: List[Tuple[MenuItem, str]],
    members: List[OptimizerMemberInput],
    total_budget: Decimal,
    individual_limit: Optional[Decimal],
    mode: str,
) -> OptimizationPlanOut:
    n = len(members)
    if n == 0:
        return OptimizationPlanOut(
            mode=mode,
            feasible=False,
            restaurant_id=restaurant.id,
            restaurant_name=restaurant.name,
            total_budget=total_budget,
            items_subtotal=ZERO,
            discount_amount=ZERO,
            delivery_fee=ZERO,
            tax_amount=ZERO,
            shared_charges=ZERO,
            total_cost=ZERO,
            remaining_budget=total_budget,
            estimated_savings=ZERO,
            reason="No group members provided for optimization.",
            alternatives=["Add at least one member to run optimization."],
        )

    # Build per-member candidate items sorted by mode priority
    candidates_per_member: List[List[Tuple[MenuItem, float, str]]] = []
    for m in members:
        valid: List[Tuple[MenuItem, float, str]] = []
        m_cap = m.individual_budget or individual_limit
        for item, cat_name in items_with_cat:
            if not _is_item_compatible(item, m):
                continue
            if m_cap is not None and to_decimal(item.price) > m_cap:
                continue
            pref_score = _score_item_for_member(item, restaurant, cat_name, m)
            reason_parts = []
            if m.dietary_type in ("veg", "vegan") and item.is_veg:
                reason_parts.append(f"Matches {m.dietary_type} preference")
            elif m.dietary_type == "non_veg" and not item.is_veg:
                reason_parts.append("Matches non-veg preference")
            if item.is_bestseller:
                reason_parts.append("Bestseller")
            if any(c.lower() in restaurant.cuisine_type.lower() for c in m.favorite_cuisines):
                reason_parts.append(f"Favorite cuisine ({restaurant.cuisine_type})")
            if not reason_parts:
                reason_parts.append(f"Fits ₹{item.price} meal budget")
            valid.append((item, pref_score, ", ".join(reason_parts)))

        if not valid:
            return OptimizationPlanOut(
                mode=mode,
                feasible=False,
                restaurant_id=restaurant.id,
                restaurant_name=restaurant.name,
                total_budget=total_budget,
                items_subtotal=ZERO,
                discount_amount=ZERO,
                delivery_fee=ZERO,
                tax_amount=ZERO,
                shared_charges=ZERO,
                total_cost=ZERO,
                remaining_budget=total_budget,
                estimated_savings=ZERO,
                reason=(
                    f"No compatible menu items found at {restaurant.name} for {m.name} "
                    f"(dietary={m.dietary_type}, allergies={m.allergies or 'none'}, limit={m_cap or 'none'})."
                ),
                alternatives=[
                    "Try flexible restaurant mode to scan all 10 sample restaurants.",
                    "Increase individual budget limit or relax allergy/cuisine filters.",
                ],
            )

        # Sort candidates so beam search explores best items first
        if mode == "cheapest":
            valid.sort(key=lambda x: (x[0].price, -x[1]))
        elif mode == "best_match":
            valid.sort(key=lambda x: (-x[1], x[0].price))
        else:
            valid.sort(key=lambda x: (-(x[1] - float(x[0].price) * 0.12), x[0].price))
        candidates_per_member.append(valid[:8])

    # Beam search across members to find feasible combinations within total_budget
    # State: (chosen_tuples_list, subtotal_paise, total_pref_score)
    beam: List[Tuple[List[Tuple[MenuItem, float, str]], int, float]] = [([], 0, 0.0)]
    budget_paise = money_to_paise(total_budget)

    for m_idx in range(n):
        next_beam: List[Tuple[List[Tuple[MenuItem, float, str]], int, float]] = []
        for chosen, sub_p, score_acc in beam:
            for cand in candidates_per_member[m_idx]:
                item, pscore, _ = cand
                item_p = money_to_paise(to_decimal(item.price))
                new_sub = sub_p + item_p
                # Quick upper bound prune: delivery/tax won't shrink below item subtotal - max discount
                if new_sub - money_to_paise(to_decimal(restaurant.discount_cap)) > budget_paise:
                    continue
                next_beam.append((chosen + [cand], new_sub, score_acc + pscore))

        if not next_beam:
            break

        if mode == "cheapest":
            next_beam.sort(key=lambda s: (s[1], -s[2]))
        elif mode == "best_match":
            next_beam.sort(key=lambda s: (-s[2], s[1]))
        else:
            next_beam.sort(key=lambda s: (-(s[2] - (s[1] / 100.0) * 0.15), s[1]))

        beam = next_beam[:45]

    feasible_solutions: List[
        Tuple[List[Tuple[MenuItem, float, str]], Decimal, Decimal, Decimal, Decimal, Decimal, float]
    ] = []
    min_observed_cost: Optional[Decimal] = None

    for chosen, sub_p, score_acc in beam:
        if len(chosen) != n:
            continue
        items_sub = paise_to_money(sub_p)
        discount, delivery_fee, tax, grand_total = calculate_cart_charges(items_sub, restaurant)
        if min_observed_cost is None or grand_total < min_observed_cost:
            min_observed_cost = grand_total
        if grand_total > total_budget:
            continue

        # Check individual limits including equal share of shared charges
        shared_net = quantize_money(delivery_fee + tax - discount)
        per_member_shared = quantize_money(shared_net / Decimal(n))
        individual_ok = True
        for idx, (item, _, _) in enumerate(chosen):
            m_cap = members[idx].individual_budget or individual_limit
            if m_cap is not None and quantize_money(to_decimal(item.price) + per_member_shared) > m_cap:
                individual_ok = False
                break
        if not individual_ok:
            continue

        feasible_solutions.append(
            (chosen, items_sub, discount, delivery_fee, tax, grand_total, score_acc)
        )

    if not feasible_solutions:
        cheapest_fallback = None
        if min_observed_cost is not None:
            diff = quantize_money(min_observed_cost - total_budget)
            reason = (
                f"Minimum achievable group total at {restaurant.name} is ₹{min_observed_cost} "
                f"(exceeds ₹{total_budget} budget by ₹{diff})."
            )
            cheapest_fallback = f"Increase total group budget to at least ₹{min_observed_cost}."
        else:
            reason = f"Could not fit all {n} member meals within ₹{total_budget} at {restaurant.name}."
            cheapest_fallback = "Try flexible restaurant selection or increase budget."

        return OptimizationPlanOut(
            mode=mode,
            feasible=False,
            restaurant_id=restaurant.id,
            restaurant_name=restaurant.name,
            total_budget=total_budget,
            items_subtotal=ZERO,
            discount_amount=ZERO,
            delivery_fee=ZERO,
            tax_amount=ZERO,
            shared_charges=ZERO,
            total_cost=ZERO,
            remaining_budget=total_budget,
            estimated_savings=ZERO,
            reason=reason,
            alternatives=[
                cheapest_fallback,
                "Switch to 'Cheapest Combination' mode or try budget-friendly restaurants like Dosa Plaza or Kathi Roll Republic.",
            ],
        )

    # Pick winning solution based on mode
    if mode == "cheapest":
        feasible_solutions.sort(key=lambda x: (x[5], -x[6]))
    elif mode == "best_match":
        feasible_solutions.sort(key=lambda x: (-x[6], x[5]))
    else:
        # Balanced: strong preference score + healthy remaining budget + discount utilization
        feasible_solutions.sort(
            key=lambda x: (-(x[6] + float(x[2]) * 0.25 - float(x[5]) * 0.06), x[5])
        )

    chosen, items_sub, discount, delivery_fee, tax, grand_total, _ = feasible_solutions[0]

    # Exact paise allocation so sum of total_member_payable == grand_total to the paisa
    shared_net = quantize_money(delivery_fee + tax - discount)
    shared_net_paise = money_to_paise(shared_net)
    base_share_paise = shared_net_paise // n if n > 0 else 0
    remainder_paise = shared_net_paise - (base_share_paise * n)

    allocations: List[AllocatedItemOut] = []
    menu_savings = ZERO
    for idx, (item, _, match_reason) in enumerate(chosen):
        m = members[idx]
        # Distribute positive/negative remainder by 1 paisa across first |remainder| members
        if remainder_paise > 0 and idx < remainder_paise:
            m_shared_p = base_share_paise + 1
        elif remainder_paise < 0 and idx < abs(remainder_paise):
            m_shared_p = base_share_paise - 1
        else:
            m_shared_p = base_share_paise

        m_shared = paise_to_money(m_shared_p)
        unit_p = to_decimal(item.price)
        m_total = quantize_money(unit_p + m_shared)
        if item.original_price and to_decimal(item.original_price) > unit_p:
            menu_savings = quantize_money(menu_savings + (to_decimal(item.original_price) - unit_p))

        allocations.append(
            AllocatedItemOut(
                member_id=m.user_id or f"member-{idx + 1}",
                member_name=m.name,
                dietary_type=m.dietary_type,
                menu_item_id=item.id,
                item_name=item.name,
                is_veg=item.is_veg,
                unit_price=unit_p,
                quantity=1,
                shared_charge_share=m_shared,
                total_member_payable=m_total,
                match_reason=match_reason,
            )
        )

    total_savings = quantize_money(discount + menu_savings)
    remaining = quantize_money(total_budget - grand_total)
    mode_label = {
        "cheapest": "Cheapest Combination",
        "best_match": "Best Preference Match",
        "balanced": "Balanced Budget Option",
    }.get(mode, mode)

    reason = (
        f"{mode_label} from {restaurant.name}: covers all {n} members respecting dietary & allergy filters. "
        f"Items subtotal ₹{items_sub}, restaurant discount -₹{discount}, delivery ₹{delivery_fee}, GST ₹{tax} "
        f"= ₹{grand_total} total (₹{remaining} under budget)."
    )

    return OptimizationPlanOut(
        mode=mode,
        feasible=True,
        restaurant_id=restaurant.id,
        restaurant_name=restaurant.name,
        total_budget=total_budget,
        items_subtotal=items_sub,
        discount_amount=discount,
        delivery_fee=delivery_fee,
        tax_amount=tax,
        shared_charges=quantize_money(delivery_fee + tax),
        total_cost=grand_total,
        remaining_budget=remaining,
        estimated_savings=total_savings,
        reason=reason,
        allocations=allocations,
        alternatives=[],
    )


def optimize_group_budget(
    db: Session,
    members: List[OptimizerMemberInput],
    total_budget: Decimal,
    individual_limit: Optional[Decimal] = None,
    restaurant_id: Optional[str] = None,
    mode: str = "balanced",
) -> OptimizationPlanOut:
    total_budget = quantize_money(total_budget)
    if restaurant_id:
        restaurants = (
            db.query(Restaurant)
            .filter(Restaurant.id == restaurant_id, Restaurant.is_open.is_(True))
            .all()
        )
    else:
        restaurants = db.query(Restaurant).filter(Restaurant.is_open.is_(True)).all()

    if not restaurants:
        return OptimizationPlanOut(
            mode=mode,
            feasible=False,
            total_budget=total_budget,
            items_subtotal=ZERO,
            discount_amount=ZERO,
            delivery_fee=ZERO,
            tax_amount=ZERO,
            shared_charges=ZERO,
            total_cost=ZERO,
            remaining_budget=total_budget,
            estimated_savings=ZERO,
            reason="No open restaurants found in database.",
            alternatives=["Check restaurant availability."],
        )

    plans: List[OptimizationPlanOut] = []
    for rest in restaurants:
        cats = {c.id: c.name for c in db.query(MenuCategory).filter(MenuCategory.restaurant_id == rest.id).all()}
        items = (
            db.query(MenuItem)
            .filter(MenuItem.restaurant_id == rest.id, MenuItem.is_available.is_(True))
            .all()
        )
        items_with_cat = [(it, cats.get(it.category_id, "")) for it in items]
        plan = _beam_optimize_restaurant(
            rest, items_with_cat, members, total_budget, individual_limit, mode
        )
        plans.append(plan)

    feasible_plans = [p for p in plans if p.feasible]
    if feasible_plans:
        if mode == "cheapest":
            feasible_plans.sort(key=lambda p: p.total_cost)
        elif mode == "best_match":
            feasible_plans.sort(key=lambda p: (-p.estimated_savings, -p.items_subtotal))
        else:
            # Balanced prefers high savings + healthy utilization (~70-95% of budget)
            feasible_plans.sort(
                key=lambda p: (
                    -(float(p.estimated_savings) * 0.4 + float(p.items_subtotal) * 0.15),
                    p.total_cost,
                )
            )
        return feasible_plans[0]

    # Return the closest infeasible plan with suggestions
    return plans[0]
