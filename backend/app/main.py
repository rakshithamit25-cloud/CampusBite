from __future__ import annotations

import json
import secrets
import string
from contextlib import asynccontextmanager
from datetime import datetime, timedelta, timezone
from typing import Annotated

from fastapi import Depends, FastAPI, HTTPException, Query
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session, joinedload

from .assistant import fallback_chat, suggest_for_prompt
from .config import settings
from .database import Base, engine, get_db
from .mcp_client import authorize_url, call_food_tool, exchange_code, mcp_status, pkce_pair
from .models import (
    CartItem,
    GroupMember,
    GroupOrder,
    MenuItem,
    OrderEvent,
    Restaurant,
    Student,
    SurveyResponse,
)
from .money import inr_to_paise, paise_to_inr
from .optimizer import Assignment, ItemInput, MemberInput, optimise_restaurant, quote_existing_cart, result_to_dict
from .seed import seed_catalog
from .serialize import group_out, item_out, restaurant_out, student_out

Base.metadata.create_all(bind=engine)

@asynccontextmanager
async def lifespan(_app: FastAPI):
    db = next(get_db())
    try:
        seed_catalog(db)
    finally:
        db.close()
    yield


app = FastAPI(title="CampusBite API", version="1.0.0", lifespan=lifespan)
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origin_list or ["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

Db = Annotated[Session, Depends(get_db)]
_pkce_store: dict[str, str] = {}


class SessionIn(BaseModel):
    name: str = Field(min_length=2, max_length=80)
    hostel: str = Field(default="", max_length=120)


class GroupCreateIn(BaseModel):
    hostel_name: str = Field(min_length=2, max_length=120)
    group_name: str = Field(min_length=2, max_length=120)
    budget_inr: float = Field(gt=0, le=5000)
    preference: str = Field(default="any")
    diet_notes: str = Field(default="", max_length=200)


class JoinIn(BaseModel):
    room_code: str = Field(min_length=4, max_length=8)
    budget_inr: float = Field(gt=0, le=5000)
    preference: str = Field(default="any")
    diet_notes: str = Field(default="", max_length=200)


class MemberPatch(BaseModel):
    budget_inr: float | None = Field(default=None, gt=0, le=5000)
    preference: str | None = None
    diet_notes: str | None = Field(default=None, max_length=200)
    confirmed: bool | None = None
    allow_over_budget: bool | None = None


class CartAddIn(BaseModel):
    menu_item_id: str
    quantity: int = Field(default=1, ge=1, le=10)
    allow_over_budget: bool = False


class CartQtyIn(BaseModel):
    quantity: int = Field(ge=0, le=10)
    allow_over_budget: bool = False


class AssistantIn(BaseModel):
    message: str = Field(min_length=1, max_length=1000)
    room_code: str | None = None


class SurveyIn(BaseModel):
    campus: str = ""
    frequency: str = ""
    avg_budget_inr: int = 0
    group_habit: str = ""
    coordination_pain: str = ""
    budget_preference: str = ""
    interest: str = ""
    notes: str = ""


class PlaceIn(BaseModel):
    confirm: bool = False
    note_to_restaurant: str = ""


def _code() -> str:
    alphabet = string.ascii_uppercase + string.digits
    return "".join(secrets.choice(alphabet) for _ in range(6))


def _require_student(db: Session, student_id: int) -> Student:
    student = db.get(Student, student_id)
    if not student:
        raise HTTPException(401, "Unknown student session. Create a profile first.")
    return student


def _group_by_code(db: Session, code: str) -> GroupOrder:
    group = (
        db.query(GroupOrder)
        .options(
            joinedload(GroupOrder.members).joinedload(GroupMember.student),
            joinedload(GroupOrder.cart_items).joinedload(CartItem.menu_item),
        )
        .filter(GroupOrder.room_code == code.upper())
        .first()
    )
    if not group:
        raise HTTPException(404, "No group found for that room code.")
    return group


def _member(group: GroupOrder, student_id: int) -> GroupMember:
    member = next((m for m in group.members if m.student_id == student_id), None)
    if not member:
        raise HTTPException(403, "Join this group before taking that action.")
    return member


def _members_in(group: GroupOrder) -> list[MemberInput]:
    return [
        MemberInput(
            student_id=m.student_id,
            name=m.student.name,
            budget_paise=m.budget_paise,
            preference=m.preference,
            diet_notes=m.diet_notes,
            allow_over_budget=m.allow_over_budget,
        )
        for m in group.members
    ]


def _quote_group(db: Session, group: GroupOrder):
    if not group.members:
        return None
    restaurant = db.get(Restaurant, group.restaurant_id) if group.restaurant_id else None
    lines = (
        db.query(CartItem)
        .options(joinedload(CartItem.menu_item))
        .filter(CartItem.group_id == group.id)
        .all()
    )
    assignments = [
        Assignment(
            student_id=line.student_id,
            item_id=line.menu_item_id,
            item_name=line.menu_item.name,
            quantity=line.quantity,
            unit_price_paise=line.menu_item.price_paise,
            line_total_paise=line.menu_item.price_paise * line.quantity,
            is_veg=line.menu_item.is_veg,
        )
        for line in lines
    ]
    if restaurant:
        result = quote_existing_cart(
            _members_in(group),
            assignments,
            restaurant.id,
            restaurant.name,
            restaurant.delivery_paise,
        )
    else:
        result = quote_existing_cart(
            _members_in(group),
            assignments,
            "",
            "No restaurant selected",
            4000,
        )
    return result_to_dict(result)





@app.get("/api/health")
def health():
    return {"ok": True, "service": "campusbite", "mcp": mcp_status()}


@app.get("/api/mcp/status")
def get_mcp_status():
    return mcp_status()


@app.get("/api/mcp/oauth/start")
def mcp_oauth_start():
    pair = pkce_pair()
    state = secrets.token_urlsafe(16)
    _pkce_store[state] = pair["code_verifier"]
    return {
        "authorize_url": authorize_url(pair["code_challenge"], state),
        "state": state,
        "note": (
            "Redirect URIs must be allowlisted by Swiggy (builders@swiggy.in). "
            "Local http://localhost is permitted for development."
        ),
    }


@app.get("/api/mcp/oauth/callback")
async def mcp_oauth_callback(code: str = "", state: str = ""):
    verifier = _pkce_store.get(state)
    if not code or not verifier:
        raise HTTPException(
            400,
            "Missing authorization code or PKCE verifier. Restart /api/mcp/oauth/start.",
        )
    result = await exchange_code(code, verifier)
    if not result["ok"]:
        raise HTTPException(
            401,
            f"Swiggy token exchange failed ({result['status']}). No live session created.",
        )
    return {
        "ok": True,
        "message": "Token received. Store access_token in SWIGGY_MCP_ACCESS_TOKEN; it is not written to disk by this API.",
        "expires_in": result["body"].get("expires_in") if isinstance(result["body"], dict) else None,
        "token_type": result["body"].get("token_type") if isinstance(result["body"], dict) else None,
    }


@app.post("/api/session")
def create_session(payload: SessionIn, db: Db):
    student = Student(name=payload.name.strip(), hostel=payload.hostel.strip())
    db.add(student)
    db.commit()
    db.refresh(student)
    return student_out(student)


@app.get("/api/students/{student_id}")
def get_student(student_id: int, db: Db):
    return student_out(_require_student(db, student_id))


@app.get("/api/groups")
def list_groups(db: Db, student_id: int = Query(...)):
    _require_student(db, student_id)
    groups = (
        db.query(GroupOrder)
        .join(GroupMember)
        .options(joinedload(GroupOrder.members).joinedload(GroupMember.student))
        .filter(GroupMember.student_id == student_id)
        .order_by(GroupOrder.created_at.desc())
        .all()
    )
    return [group_out(g) for g in groups]


@app.post("/api/groups")
def create_group(payload: GroupCreateIn, db: Db, student_id: int = Query(...)):
    student = _require_student(db, student_id)
    if payload.preference not in {"veg", "nonveg", "any"}:
        raise HTTPException(400, "preference must be veg, nonveg or any")
    room = _code()
    while db.query(GroupOrder).filter_by(room_code=room).first():
        room = _code()
    group = GroupOrder(
        room_code=room,
        hostel_name=payload.hostel_name.strip(),
        group_name=payload.group_name.strip(),
        host_student_id=student.id,
        mcp_mode=mcp_status()["mode"],
    )
    db.add(group)
    db.flush()
    db.add(
        GroupMember(
            group_id=group.id,
            student_id=student.id,
            budget_paise=inr_to_paise(payload.budget_inr),
            preference=payload.preference,
            diet_notes=payload.diet_notes.strip(),
        )
    )
    db.commit()
    return group_out(_group_by_code(db, room), include_cart=True)


@app.post("/api/groups/join")
def join_group(payload: JoinIn, db: Db, student_id: int = Query(...)):
    student = _require_student(db, student_id)
    if payload.preference not in {"veg", "nonveg", "any"}:
        raise HTTPException(400, "preference must be veg, nonveg or any")
    group = _group_by_code(db, payload.room_code)
    if group.status not in {"open", "optimising"}:
        raise HTTPException(409, "This group is no longer accepting members.")
    existing = next((m for m in group.members if m.student_id == student.id), None)
    if existing:
        return group_out(group, include_cart=True)
    db.add(
        GroupMember(
            group_id=group.id,
            student_id=student.id,
            budget_paise=inr_to_paise(payload.budget_inr),
            preference=payload.preference,
            diet_notes=payload.diet_notes.strip(),
        )
    )
    for member in group.members:
        member.confirmed = False
    db.commit()
    return group_out(_group_by_code(db, group.room_code), include_cart=True)


@app.get("/api/groups/{code}")
def get_group(code: str, db: Db, student_id: int = Query(...)):
    _require_student(db, student_id)
    group = _group_by_code(db, code)
    _member(group, student_id)
    quote = _quote_group(db, group)
    restaurant = db.get(Restaurant, group.restaurant_id) if group.restaurant_id else None
    return {
        **group_out(group, include_cart=True),
        "restaurant": restaurant_out(restaurant) if restaurant else None,
        "quote": quote,
        "mcp": mcp_status(),
        "events": [
            {
                "id": e.id,
                "label": e.label,
                "detail": e.detail,
                "simulated": e.simulated,
                "created_at": e.created_at.isoformat(),
            }
            for e in sorted(group.events, key=lambda x: x.created_at)
        ],
    }


@app.patch("/api/groups/{code}/me")
def patch_me(code: str, payload: MemberPatch, db: Db, student_id: int = Query(...)):
    _require_student(db, student_id)
    group = _group_by_code(db, code)
    member = _member(group, student_id)
    if payload.budget_inr is not None:
        member.budget_paise = inr_to_paise(payload.budget_inr)
        member.confirmed = False
    if payload.preference is not None:
        if payload.preference not in {"veg", "nonveg", "any"}:
            raise HTTPException(400, "preference must be veg, nonveg or any")
        member.preference = payload.preference
        member.confirmed = False
    if payload.diet_notes is not None:
        member.diet_notes = payload.diet_notes
    if payload.allow_over_budget is not None:
        member.allow_over_budget = payload.allow_over_budget
    if payload.confirmed is not None:
        member.confirmed = payload.confirmed
        if payload.confirmed:
            quote = _quote_group(db, group)
            if quote:
                bill = next((b for b in quote["bills"] if b["student_id"] == student_id), None)
                if bill and not bill["within_budget"] and not member.allow_over_budget:
                    member.confirmed = False
                    raise HTTPException(
                        409,
                        "Your contribution exceeds your budget. Raise the cap or pick cheaper items first.",
                    )
    db.commit()
    return group_out(_group_by_code(db, code), include_cart=True)


@app.get("/api/restaurants")
def list_restaurants(
    db: Db,
    q: str = "",
    veg_only: bool = False,
    cuisine: str = "",
):
    rows = db.query(Restaurant).filter(Restaurant.availability == "OPEN")
    if veg_only:
        rows = rows.filter(Restaurant.veg_only.is_(True))
    restaurants = rows.all()
    needle = q.strip().lower()
    cuisine_n = cuisine.strip().lower()
    results = []
    for restaurant in restaurants:
        blob = f"{restaurant.name} {restaurant.cuisine}".lower()
        if needle and needle not in blob:
            continue
        if cuisine_n and cuisine_n not in restaurant.cuisine.lower():
            continue
        results.append(restaurant_out(restaurant))
    return {
        "mode": mcp_status()["mode"],
        "simulated": not mcp_status()["live_enabled"],
        "label": "CampusBite sample catalog" if not mcp_status()["live_enabled"] else "Live MCP + catalog",
        "restaurants": results,
        "mcp_tool": "search_restaurants",
    }


@app.get("/api/restaurants/{restaurant_id}")
def get_restaurant(restaurant_id: str, db: Db, q: str = "", veg_only: bool = False):
    restaurant = db.get(Restaurant, restaurant_id)
    if not restaurant:
        raise HTTPException(404, "Restaurant not found")
    items = restaurant.items
    needle = q.strip().lower()
    filtered = []
    for item in items:
        if veg_only and not item.is_veg:
            continue
        blob = f"{item.name} {item.description} {item.category} {item.tags}".lower()
        if needle and needle not in blob:
            continue
        filtered.append(item_out(item))
    return {
        **restaurant_out(restaurant),
        "items": filtered,
        "mcp_tools": ["get_restaurant_menu", "search_menu"],
    }


@app.post("/api/groups/{code}/restaurant/{restaurant_id}")
def select_restaurant(code: str, restaurant_id: str, db: Db, student_id: int = Query(...)):
    _require_student(db, student_id)
    group = _group_by_code(db, code)
    _member(group, student_id)
    restaurant = db.get(Restaurant, restaurant_id)
    if not restaurant:
        raise HTTPException(404, "Restaurant not found")
    if restaurant.availability != "OPEN":
        raise HTTPException(409, "That restaurant is not OPEN.")
    if group.restaurant_id and group.restaurant_id != restaurant_id and group.cart_items:
        for line in list(group.cart_items):
            db.delete(line)
    group.restaurant_id = restaurant_id
    for member in group.members:
        member.confirmed = False
    db.commit()
    return group_out(_group_by_code(db, code), include_cart=True)


@app.post("/api/groups/{code}/cart")
def add_cart(code: str, payload: CartAddIn, db: Db, student_id: int = Query(...)):
    _require_student(db, student_id)
    group = _group_by_code(db, code)
    member = _member(group, student_id)
    item = db.get(MenuItem, payload.menu_item_id)
    if not item:
        raise HTTPException(404, "Menu item not found")
    if not group.restaurant_id:
        group.restaurant_id = item.restaurant_id
    if item.restaurant_id != group.restaurant_id:
        raise HTTPException(
            409,
            "Swiggy carts are one restaurant at a time. Clear the cart or keep the current kitchen.",
        )
    if member.preference == "veg" and not item.is_veg:
        raise HTTPException(409, "This item is non-veg and your preference is vegetarian.")
    existing = next(
        (line for line in group.cart_items if line.student_id == student_id and line.menu_item_id == item.id),
        None,
    )
    previous_qty = existing.quantity if existing else None
    if existing:
        existing.quantity += payload.quantity
    else:
        existing = CartItem(
            group_id=group.id,
            student_id=student_id,
            menu_item_id=item.id,
            quantity=payload.quantity,
        )
        db.add(existing)
    member.confirmed = False
    db.flush()
    db.expire_all()
    group = _group_by_code(db, code)
    quote = _quote_group(db, group)
    bill = next((b for b in quote["bills"] if b["student_id"] == student_id), None) if quote else None
    if bill and not bill["within_budget"] and not payload.allow_over_budget and not member.allow_over_budget:
        if previous_qty is None:
            db.delete(existing)
        else:
            existing.quantity = previous_qty
        db.commit()
        raise HTTPException(
            409,
            {
                "code": "BUDGET_EXCEEDED",
                "message": (
                    f"Adding this would take your contribution to ₹{bill['contribution_inr']:.2f} "
                    f"against a ₹{bill['budget_inr']:.2f} cap. Confirm to allow over-budget, or pick a cheaper item."
                ),
                "quote": quote,
            },
        )
    db.commit()
    group = _group_by_code(db, code)
    return {"group": group_out(group, include_cart=True), "quote": _quote_group(db, group)}


@app.patch("/api/groups/{code}/cart/{line_id}")
def patch_cart(code: str, line_id: int, payload: CartQtyIn, db: Db, student_id: int = Query(...)):
    _require_student(db, student_id)
    group = _group_by_code(db, code)
    _member(group, student_id)
    line = db.get(CartItem, line_id)
    if not line or line.group_id != group.id:
        raise HTTPException(404, "Cart line not found")
    if line.student_id != student_id:
        raise HTTPException(403, "You can only change your own items.")
    if payload.quantity == 0:
        db.delete(line)
    else:
        line.quantity = payload.quantity
    db.flush()
    db.expire_all()
    group = _group_by_code(db, code)
    quote = _quote_group(db, group)
    bill = next((b for b in quote["bills"] if b["student_id"] == student_id), None) if quote else None
    member = _member(group, student_id)
    member.confirmed = False
    if bill and not bill["within_budget"] and not payload.allow_over_budget and not member.allow_over_budget:
        db.rollback()
        raise HTTPException(409, {"code": "BUDGET_EXCEEDED", "message": "Quantity would exceed your budget.", "quote": quote})
    db.commit()
    group = _group_by_code(db, code)
    return {"group": group_out(group, include_cart=True), "quote": _quote_group(db, group)}


@app.delete("/api/groups/{code}/cart/{line_id}")
def delete_cart(code: str, line_id: int, db: Db, student_id: int = Query(...)):
    return patch_cart(code, line_id, CartQtyIn(quantity=0), db, student_id)


@app.post("/api/groups/{code}/optimize")
def optimize_group(code: str, db: Db, student_id: int = Query(...), apply: bool = False):
    _require_student(db, student_id)
    group = _group_by_code(db, code)
    _member(group, student_id)
    restaurants = db.query(Restaurant).filter(Restaurant.availability == "OPEN").all()
    if group.restaurant_id:
        restaurants = sorted(restaurants, key=lambda r: r.id != group.restaurant_id)
    plans = []
    members = _members_in(group)
    if not members:
        raise HTTPException(400, "No members in group")
    for restaurant in restaurants:
        items = [
            ItemInput(
                id=item.id,
                name=item.name,
                price_paise=item.price_paise,
                is_veg=item.is_veg,
                category=item.category,
                shareable=item.shareable,
                tags=item.tags,
            )
            for item in restaurant.items
        ]
        plans.append(
            optimise_restaurant(members, items, restaurant.id, restaurant.name, restaurant.delivery_paise)
        )
    plans.sort(key=lambda r: (not r.feasible, -r.fairness_score, r.group_total_paise))
    best = plans[0]
    payload = {
        "best": result_to_dict(best),
        "alternatives": [result_to_dict(p) for p in plans[1:4]],
        "applied": False,
        "mcp_mode": mcp_status()["mode"],
    }
    group.last_optimiser_json = json.dumps(payload["best"])
    group.status = "optimising"
    if apply:
        for line in list(group.cart_items):
            db.delete(line)
        group.restaurant_id = best.restaurant_id
        for bill in best.bills:
            for assignment in bill.assignments:
                db.add(
                    CartItem(
                        group_id=group.id,
                        student_id=bill.student_id,
                        menu_item_id=assignment.item_id,
                        quantity=assignment.quantity,
                    )
                )
        for member in group.members:
            member.confirmed = False
        payload["applied"] = True
        group.status = "open"
    db.commit()
    payload["group"] = group_out(_group_by_code(db, code), include_cart=True)
    payload["quote"] = _quote_group(db, _group_by_code(db, code))
    return payload


@app.get("/api/groups/{code}/coupons")
async def discover_coupons(code: str, db: Db, student_id: int = Query(...)):
    _require_student(db, student_id)
    group = _group_by_code(db, code)
    _member(group, student_id)
    status = mcp_status()
    if status["live_enabled"]:
        mcp_result = await call_food_tool("fetch_food_coupons", {})
        if not mcp_result.get("ok"):
            raise HTTPException(
                502,
                mcp_result.get("error") or "Live Swiggy fetch_food_coupons failed.",
            )
        return {
            "simulated": False,
            "mcp_tool": "fetch_food_coupons",
            "coupons": mcp_result.get("rpc", {}),
        }
    quote = _quote_group(db, group)
    subtotal_inr = quote["group_subtotal_inr"] if quote else 0
    return {
        "simulated": True,
        "mcp_tool": "fetch_food_coupons",
        "note": "Simulated sample coupons for prototype demo — not live Swiggy offers.",
        "coupons": [
            {
                "code": "CAMPUS50",
                "title": "₹50 off on group orders above ₹399 (Simulated)",
                "min_order_inr": 399,
                "eligible": subtotal_inr >= 399,
                "simulated": True,
            },
            {
                "code": "HOSTELFREE",
                "title": "Free delivery above ₹249 for hostel groups (Simulated)",
                "min_order_inr": 249,
                "eligible": subtotal_inr >= 249,
                "simulated": True,
            },
        ],
    }


@app.post("/api/groups/{code}/place")
async def place_group(code: str, payload: PlaceIn, db: Db, student_id: int = Query(...)):
    _require_student(db, student_id)
    group = _group_by_code(db, code)
    _member(group, student_id)
    if not payload.confirm:
        raise HTTPException(400, "Set confirm=true after every member has reviewed the summary.")
    if not group.cart_items:
        raise HTTPException(400, "Cart is empty.")
    if not all(m.confirmed for m in group.members):
        pending = [m.student.name for m in group.members if not m.confirmed]
        raise HTTPException(409, f"Waiting for confirmation from: {', '.join(pending)}")
    quote = _quote_group(db, group)
    over = [b for b in quote["bills"] if not b["within_budget"]]
    if over:
        names = ", ".join(b["name"] for b in over)
        raise HTTPException(409, f"Budget conflict still open for {names}.")

    status = mcp_status()
    if status["live_enabled"]:
        mcp_result = await call_food_tool(
            "place_food_order",
            {"noteToRestaurant": payload.note_to_restaurant} if payload.note_to_restaurant else {},
        )
        if not mcp_result.get("ok"):
            raise HTTPException(
                502,
                mcp_result.get("error")
                or "Live Swiggy place_food_order failed. CampusBite did not invent a successful order.",
            )
        group.status = "placed_live"
        group.mcp_mode = "live"
        db.add(OrderEvent(group_id=group.id, label="Placed via Swiggy Food MCP", detail=str(mcp_result)[:500], simulated=False))
        db.commit()
        return {"ok": True, "simulated": False, "mcp": mcp_result, "quote": quote}

    order_id = f"SIM-{group.room_code}-{secrets.token_hex(3).upper()}"
    group.status = "placed_simulated"
    group.simulated_order_id = order_id
    group.mcp_mode = "simulated"
    now = datetime.now(timezone.utc).replace(tzinfo=None)
    events = [
        ("Group locked", "All members confirmed contributions. This is a simulated Swiggy-style journey."),
        ("Kitchen accepted (simulated)", "Sample restaurant marked the group cart as accepted. Not a real Swiggy order."),
        ("Preparing (simulated)", "Food is being prepared in the demo timeline."),
        ("Out for delivery (simulated)", "A demo rider is assigned. No live logistics."),
        ("Delivered to hostel gate (simulated)", "Prototype complete. Do not treat this as a Swiggy transaction."),
    ]
    for offset, (label, detail) in enumerate(events):
        db.add(
            OrderEvent(
                group_id=group.id,
                label=label,
                detail=detail,
                simulated=True,
                created_at=now + timedelta(minutes=offset * 8),
            )
        )
    db.commit()
    return {
        "ok": True,
        "simulated": True,
        "order_id": order_id,
        "warning": "SIMULATED ORDER — not placed on Swiggy. Live placement requires Food MCP OAuth.",
        "quote": quote,
        "mcp_tools_mapped": ["get_food_cart", "place_food_order", "track_food_order"],
    }


@app.get("/api/groups/{code}/track")
async def track_group(code: str, db: Db, student_id: int = Query(...)):
    _require_student(db, student_id)
    group = _group_by_code(db, code)
    _member(group, student_id)
    live = None
    if mcp_status()["live_enabled"] and group.mcp_mode == "live":
        live = await call_food_tool("track_food_order", {})
    now = datetime.now(timezone.utc).replace(tzinfo=None)
    timeline = []
    for event in sorted(group.events, key=lambda e: e.created_at):
        timeline.append(
            {
                "label": event.label,
                "detail": event.detail,
                "simulated": event.simulated,
                "at": event.created_at.isoformat(),
                "reached": event.created_at <= now,
            }
        )
    return {
        "status": group.status,
        "simulated_order_id": group.simulated_order_id,
        "simulated": group.mcp_mode != "live",
        "timeline": timeline,
        "live_mcp": live,
    }


@app.post("/api/assistant")
def assistant(payload: AssistantIn, db: Db, student_id: int | None = Query(default=None)):
    restaurants = db.query(Restaurant).all()
    menus = {r.id: [item_out(i) for i in r.items] for r in restaurants}
    rest_dicts = [restaurant_out(r) for r in restaurants]
    suggestion = suggest_for_prompt(payload.message, rest_dicts, menus)
    group_context = None
    if payload.room_code and student_id:
        try:
            group = _group_by_code(db, payload.room_code)
            group_context = _quote_group(db, group)
        except HTTPException:
            group_context = None
    extra = fallback_chat(payload.message, group_context)
    return {
        "reply": suggestion["reply"],
        "follow_up": extra,
        "intent": suggestion["intent"],
        "plan": suggestion["plan"],
        "simulated": True,
        "mcp": mcp_status(),
    }


@app.post("/api/survey")
def submit_survey(payload: SurveyIn, db: Db):
    row = SurveyResponse(**payload.model_dump())
    db.add(row)
    db.commit()
    db.refresh(row)
    return {"ok": True, "id": row.id, "message": "Response stored. Research dashboards stay empty until you analyse real campus data."}


@app.get("/api/survey")
def survey_meta(db: Db):
    count = db.query(SurveyResponse).count()
    return {
        "response_count": count,
        "findings_status": "placeholder",
        "note": "Do not present fabricated insights. Fill this after campus fieldwork.",
    }
