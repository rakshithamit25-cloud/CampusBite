from .money import paise_to_inr
from .models import CartItem, GroupMember, GroupOrder, MenuItem, Restaurant, Student


def student_out(student: Student) -> dict:
    return {"id": student.id, "name": student.name, "hostel": student.hostel}


def restaurant_out(restaurant: Restaurant) -> dict:
    return {
        "id": restaurant.id,
        "name": restaurant.name,
        "cuisine": restaurant.cuisine,
        "rating": restaurant.rating / 10,
        "eta_mins": restaurant.eta_mins,
        "distance_km": restaurant.distance_km_x10 / 10,
        "veg_only": restaurant.veg_only,
        "image_url": restaurant.image_url,
        "source": restaurant.source,
        "availability": restaurant.availability,
        "delivery_paise": restaurant.delivery_paise,
        "delivery_inr": paise_to_inr(restaurant.delivery_paise),
        "simulated": restaurant.source == "simulated",
    }


def item_out(item: MenuItem) -> dict:
    return {
        "id": item.id,
        "restaurant_id": item.restaurant_id,
        "name": item.name,
        "description": item.description,
        "category": item.category,
        "price_paise": item.price_paise,
        "price_inr": paise_to_inr(item.price_paise),
        "is_veg": item.is_veg,
        "shareable": item.shareable,
        "spice": item.spice,
        "tags": item.tags,
    }


def member_out(member: GroupMember) -> dict:
    return {
        "id": member.id,
        "student_id": member.student_id,
        "name": member.student.name,
        "hostel": member.student.hostel,
        "budget_paise": member.budget_paise,
        "budget_inr": paise_to_inr(member.budget_paise),
        "preference": member.preference,
        "diet_notes": member.diet_notes,
        "confirmed": member.confirmed,
        "allow_over_budget": member.allow_over_budget,
    }


def group_out(group: GroupOrder, include_cart: bool = False) -> dict:
    payload = {
        "id": group.id,
        "room_code": group.room_code,
        "hostel_name": group.hostel_name,
        "group_name": group.group_name,
        "host_student_id": group.host_student_id,
        "restaurant_id": group.restaurant_id,
        "status": group.status,
        "notes": group.notes,
        "mcp_mode": group.mcp_mode,
        "simulated_order_id": group.simulated_order_id,
        "created_at": group.created_at.isoformat(),
        "members": [member_out(m) for m in group.members],
        "member_count": len(group.members),
        "all_confirmed": bool(group.members) and all(m.confirmed for m in group.members),
    }
    if include_cart:
        payload["cart"] = [cart_line_out(line) for line in group.cart_items]
    return payload


def cart_line_out(line: CartItem) -> dict:
    item = line.menu_item
    line_total = item.price_paise * line.quantity
    share = line_total // max(line.split_count, 1)
    return {
        "id": line.id,
        "student_id": line.student_id,
        "menu_item_id": line.menu_item_id,
        "name": item.name,
        "is_veg": item.is_veg,
        "quantity": line.quantity,
        "split_count": line.split_count,
        "unit_price_paise": item.price_paise,
        "unit_price_inr": paise_to_inr(item.price_paise),
        "line_total_paise": line_total,
        "line_total_inr": paise_to_inr(line_total),
        "share_paise": share,
        "share_inr": paise_to_inr(share),
        "restaurant_id": item.restaurant_id,
    }
