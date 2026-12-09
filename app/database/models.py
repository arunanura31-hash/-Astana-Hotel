"""
«Қонақүйді брондау» ақпараттық жүйесінің ORM-модельдері (SQLModel).

Кестелер мен байланыстар:
    room_types (Нөмір түрі) 1 ──< rooms    (Нөмір)
    rooms      (Нөмір)      1 ──< bookings (Брондау)
    guests     (Қонақ)      1 ──< bookings (Брондау)
    users      (Жүйе пайдаланушысы — кіру / тіркеу)

Әр сущность үшін:
    * <Entity>Base   — ортақ өрістер + валидация ережелері;
    * <Entity>       — дерекқордағы кесте (table=True);
    * <Entity>Create — POST үшін схема (клиент id жібере алмайды);
    * <Entity>Update — PATCH үшін схема (барлық өріс Optional = None);
    * <Entity>Public — API жауабының схемасы.
"""
from datetime import date, datetime, timezone
from enum import Enum
from typing import List, Optional

from sqlmodel import Field, Relationship, SQLModel


def _now() -> datetime:
    return datetime.now(timezone.utc)


# ─────────────────────────── Санамалар (Enum) ───────────────────────────
class RoomStatus(str, Enum):
    available = "available"        # бос, брондауға болады
    maintenance = "maintenance"    # жөндеуде / тазалауда


class BookingStatus(str, Enum):
    confirmed = "confirmed"        # расталды
    checked_in = "checked_in"      # қонақ қоныстанды
    completed = "completed"        # аяқталды (шығып кетті)
    cancelled = "cancelled"        # бас тартылды


class UserRole(str, Enum):
    admin = "admin"                # әкімші
    manager = "manager"            # менеджер (ресепшн)


# ─────────────────────────── Пайдаланушы (кіру / тіркеу) ───────────────────────────
class User(SQLModel, table=True):
    __tablename__ = "users"

    id: Optional[int] = Field(default=None, primary_key=True)
    username: str = Field(index=True, unique=True, min_length=3, max_length=30)
    full_name: str = Field(min_length=3, max_length=100)
    password_hash: str                       # құпиясөз ашық күйінде сақталмайды!
    role: UserRole = Field(default=UserRole.manager)
    created_at: datetime = Field(default_factory=_now)


class UserCreate(SQLModel):
    username: str = Field(min_length=3, max_length=30, schema_extra={"pattern": r"^[A-Za-z0-9_.]+$"})
    full_name: str = Field(min_length=3, max_length=100)
    password: str = Field(min_length=6, max_length=64)


class UserPublic(SQLModel):
    id: int
    username: str
    full_name: str
    role: UserRole
    created_at: datetime


class Token(SQLModel):
    access_token: str
    token_type: str = "bearer"
    user: UserPublic


# ─────────────────────────── Нөмір түрі ───────────────────────────
class RoomTypeBase(SQLModel):
    name: str = Field(index=True, min_length=2, max_length=50, unique=True)
    description: Optional[str] = Field(default=None, max_length=500)
    price_per_night: float = Field(gt=0, description="Бір түннің бағасы, ₸")
    capacity: int = Field(ge=1, le=10, description="Қонақтардың максималды саны")


class RoomType(RoomTypeBase, table=True):
    __tablename__ = "room_types"

    id: Optional[int] = Field(default=None, primary_key=True)
    # Байланыс: бір түрге көп нөмір тиесілі (one-to-many)
    rooms: List["Room"] = Relationship(back_populates="room_type")


class RoomTypeCreate(RoomTypeBase):
    pass


class RoomTypeUpdate(SQLModel):
    name: Optional[str] = Field(default=None, min_length=2, max_length=50)
    description: Optional[str] = Field(default=None, max_length=500)
    price_per_night: Optional[float] = Field(default=None, gt=0)
    capacity: Optional[int] = Field(default=None, ge=1, le=10)


class RoomTypePublic(RoomTypeBase):
    id: int


# ─────────────────────────── Нөмір ───────────────────────────
class RoomBase(SQLModel):
    number: str = Field(index=True, unique=True, min_length=1, max_length=10)
    floor: int = Field(ge=1, le=100)
    status: RoomStatus = Field(default=RoomStatus.available)
    room_type_id: int = Field(foreign_key="room_types.id")


class Room(RoomBase, table=True):
    __tablename__ = "rooms"

    id: Optional[int] = Field(default=None, primary_key=True)
    room_type: Optional[RoomType] = Relationship(back_populates="rooms")
    bookings: List["Booking"] = Relationship(back_populates="room")


class RoomCreate(RoomBase):
    pass


class RoomUpdate(SQLModel):
    number: Optional[str] = Field(default=None, min_length=1, max_length=10)
    floor: Optional[int] = Field(default=None, ge=1, le=100)
    status: Optional[RoomStatus] = None
    room_type_id: Optional[int] = None


class RoomPublic(RoomBase):
    id: int


class RoomPublicWithType(RoomPublic):
    room_type: Optional[RoomTypePublic] = None


# ─────────────────────────── Қонақ ───────────────────────────
EMAIL_PATTERN = r"^[\w\.\-+]+@[\w\-]+\.[\w\.\-]+$"
PHONE_PATTERN = r"^\+?[0-9\s\-()]{10,20}$"


class GuestBase(SQLModel):
    full_name: str = Field(index=True, min_length=3, max_length=100)
    email: str = Field(index=True, unique=True, max_length=100, schema_extra={"pattern": EMAIL_PATTERN})
    phone: str = Field(max_length=20, schema_extra={"pattern": PHONE_PATTERN})
    passport: str = Field(min_length=5, max_length=20, description="Жеке куәлік / паспорт №")


class Guest(GuestBase, table=True):
    __tablename__ = "guests"

    id: Optional[int] = Field(default=None, primary_key=True)
    created_at: datetime = Field(default_factory=_now)
    # Байланыс: бір қонақтың бірнеше брондауы болуы мүмкін
    bookings: List["Booking"] = Relationship(back_populates="guest")


class GuestCreate(GuestBase):
    pass


class GuestUpdate(SQLModel):
    full_name: Optional[str] = Field(default=None, min_length=3, max_length=100)
    email: Optional[str] = Field(default=None, max_length=100, schema_extra={"pattern": EMAIL_PATTERN})
    phone: Optional[str] = Field(default=None, max_length=20, schema_extra={"pattern": PHONE_PATTERN})
    passport: Optional[str] = Field(default=None, min_length=5, max_length=20)


class GuestPublic(GuestBase):
    id: int
    created_at: datetime


# ─────────────────────────── Брондау ───────────────────────────
class BookingBase(SQLModel):
    guest_id: int = Field(foreign_key="guests.id", index=True)
    room_id: int = Field(foreign_key="rooms.id", index=True)
    check_in: date
    check_out: date
    guests_count: int = Field(default=1, ge=1, le=10)
    comment: Optional[str] = Field(default=None, max_length=300)


class Booking(BookingBase, table=True):
    __tablename__ = "bookings"

    id: Optional[int] = Field(default=None, primary_key=True)
    status: BookingStatus = Field(default=BookingStatus.confirmed)
    total_price: float = Field(default=0, ge=0)   # серверде есептеледі, клиент жібермейді
    created_at: datetime = Field(default_factory=_now)

    guest: Optional[Guest] = Relationship(back_populates="bookings")
    room: Optional[Room] = Relationship(back_populates="bookings")


class BookingCreate(BookingBase):
    pass


class BookingUpdate(SQLModel):
    check_in: Optional[date] = None
    check_out: Optional[date] = None
    guests_count: Optional[int] = Field(default=None, ge=1, le=10)
    status: Optional[BookingStatus] = None
    comment: Optional[str] = Field(default=None, max_length=300)


class BookingPublic(BookingBase):
    id: int
    status: BookingStatus
    total_price: float
    created_at: datetime


class BookingPublicFull(BookingPublic):
    """Брондау + қонақ пен нөмір туралы деректер (интерфейс үшін)."""
    guest: Optional[GuestPublic] = None
    room: Optional[RoomPublicWithType] = None
