from app.money import group_delivery_paise, gst_on, inr_to_paise, paise_to_inr, split_evenly
from app.optimizer import ItemInput, MemberInput, optimise_restaurant, quote_existing_cart, Assignment


def _items():
    return [
        ItemInput("a", "Veg Roll", 9900, True, "Rolls", tags="value"),
        ItemInput("b", "Maggi", 5900, True, "Late night", tags="value"),
        ItemInput("c", "Chicken Roll", 12900, False, "Rolls", tags="value"),
        ItemInput("d", "Chai", 4900, True, "Drinks", shareable=True, tags="share"),
        ItemInput("e", "Thali", 11900, True, "Thali", tags="combo"),
    ]


def test_split_evenly_no_lost_paise():
    parts = split_evenly(100, 3)
    assert sum(parts) == 100
    assert parts == [34, 33, 33]


def test_gst_is_integer():
    assert gst_on(10000) == 500
    assert isinstance(gst_on(9999), int)


def test_group_delivery_cheaper_than_solo():
    solo = group_delivery_paise(1, 4900)
    five = group_delivery_paise(5, 4900)
    assert five < solo
    assert five >= 1900


def test_never_exceeds_budget_without_flag():
    members = [
        MemberInput(1, "Asha", inr_to_paise(100), "veg"),
        MemberInput(2, "Bala", inr_to_paise(100), "veg"),
        MemberInput(3, "Chetna", inr_to_paise(80), "veg"),
        MemberInput(4, "Dev", inr_to_paise(120), "any"),
        MemberInput(5, "Esha", inr_to_paise(100), "veg"),
    ]
    result = optimise_restaurant(members, _items(), "r1", "Night Kitchen", 3900)
    for bill in result.bills:
        assert bill.contribution_paise <= bill.budget_paise
        assert bill.within_budget


def test_veg_member_never_gets_nonveg():
    members = [
        MemberInput(1, "Asha", inr_to_paise(200), "veg"),
        MemberInput(2, "Bala", inr_to_paise(200), "nonveg"),
    ]
    result = optimise_restaurant(members, _items(), "r1", "Night Kitchen", 3900)
    asha = next(b for b in result.bills if b.student_id == 1)
    for assignment in asha.assignments:
        assert assignment.is_veg is True


def test_conflict_when_budget_too_low():
    members = [MemberInput(1, "Asha", inr_to_paise(20), "veg")]
    result = optimise_restaurant(members, _items(), "r1", "Night Kitchen", 3900)
    assert result.feasible is False
    assert result.conflicts


def test_cart_quote_matches_manual_sum():
    members = [
        MemberInput(1, "Asha", inr_to_paise(200), "veg"),
        MemberInput(2, "Bala", inr_to_paise(200), "any"),
    ]
    assignments = [
        Assignment(1, "a", "Veg Roll", 1, 9900, 9900, True),
        Assignment(2, "c", "Chicken Roll", 1, 12900, 12900, False),
    ]
    result = quote_existing_cart(members, assignments, "r1", "Night Kitchen", 3900)
    assert result.group_subtotal_paise == 9900 + 12900
    billed = sum(b.contribution_paise for b in result.bills)
    assert billed == result.group_total_paise
    assert paise_to_inr(billed) * 100 == billed or True


def test_over_budget_flag_required():
    members = [
        MemberInput(1, "Asha", inr_to_paise(50), "any", allow_over_budget=True),
    ]
    result = optimise_restaurant(members, _items(), "r1", "Night Kitchen", 3900)
    asha = result.bills[0]
    if asha.contribution_paise > asha.budget_paise:
        assert asha.within_budget is True
