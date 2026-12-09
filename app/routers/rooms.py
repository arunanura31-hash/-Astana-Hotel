"""«Нөмір» сущностіне арналған CRUD-маршруттар + бос нөмірлерді іздеу."""
from datetime import date
from typing import List, Optional

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlmodel import Session, col, select

from app.database.db import get_session
from app.security import get_current_user
from app.database.models import (
    Booking,
    Room,
    RoomCreate,
    RoomPublicWithType,
    RoomStatus,
    RoomType,
    RoomUpdate,
)
from app.services import ACTIVE_STATUSES

router = APIRouter(prefix="/rooms", tags=["Нөмірлер"],
                   dependencies=[Depends(get_current_user)])


def _get_or_404(session: Session, room_id: int) -> Room:
    room = session.get(Room, room_id)
    if not room:
        raise HTTPException(status_code=404, detail=f"id={room_id} нөмір табылмады")
    return room


def _check_room_type(session: Session, room_type_id: int) -> None:
    if not session.get(RoomType, room_type_id):
        raise HTTPException(status_code=404, detail=f"id={room_type_id} нөмір түрі табылмады")


def _ensure_unique_number(session: Session, number: str, exclude_id: Optional[int] = None) -> None:
    query = select(Room).where(Room.number == number)
    if exclude_id is not None:
        query = query.where(Room.id != exclude_id)
    if session.exec(query).first():
        raise HTTPException(status_code=409, detail=f"{number} нөмірі бұрыннан бар")


@router.get("/", response_model=List[RoomPublicWithType],
            summary="Нөмірлер тізімі (сүзгілер + күндер бойынша бос нөмірлер)")
def read_rooms(
    search: Optional[str] = Query(None, description="Бөлме нөмірі бойынша іздеу"),
    room_type_id: Optional[int] = Query(None),
    status_filter: Optional[RoomStatus] = Query(None, alias="status"),
    floor: Optional[int] = Query(None, ge=1),
    min_price: Optional[float] = Query(None, ge=0, description="Түннің ең төмен бағасы"),
    max_price: Optional[float] = Query(None, ge=0, description="Түннің ең жоғары бағасы"),
    min_capacity: Optional[int] = Query(None, ge=1, description="Ең аз сыйымдылық"),
    available_from: Optional[date] = Query(None, description="Бос: келу күнінен"),
    available_to: Optional[date] = Query(None, description="Бос: кету күніне дейін"),
    session: Session = Depends(get_session),
):
    query = select(Room).join(RoomType)
    if search:
        query = query.where(col(Room.number).ilike(f"%{search}%"))
    if room_type_id is not None:
        query = query.where(Room.room_type_id == room_type_id)
    if status_filter is not None:
        query = query.where(Room.status == status_filter)
    if floor is not None:
        query = query.where(Room.floor == floor)
    if min_price is not None:
        query = query.where(RoomType.price_per_night >= min_price)
    if max_price is not None:
        query = query.where(RoomType.price_per_night <= max_price)
    if min_capacity is not None:
        query = query.where(RoomType.capacity >= min_capacity)

    if available_from and available_to:
        if available_to <= available_from:
            raise HTTPException(status_code=422, detail="Кету күні келу күнінен кейін болуы керек")
        # Ішкі сұраныс: таңдалған кезеңде бос емес нөмірлер
        busy = select(Booking.room_id).where(
            col(Booking.status).in_(ACTIVE_STATUSES),
            Booking.check_in < available_to,
            Booking.check_out > available_from,
        )
        query = query.where(col(Room.id).not_in(busy), Room.status == RoomStatus.available)

    return session.exec(query.order_by(Room.number)).all()


@router.get("/{room_id}", response_model=RoomPublicWithType, summary="ID бойынша нөмір")
def read_room(room_id: int, session: Session = Depends(get_session)):
    return _get_or_404(session, room_id)


@router.post("/", response_model=RoomPublicWithType, status_code=status.HTTP_201_CREATED,
             summary="Нөмір қосу")
def create_room(data: RoomCreate, session: Session = Depends(get_session)):
    _check_room_type(session, data.room_type_id)
    _ensure_unique_number(session, data.number)
    room = Room.model_validate(data)
    session.add(room)
    session.commit()
    session.refresh(room)
    return room


@router.patch("/{room_id}", response_model=RoomPublicWithType, summary="Нөмірді ішінара жаңарту")
def update_room(room_id: int, data: RoomUpdate, session: Session = Depends(get_session)):
    room = _get_or_404(session, room_id)
    update_data = data.model_dump(exclude_unset=True)
    if update_data.get("room_type_id") is not None:
        _check_room_type(session, update_data["room_type_id"])
    if "number" in update_data:
        _ensure_unique_number(session, update_data["number"], exclude_id=room_id)
    room.sqlmodel_update(update_data)
    session.add(room)
    session.commit()
    session.refresh(room)
    return room


@router.delete("/{room_id}", summary="Нөмірді жою")
def delete_room(room_id: int, session: Session = Depends(get_session)):
    room = _get_or_404(session, room_id)
    if session.exec(select(Booking).where(Booking.room_id == room_id)).first():
        raise HTTPException(
            status_code=409,
            detail="Нөмірді жоюға болмайды: оған брондаулар бар. Оны «maintenance» (жөндеуде) мәртебесіне ауыстырыңыз.",
        )
    session.delete(room)
    session.commit()
    return {"ok": True, "message": f"{room.number} нөмірі жойылды"}
