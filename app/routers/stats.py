"""Дашбордқа арналған аналитика: қонақүйдің толуы, түсім, брондау мәртебелері."""
from collections import Counter, defaultdict
from datetime import date, timedelta

from fastapi import APIRouter, Depends, Query
from sqlmodel import Session, col, select

from app.database.db import get_session
from app.security import get_current_user
from app.database.models import Booking, BookingStatus, Guest, Room, RoomStatus, RoomType
from app.services import ACTIVE_STATUSES

router = APIRouter(prefix="/stats", tags=["Аналитика"],
                   dependencies=[Depends(get_current_user)])


@router.get("/occupancy", summary="Алдағы күндердегі нөмірлердің жүктемесі")
def occupancy(days: int = Query(14, ge=1, le=90), session: Session = Depends(get_session)):
    today = date.today()
    items = session.exec(select(Booking).where(
        col(Booking.status).in_(ACTIVE_STATUSES),
        Booking.check_in < today + timedelta(days=days),
        Booking.check_out > today,
    )).all()
    result = []
    for offset in range(days):
        day = today + timedelta(days=offset)
        numbers = {b.room_id for b in items if b.check_in <= day < b.check_out}
        result.append({"date": day, "occupied": len(numbers)})
    return result


@router.get("/summary", summary="Қонақүйдің жиынтық статистикасы")
def summary(session: Session = Depends(get_session)):
    today = date.today()
    rooms = session.exec(select(Room)).all()
    bookings = session.exec(select(Booking)).all()
    types = {t.id: t for t in session.exec(select(RoomType)).all()}
    guests_total = len(session.exec(select(Guest.id)).all())

    occupied_today = {
        b.room_id for b in bookings
        if b.status in ACTIVE_STATUSES and b.check_in <= today < b.check_out
    }
    available_rooms = [r for r in rooms if r.status == RoomStatus.available]
    occupancy = round(len(occupied_today) / len(available_rooms) * 100, 1) if available_rooms else 0.0

    paid = [b for b in bookings if b.status != BookingStatus.cancelled]
    revenue_by_type: dict = defaultdict(float)
    room_type_of = {r.id: types[r.room_type_id].name for r in rooms if r.room_type_id in types}
    for b in paid:
        revenue_by_type[room_type_of.get(b.room_id, "—")] += b.total_price

    rooms_by_type = Counter(room_type_of.values())

    return {
        "rooms_total": len(rooms),
        "rooms_maintenance": len(rooms) - len(available_rooms),
        "guests_total": guests_total,
        "bookings_total": len(bookings),
        "bookings_active": sum(1 for b in bookings if b.status in ACTIVE_STATUSES),
        "occupied_today": len(occupied_today),
        "occupancy_percent": occupancy,
        "revenue_total": sum(b.total_price for b in paid),
        "arrivals_today": sum(1 for b in bookings
                              if b.check_in == today and b.status == BookingStatus.confirmed),
        "departures_today": sum(1 for b in bookings
                                if b.check_out == today and b.status == BookingStatus.checked_in),
        "bookings_by_status": dict(Counter(b.status.value for b in bookings)),
        "revenue_by_room_type": dict(revenue_by_type),
        "rooms_by_type": dict(rooms_by_type),
    }
