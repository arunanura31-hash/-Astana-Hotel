"""
Дерекқорды тестілік (seed) деректермен толтыру.

Жобаның түбірінен іске қосу:
    python -m app.database.seed          # дерекқор бос болса, деректер қосу
    python -m app.database.seed --reset  # бәрін өшіріп, қайта толтыру
"""
import sys
from datetime import date, timedelta

from sqlmodel import Session, SQLModel, select

from app.database.db import engine, init_db
from app.database.models import (
    Booking,
    BookingStatus,
    Guest,
    Room,
    RoomStatus,
    RoomType,
    User,
    UserRole,
)
from app.security import hash_password


def seed(session: Session) -> None:
    # ── Жүйе пайдаланушылары ──
    if session.exec(select(User)).first() is None:
        session.add_all([
            User(username="admin", full_name="Жүйе әкімшісі",
                 password_hash=hash_password("admin123"), role=UserRole.admin),
            User(username="manager", full_name="Ресепшн менеджері",
                 password_hash=hash_password("manager123"), role=UserRole.manager),
        ])
        session.commit()

    # ── Нөмір түрлері ──
    types = [
        RoomType(name="Standard", description="Бір екі орындық төсегі бар жайлы нөмір, Wi-Fi, ТД",
                 price_per_night=25000, capacity=2),
        RoomType(name="Deluxe", description="Қалаға қарайтын кең нөмір, мини-бар",
                 price_per_night=42000, capacity=3),
        RoomType(name="Family", description="Балалы отбасыға арналған екі бөлмелі нөмір",
                 price_per_night=55000, capacity=5),
        RoomType(name="Suite", description="Қонақ бөлмесі, джакузи және Бәйтерекке панорамалық көрінісі бар люкс",
                 price_per_night=95000, capacity=4),
    ]
    session.add_all(types)
    session.commit()
    for t in types:
        session.refresh(t)
    std, dlx, fam, suite = types

    # ── Нөмірлер ──
    rooms = [
        Room(number="101", floor=1, room_type_id=std.id),
        Room(number="102", floor=1, room_type_id=std.id),
        Room(number="103", floor=1, room_type_id=std.id, status=RoomStatus.maintenance),
        Room(number="201", floor=2, room_type_id=dlx.id),
        Room(number="202", floor=2, room_type_id=dlx.id),
        Room(number="301", floor=3, room_type_id=fam.id),
        Room(number="302", floor=3, room_type_id=fam.id),
        Room(number="501", floor=5, room_type_id=suite.id),
    ]
    session.add_all(rooms)
    session.commit()
    for r in rooms:
        session.refresh(r)

    # ── Қонақтар ──
    guests = [
        Guest(full_name="Айгерім Сапарова", email="guest1@example.com",
              phone="+7 000 000 0001", passport="DEMO00001"),
        Guest(full_name="Данияр Ахметов", email="guest2@example.com",
              phone="+7 000 000 0002", passport="DEMO00002"),
        Guest(full_name="Мәдина Ержанқызы", email="guest3@example.com",
              phone="+7 000 000 0003", passport="DEMO00003"),
        Guest(full_name="Ерлан Қасымов", email="guest4@example.com",
              phone="+7 000 000 0004", passport="DEMO00004"),
        Guest(full_name="John Smith", email="guest5@example.com",
              phone="+7 000 000 0005", passport="DEMO00005"),
    ]
    session.add_all(guests)
    session.commit()
    for g in guests:
        session.refresh(g)

    # ── Брондаулар (бүгінгі күнге қатысты) ──
    today = date.today()

    def make(guest, room, start, nights, status, count=1, comment=None):
        rt = session.get(RoomType, room.room_type_id)
        return Booking(
            guest_id=guest.id, room_id=room.id,
            check_in=today + timedelta(days=start),
            check_out=today + timedelta(days=start + nights),
            guests_count=count, status=status, comment=comment,
            total_price=rt.price_per_night * nights,
        )

    session.add_all([
        make(guests[0], rooms[0], -10, 3, BookingStatus.completed, 2),
        make(guests[1], rooms[3], -1, 4, BookingStatus.checked_in, 2, "Кеш келеді"),
        make(guests[2], rooms[7], 2, 3, BookingStatus.confirmed, 2, "Үйлену тойының жылдығы, гүл дайындау"),
        make(guests[3], rooms[5], 5, 7, BookingStatus.confirmed, 4, "Балалар төсегі керек"),
        make(guests[4], rooms[1], 1, 2, BookingStatus.cancelled, 1),
        make(guests[0], rooms[4], 14, 5, BookingStatus.confirmed, 3),
    ])
    session.commit()


def seed_if_empty() -> bool:
    """Нөмір түрлері кестесі бос болғанда ғана толтырады. Толтырса — True қайтарады."""
    init_db()
    with Session(engine) as session:
        if session.exec(select(RoomType)).first() is None:
            seed(session)
            return True
    return False


if __name__ == "__main__":
    if "--reset" in sys.argv:
        SQLModel.metadata.drop_all(engine)
        print("Барлық кестелер өшірілді.")
    if seed_if_empty():
        print("✅ Дерекқор тестілік деректермен толтырылды. Кіру: admin / admin123")
    else:
        print("ℹ️ Дерекқорда деректер бар — толтыру өткізілді (--reset қолданыңыз).")
