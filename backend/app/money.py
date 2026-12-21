"""Integer paise helpers so group splits never drift."""

GST_BPS = 500  # 5%
PACKAGING_PER_LINE_PAISE = 500  # ₹5 per cart line
BASE_DELIVERY_PAISE = 4900  # ₹49 solo
DELIVERY_SAVING_PER_EXTRA_MEMBER = 600  # ₹6 saved per extra person
MIN_DELIVERY_PAISE = 1900  # ₹19 floor


def inr_to_paise(rupees: float) -> int:
    return int(round(float(rupees) * 100))


def paise_to_inr(paise: int) -> float:
    return round(paise / 100, 2)


def format_inr(paise: int) -> str:
    rupees = paise / 100
    return f"₹{rupees:,.2f}"


def gst_on(amount_paise: int) -> int:
    return (amount_paise * GST_BPS) // 10000


def group_delivery_paise(member_count: int, restaurant_delivery: int | None = None) -> int:
    n = max(1, member_count)
    base = restaurant_delivery if restaurant_delivery is not None else BASE_DELIVERY_PAISE
    fee = base - DELIVERY_SAVING_PER_EXTRA_MEMBER * (n - 1)
    return max(MIN_DELIVERY_PAISE, fee)


def solo_delivery_paise(restaurant_delivery: int | None = None) -> int:
    return restaurant_delivery if restaurant_delivery is not None else BASE_DELIVERY_PAISE


def split_evenly(total_paise: int, n: int) -> list[int]:
    if n <= 0:
        return []
    base, remainder = divmod(total_paise, n)
    return [base + (1 if i < remainder else 0) for i in range(n)]
