from datetime import datetime

from sqlalchemy import Boolean, DateTime, ForeignKey, Integer, String, Text, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column, relationship

from .database import Base


class Student(Base):
    __tablename__ = "students"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    name: Mapped[str] = mapped_column(String(80))
    hostel: Mapped[str] = mapped_column(String(120), default="")
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)

    memberships = relationship("GroupMember", back_populates="student")


class GroupOrder(Base):
    __tablename__ = "group_orders"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    room_code: Mapped[str] = mapped_column(String(8), unique=True, index=True)
    hostel_name: Mapped[str] = mapped_column(String(120))
    group_name: Mapped[str] = mapped_column(String(120))
    host_student_id: Mapped[int] = mapped_column(ForeignKey("students.id"))
    restaurant_id: Mapped[str] = mapped_column(String(64), default="")
    status: Mapped[str] = mapped_column(String(32), default="open")
    notes: Mapped[str] = mapped_column(Text, default="")
    last_optimiser_json: Mapped[str] = mapped_column(Text, default="")
    mcp_mode: Mapped[str] = mapped_column(String(24), default="simulated")
    simulated_order_id: Mapped[str] = mapped_column(String(64), default="")
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)

    members = relationship("GroupMember", back_populates="group", cascade="all, delete-orphan")
    cart_items = relationship("CartItem", back_populates="group", cascade="all, delete-orphan")
    events = relationship("OrderEvent", back_populates="group", cascade="all, delete-orphan")


class GroupMember(Base):
    __tablename__ = "group_members"
    __table_args__ = (UniqueConstraint("group_id", "student_id", name="uq_member"),)

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    group_id: Mapped[int] = mapped_column(ForeignKey("group_orders.id"))
    student_id: Mapped[int] = mapped_column(ForeignKey("students.id"))
    budget_paise: Mapped[int] = mapped_column(Integer, default=15000)
    preference: Mapped[str] = mapped_column(String(16), default="any")  # veg | nonveg | any
    diet_notes: Mapped[str] = mapped_column(String(200), default="")
    confirmed: Mapped[bool] = mapped_column(Boolean, default=False)
    allow_over_budget: Mapped[bool] = mapped_column(Boolean, default=False)
    joined_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)

    group = relationship("GroupOrder", back_populates="members")
    student = relationship("Student", back_populates="memberships")


class Restaurant(Base):
    __tablename__ = "restaurants"

    id: Mapped[str] = mapped_column(String(64), primary_key=True)
    name: Mapped[str] = mapped_column(String(160))
    cuisine: Mapped[str] = mapped_column(String(120))
    rating: Mapped[int] = mapped_column(Integer, default=43)  # 4.3 * 10
    eta_mins: Mapped[int] = mapped_column(Integer, default=30)
    distance_km_x10: Mapped[int] = mapped_column(Integer, default=12)
    veg_only: Mapped[bool] = mapped_column(Boolean, default=False)
    image_url: Mapped[str] = mapped_column(String(400), default="")
    source: Mapped[str] = mapped_column(String(24), default="simulated")
    availability: Mapped[str] = mapped_column(String(24), default="OPEN")
    delivery_paise: Mapped[int] = mapped_column(Integer, default=4000)

    items = relationship("MenuItem", back_populates="restaurant", cascade="all, delete-orphan")


class MenuItem(Base):
    __tablename__ = "menu_items"

    id: Mapped[str] = mapped_column(String(64), primary_key=True)
    restaurant_id: Mapped[str] = mapped_column(ForeignKey("restaurants.id"))
    name: Mapped[str] = mapped_column(String(160))
    description: Mapped[str] = mapped_column(Text, default="")
    category: Mapped[str] = mapped_column(String(80), default="Mains")
    price_paise: Mapped[int] = mapped_column(Integer)
    is_veg: Mapped[bool] = mapped_column(Boolean, default=True)
    shareable: Mapped[bool] = mapped_column(Boolean, default=False)
    spice: Mapped[str] = mapped_column(String(16), default="medium")
    tags: Mapped[str] = mapped_column(String(200), default="")

    restaurant = relationship("Restaurant", back_populates="items")


class CartItem(Base):
    __tablename__ = "cart_items"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    group_id: Mapped[int] = mapped_column(ForeignKey("group_orders.id"))
    student_id: Mapped[int] = mapped_column(ForeignKey("students.id"))
    menu_item_id: Mapped[str] = mapped_column(ForeignKey("menu_items.id"))
    quantity: Mapped[int] = mapped_column(Integer, default=1)
    split_count: Mapped[int] = mapped_column(Integer, default=1)

    group = relationship("GroupOrder", back_populates="cart_items")
    menu_item = relationship("MenuItem")


class OrderEvent(Base):
    __tablename__ = "order_events"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    group_id: Mapped[int] = mapped_column(ForeignKey("group_orders.id"))
    label: Mapped[str] = mapped_column(String(80))
    detail: Mapped[str] = mapped_column(Text, default="")
    simulated: Mapped[bool] = mapped_column(Boolean, default=True)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)

    group = relationship("GroupOrder", back_populates="events")


class SurveyResponse(Base):
    __tablename__ = "survey_responses"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    campus: Mapped[str] = mapped_column(String(120), default="")
    frequency: Mapped[str] = mapped_column(String(80), default="")
    avg_budget_inr: Mapped[int] = mapped_column(Integer, default=0)
    group_habit: Mapped[str] = mapped_column(String(80), default="")
    coordination_pain: Mapped[str] = mapped_column(Text, default="")
    budget_preference: Mapped[str] = mapped_column(Text, default="")
    interest: Mapped[str] = mapped_column(String(40), default="")
    notes: Mapped[str] = mapped_column(Text, default="")
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)
