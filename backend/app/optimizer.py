"""CampusBite Budget Fairness Engine.

Transparent, deterministic optimiser. All money is integer paise.
Never assigns a contribution above a member's declared budget unless
that member has explicitly allowed an over-budget confirmation.
"""

from __future__ import annotations

from dataclasses import asdict, dataclass, field

from .money import (
    format_inr,
    group_delivery_paise,
    gst_on,
    paise_to_inr,
    PACKAGING_PER_LINE_PAISE,
    split_evenly,
)


@dataclass
class MemberInput:
    student_id: int
    name: str
    budget_paise: int
    preference: str  # veg | nonveg | any
    diet_notes: str = ""
    allow_over_budget: bool = False


@dataclass
class ItemInput:
    id: str
    name: str
    price_paise: int
    is_veg: bool
    category: str
    shareable: bool = False
    tags: str = ""


@dataclass
class Assignment:
    student_id: int
    item_id: str
    item_name: str
    quantity: int
    unit_price_paise: int
    line_total_paise: int
    is_veg: bool


@dataclass
class MemberBill:
    student_id: int
    name: str
    budget_paise: int
    items_paise: int
    packaging_paise: int
    delivery_share_paise: int
    gst_paise: int
    contribution_paise: int
    leftover_paise: int
    preference: str
    within_budget: bool
    assignments: list[Assignment] = field(default_factory=list)


@dataclass
class OptimiserResult:
    restaurant_id: str
    restaurant_name: str
    feasible: bool
    explanation: str
    steps: list[str]
    conflicts: list[dict]
    alternatives: list[dict]
    bills: list[MemberBill]
    group_subtotal_paise: int
    packaging_paise: int
    delivery_paise: int
    gst_paise: int
    group_total_paise: int
    solo_comparison_paise: int
    group_saving_paise: int
    fairness_score: float


def _pref_ok(item: ItemInput, preference: str) -> bool:
    if preference == "veg":
        return item.is_veg
    if preference == "nonveg":
        return True
    return True


def _diet_ok(item: ItemInput, notes: str) -> bool:
    notes = (notes or "").lower()
    tags = (item.tags or "").lower()
    name = item.name.lower()
    if "no onion" in notes and ("onion" in tags or "onion" in name):
        return False
    if "no garlic" in notes and ("garlic" in tags or "garlic" in name):
        return False
    if "jain" in notes and ("onion" in tags or "garlic" in tags or "egg" in tags):
        return False
    return True


def _item_score(item: ItemInput, remaining: int) -> float:
    if item.price_paise <= 0 or item.price_paise > remaining:
        return -1
    density = 1.0
    if item.shareable:
        density += 0.15
    if "combo" in item.tags.lower() or "thali" in item.name.lower():
        density += 0.25
    if "value" in item.tags.lower():
        density += 0.2
    leftover_penalty = (remaining - item.price_paise) / max(remaining, 1)
    return density * 10 - leftover_penalty * 0.3


def pick_items_for_member(
    member: MemberInput,
    items: list[ItemInput],
    food_budget_paise: int,
) -> list[Assignment]:
    remaining = food_budget_paise
    chosen: list[Assignment] = []
    pool = [
        item
        for item in items
        if _pref_ok(item, member.preference) and _diet_ok(item, member.diet_notes)
    ]
    used: set[str] = set()
    while remaining > 0:
        ranked = sorted(
            (item for item in pool if item.id not in used),
            key=lambda item: _item_score(item, remaining),
            reverse=True,
        )
        if not ranked or _item_score(ranked[0], remaining) < 0:
            cheaper = [
                item
                for item in pool
                if item.id not in used and item.price_paise <= remaining
            ]
            if not cheaper:
                break
            ranked = sorted(cheaper, key=lambda item: item.price_paise)
        pick = ranked[0]
        if pick.price_paise > remaining:
            break
        chosen.append(
            Assignment(
                student_id=member.student_id,
                item_id=pick.id,
                item_name=pick.name,
                quantity=1,
                unit_price_paise=pick.price_paise,
                line_total_paise=pick.price_paise,
                is_veg=pick.is_veg,
            )
        )
        remaining -= pick.price_paise
        used.add(pick.id)
        if remaining < 4000:
            break
    return chosen


def _bills_from_assignments(
    members: list[MemberInput],
    restaurant_id: str,
    restaurant_name: str,
    restaurant_delivery: int,
    assignments: list[Assignment],
) -> OptimiserResult:
    n = len(members)
    line_count = max(len(assignments), n)
    packaging = PACKAGING_PER_LINE_PAISE * line_count
    delivery = group_delivery_paise(n, restaurant_delivery)
    packaging_shares = split_evenly(packaging, n)
    delivery_shares = split_evenly(delivery, n)

    by_student: dict[int, list[Assignment]] = {m.student_id: [] for m in members}
    for assignment in assignments:
        by_student.setdefault(assignment.student_id, []).append(assignment)

    bills: list[MemberBill] = []
    conflicts: list[dict] = []
    for index, member in enumerate(members):
        member_assignments = by_student.get(member.student_id, [])
        items_paise = sum(a.line_total_paise for a in member_assignments)
        packaging_share = packaging_shares[index]
        delivery_share = delivery_shares[index]
        gst = gst_on(items_paise + packaging_share)
        contribution = items_paise + packaging_share + delivery_share + gst
        within = contribution <= member.budget_paise or member.allow_over_budget
        leftover = member.budget_paise - contribution
        bills.append(
            MemberBill(
                student_id=member.student_id,
                name=member.name,
                budget_paise=member.budget_paise,
                items_paise=items_paise,
                packaging_paise=packaging_share,
                delivery_share_paise=delivery_share,
                gst_paise=gst,
                contribution_paise=contribution,
                leftover_paise=leftover,
                preference=member.preference,
                within_budget=within,
                assignments=member_assignments,
            )
        )
        if not member_assignments:
            conflicts.append(
                {
                    "student_id": member.student_id,
                    "name": member.name,
                    "type": "no_item",
                    "message": (
                        f"{member.name} has no item that matches preference "
                        f"'{member.preference}' within {format_inr(member.budget_paise)}."
                    ),
                }
            )
        elif contribution > member.budget_paise and not member.allow_over_budget:
            conflicts.append(
                {
                    "student_id": member.student_id,
                    "name": member.name,
                    "type": "over_budget",
                    "message": (
                        f"{member.name}'s contribution {format_inr(contribution)} exceeds "
                        f"declared budget {format_inr(member.budget_paise)}."
                    ),
                    "over_by_paise": contribution - member.budget_paise,
                }
            )

    utilizations = [
        b.contribution_paise / b.budget_paise if b.budget_paise else 1 for b in bills
    ]
    mean_u = sum(utilizations) / len(utilizations) if utilizations else 0
    variance = sum((u - mean_u) ** 2 for u in utilizations) / len(utilizations) if utilizations else 0
    coverage = sum(1 for b in bills if b.assignments) / max(len(bills), 1)
    fairness = max(0.0, min(1.0, coverage * (1 - min(variance * 4, 0.9))))

    group_subtotal = sum(b.items_paise for b in bills)
    gst_total = sum(b.gst_paise for b in bills)
    group_total = group_subtotal + packaging + delivery + gst_total
    solo = group_subtotal + packaging + restaurant_delivery * n + gst_total
    saving = max(0, solo - group_total)
    feasible = len(conflicts) == 0 and all(b.within_budget for b in bills)

    return OptimiserResult(
        restaurant_id=restaurant_id,
        restaurant_name=restaurant_name,
        feasible=feasible,
        explanation="",
        steps=[],
        conflicts=conflicts,
        alternatives=[],
        bills=bills,
        group_subtotal_paise=group_subtotal,
        packaging_paise=packaging,
        delivery_paise=delivery,
        gst_paise=gst_total,
        group_total_paise=group_total,
        solo_comparison_paise=solo,
        group_saving_paise=saving,
        fairness_score=round(fairness, 3),
    )


def _cheaper_alternatives(member: MemberInput, items: list[ItemInput], limit: int = 3) -> list[dict]:
    pool = [
        item
        for item in items
        if _pref_ok(item, member.preference) and _diet_ok(item, member.diet_notes)
    ]
    pool.sort(key=lambda item: item.price_paise)
    return [
        {
            "item_id": item.id,
            "name": item.name,
            "price_paise": item.price_paise,
            "price_inr": paise_to_inr(item.price_paise),
            "is_veg": item.is_veg,
        }
        for item in pool[:limit]
    ]


def explain(result: OptimiserResult, members: list[MemberInput]) -> OptimiserResult:
    steps = [
        "1. Split delivery and packaging evenly so no one subsidises the group silently.",
        "2. Reserve GST (5%) and delivery share from each student's budget before picking food.",
        "3. Filter dishes by vegetarian preference and diet notes.",
        "4. For each student, pick the highest-value dish that still fits the remaining budget.",
        "5. Flag a conflict instead of silently exceeding anyone's declared cap.",
        f"6. Fairness score {result.fairness_score:.2f} rewards even budget use and full coverage.",
    ]
    if result.group_saving_paise > 0:
        steps.append(
            f"7. Group delivery is {format_inr(result.delivery_paise)} vs "
            f"{format_inr(result.solo_comparison_paise - result.group_subtotal_paise - result.packaging_paise - result.gst_paise)} "
            f"if each person ordered alone — saving {format_inr(result.group_saving_paise)}."
        )
    names = ", ".join(m.name for m in members)
    if result.feasible:
        explanation = (
            f"Recommended {result.restaurant_name} for {names}. "
            f"Every contribution stays within the declared budget. "
            f"Group total {format_inr(result.group_total_paise)} "
            f"(food {format_inr(result.group_subtotal_paise)} + packaging "
            f"{format_inr(result.packaging_paise)} + delivery {format_inr(result.delivery_paise)} "
            f"+ GST {format_inr(result.gst_paise)})."
        )
    else:
        explanation = (
            f"Could not build a fully fair cart at {result.restaurant_name} without "
            f"crossing a budget cap. Conflicts are listed so the group can raise a budget, "
            f"switch restaurant, or pick a cheaper dish — never auto-charged."
        )
    result.steps = steps
    result.explanation = explanation
    return result


def optimise_restaurant(
    members: list[MemberInput],
    items: list[ItemInput],
    restaurant_id: str,
    restaurant_name: str,
    restaurant_delivery: int,
) -> OptimiserResult:
    n = max(len(members), 1)
    delivery = group_delivery_paise(n, restaurant_delivery)
    delivery_shares = split_evenly(delivery, n)
    assignments: list[Assignment] = []

    for index, member in enumerate(members):
        reserved = delivery_shares[index] + PACKAGING_PER_LINE_PAISE
        food_budget = member.budget_paise - reserved - gst_on(max(member.budget_paise - reserved, 0))
        food_budget = max(0, food_budget)
        picks = pick_items_for_member(member, items, food_budget)
        if not picks:
            cheapest = [
                item
                for item in items
                if _pref_ok(item, member.preference) and _diet_ok(item, member.diet_notes)
            ]
            cheapest.sort(key=lambda item: item.price_paise)
            if cheapest and member.allow_over_budget:
                item = cheapest[0]
                picks = [
                    Assignment(
                        student_id=member.student_id,
                        item_id=item.id,
                        item_name=item.name,
                        quantity=1,
                        unit_price_paise=item.price_paise,
                        line_total_paise=item.price_paise,
                        is_veg=item.is_veg,
                    )
                ]
        assignments.extend(picks)

    result = _bills_from_assignments(
        members, restaurant_id, restaurant_name, restaurant_delivery, assignments
    )
    for bill in result.bills:
        member = next(m for m in members if m.student_id == bill.student_id)
        if not bill.within_budget or not bill.assignments:
            result.alternatives.extend(
                [
                    {"for": member.name, **alt}
                    for alt in _cheaper_alternatives(member, items)
                ]
            )
    return explain(result, members)


def quote_existing_cart(
    members: list[MemberInput],
    assignments: list[Assignment],
    restaurant_id: str,
    restaurant_name: str,
    restaurant_delivery: int,
) -> OptimiserResult:
    result = _bills_from_assignments(
        members, restaurant_id, restaurant_name, restaurant_delivery, assignments
    )
    return explain(result, members)


def result_to_dict(result: OptimiserResult) -> dict:
    payload = asdict(result)
    payload["group_total_inr"] = paise_to_inr(result.group_total_paise)
    payload["group_subtotal_inr"] = paise_to_inr(result.group_subtotal_paise)
    payload["delivery_inr"] = paise_to_inr(result.delivery_paise)
    payload["packaging_inr"] = paise_to_inr(result.packaging_paise)
    payload["gst_inr"] = paise_to_inr(result.gst_paise)
    payload["group_saving_inr"] = paise_to_inr(result.group_saving_paise)
    for bill in payload["bills"]:
        bill["budget_inr"] = paise_to_inr(bill["budget_paise"])
        bill["contribution_inr"] = paise_to_inr(bill["contribution_paise"])
        bill["leftover_inr"] = paise_to_inr(bill["leftover_paise"])
        bill["items_inr"] = paise_to_inr(bill["items_paise"])
        bill["delivery_share_inr"] = paise_to_inr(bill["delivery_share_paise"])
        bill["gst_inr"] = paise_to_inr(bill["gst_paise"])
        bill["packaging_inr"] = paise_to_inr(bill["packaging_paise"])
        for assignment in bill["assignments"]:
            assignment["unit_price_inr"] = paise_to_inr(assignment["unit_price_paise"])
            assignment["line_total_inr"] = paise_to_inr(assignment["line_total_paise"])
    return payload
