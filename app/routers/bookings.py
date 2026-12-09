"""«Брондау» сущностіне арналған CRUD-маршруттар — АЖ-ның негізгі бизнес-логикасы."""
from datetime import date
from typing import List, Optional

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy import text
from sqlmodel import Session, col, select

from app.database.db import get_session
from app.security import get_current_user
from app.database.models import (
    Booking,
    BookingCreate,
    BookingPublicFull,
    BookingStatus,
    BookingUpdate,
    Guest,
    Room,
    RoomStatus,
    RoomType,
)
from app.services import ACTIVE_STATUSES, nights_between, overlapping_booking

router = APIRouter(prefix="/bookings", tags=["Брондаулар"],
                   dependencies=[Depends(get_current_user)])


def _lock_booking_changes(session: Session) -> None:
    """Serialize availability checks and writes across concurrent requests."""
    dialect = session.get_bind().dialect.name
    if dialect == "sqlite":
        session.execute(text("BEGIN IMMEDIATE"))
    elif dialect == "mssql":
        result = session.execute(text("""
            SET NOCOUNT ON;
            DECLARE @result int;
            EXEC @result = sys.sp_getapplock @Resource = N'hotel-booking-write',
                @LockMode = 'Exclusive', @LockOwner = 'Transaction', @LockTimeout = 5000;
            SELECT @result;
        """)).scalar_one()
        if result < 0:
            raise HTTPException(503, "Брондауды қайта сақтап көріңіз")


def _get_or_404(session: Session, booking_id: int) -> Booking:
    booking = session.get(Booking, booking_id)
    if not booking:
        raise HTTPException(status_code=404, detail=f"id={booking_id} брондау табылмады")
    return booking


def _validate_and_price(
    session: Session,
    room: Room,
    check_in: date,
    check_out: date,
    guests_count: int,
    exclude_booking_id: Optional[int] = None,
) -> float:
    """Брондау ережелерін тексеріп, жалпы құнын қайтарады."""
    if check_out <= check_in:
        raise HTTPException(status_code=422, detail="Кету күні келу күнінен кейін болуы керек")

    room_type = session.get(RoomType, room.room_type_id)
    if guests_count > room_type.capacity:
        raise HTTPException(
            status_code=422,
            detail=f"{room.number} нөмірі ({room_type.name}) ең көбі {room_type.capacity} қонаққа арналған",
        )

    conflict = overlapping_booking(session, room.id, check_in, check_out, exclude_booking_id)
    if conflict:
        raise HTTPException(
            status_code=409,
            detail=(f"{room.number} нөмірі {conflict.check_in:%d.%m.%Y} – "
                    f"{conflict.check_out:%d.%m.%Y} аралығында брондалған"),
        )
    return room_type.price_per_night * nights_between(check_in, check_out)


@router.get("/", response_model=List[BookingPublicFull], summary="Брондаулар тізімі (сүзгілермен)")
def read_bookings(
    search: Optional[str] = Query(None, description="Қонақтың аты-жөні бойынша іздеу"),
    status_filter: Optional[BookingStatus] = Query(None, alias="status"),
    guest_id: Optional[int] = Query(None),
    room_id: Optional[int] = Query(None),
    date_from: Optional[date] = Query(None, description="Осы күннен кейін аяқталатын брондаулар"),
    date_to: Optional[date] = Query(None, description="Осы күнге дейін басталатын брондаулар"),
    min_total: Optional[float] = Query(None, ge=0),
    max_total: Optional[float] = Query(None, ge=0),
    session: Session = Depends(get_session),
):
    query = select(Booking).join(Guest)
    if search:
        query = query.where(col(Guest.full_name).ilike(f"%{search}%"))
    if status_filter is not None:
        query = query.where(Booking.status == status_filter)
    if guest_id is not None:
        query = query.where(Booking.guest_id == guest_id)
    if room_id is not None:
        query = query.where(Booking.room_id == room_id)
    if date_from is not None:
        query = query.where(Booking.check_out >= date_from)
    if date_to is not None:
        query = query.where(Booking.check_in <= date_to)
    if min_total is not None:
        query = query.where(Booking.total_price >= min_total)
    if max_total is not None:
        query = query.where(Booking.total_price <= max_total)
    return session.exec(query.order_by(col(Booking.check_in).desc())).all()


@router.get("/{booking_id}", response_model=BookingPublicFull, summary="ID бойынша брондау")
def read_booking(booking_id: int, session: Session = Depends(get_session)):
    return _get_or_404(session, booking_id)


@router.post("/", response_model=BookingPublicFull, status_code=status.HTTP_201_CREATED,
             summary="Брондау жасау")
def create_booking(data: BookingCreate, session: Session = Depends(get_session)):
    _lock_booking_changes(session)
    if not session.get(Guest, data.guest_id):
        raise HTTPException(status_code=404, detail=f"id={data.guest_id} қонақ табылмады")
    room = session.get(Room, data.room_id)
    if not room:
        raise HTTPException(status_code=404, detail=f"id={data.room_id} нөмір табылмады")
    if room.status == RoomStatus.maintenance:
        raise HTTPException(status_code=409, detail=f"{room.number} нөмірі жөндеуде")
    if data.check_in < date.today():
        raise HTTPException(status_code=422, detail="Келу күні өткен күн бола алмайды")

    total = _validate_and_price(session, room, data.check_in, data.check_out, data.guests_count)

    booking = Booking.model_validate(data, update={"total_price": total})
    session.add(booking)
    session.commit()
    session.refresh(booking)
    return booking


@router.patch("/{booking_id}", response_model=BookingPublicFull,
              summary="Брондауды ішінара жаңарту (күндер, мәртебе, пікір)")
def update_booking(booking_id: int, data: BookingUpdate, session: Session = Depends(get_session)):
    _lock_booking_changes(session)
    booking = _get_or_404(session, booking_id)
    update_data = data.model_dump(exclude_unset=True)

    new_check_in = update_data.get("check_in", booking.check_in)
    new_check_out = update_data.get("check_out", booking.check_out)
    new_count = update_data.get("guests_count", booking.guests_count)
    new_status = update_data.get("status", booking.status)

    # Күндер / қонақ саны өзгерсе немесе брондау қайта белсендірілсе — тексеріп, бағаны қайта есептейміз
    dates_changed = any(k in update_data for k in ("check_in", "check_out", "guests_count"))
    reactivated = new_status in ACTIVE_STATUSES and booking.status not in ACTIVE_STATUSES
    if dates_changed or reactivated:
        room = session.get(Room, booking.room_id)
        if new_status in ACTIVE_STATUSES and room.status == RoomStatus.maintenance:
            raise HTTPException(409, f"{room.number} нөмірі жөндеуде")
        update_data["total_price"] = _validate_and_price(
            session, room, new_check_in, new_check_out, new_count, exclude_booking_id=booking_id
        )

    if new_status == BookingStatus.checked_in and booking.status != BookingStatus.checked_in:
        if not new_check_in <= date.today() < new_check_out:
            raise HTTPException(409, "Қоныстандыру брондау күндерінің аралығында қолжетімді")
        previous = session.exec(select(Booking.id).where(
            Booking.room_id == booking.room_id, Booking.id != booking_id,
            Booking.status == BookingStatus.checked_in,
        )).first()
        if previous is not None:
            raise HTTPException(409, "Алдымен алдыңғы қонақтың шығуын рәсімдеңіз")

    booking.sqlmodel_update(update_data)
    session.add(booking)
    session.commit()
    session.refresh(booking)
    return booking


@router.delete("/{booking_id}", summary="Брондауды жою")
def delete_booking(booking_id: int, session: Session = Depends(get_session)):
    booking = _get_or_404(session, booking_id)
    session.delete(booking)
    session.commit()
    return {"ok": True, "message": f"№{booking_id} брондау жойылды"}
