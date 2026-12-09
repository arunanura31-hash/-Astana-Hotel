"""
Бірнеше роутерге ортақ брондау бизнес-логикасы.
"""
from datetime import date
from typing import Optional

from sqlmodel import Session, col, select

from app.database.models import Booking, BookingStatus

# Осы мәртебедегі брондаулар нөмірді «бос емес» етеді
ACTIVE_STATUSES = (BookingStatus.confirmed, BookingStatus.checked_in)


def overlapping_booking(
    session: Session,
    room_id: int,
    check_in: date,
    check_out: date,
    exclude_booking_id: Optional[int] = None,
) -> Optional[Booking]:
    """
    Осы нөмірдің [check_in; check_out) кезеңімен қиылысатын белсенді брондауын іздейді.
    Екі кезең қиылысады, егер: басы_1 < соңы_2  ЖӘНЕ  соңы_1 > басы_2.
    Бір қонақтың кету күні келесі қонақтың келу күні бола алады.
    """
    query = select(Booking).where(
        Booking.room_id == room_id,
        col(Booking.status).in_(ACTIVE_STATUSES),
        Booking.check_in < check_out,
        Booking.check_out > check_in,
    )
    if exclude_booking_id is not None:
        query = query.where(Booking.id != exclude_booking_id)
    return session.exec(query).first()


def nights_between(check_in: date, check_out: date) -> int:
    return (check_out - check_in).days
