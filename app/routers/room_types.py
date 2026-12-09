"""«Нөмір түрі» сущностіне арналған CRUD-маршруттар."""
from typing import List, Optional

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlmodel import Session, col, select

from app.database.db import get_session
from app.security import get_current_user
from app.database.models import (
    Room,
    RoomType,
    RoomTypeCreate,
    RoomTypePublic,
    RoomTypeUpdate,
)

router = APIRouter(prefix="/room-types", tags=["Нөмір түрлері"],
                   dependencies=[Depends(get_current_user)])


def _get_or_404(session: Session, type_id: int) -> RoomType:
    room_type = session.get(RoomType, type_id)
    if not room_type:
        raise HTTPException(status_code=404, detail=f"id={type_id} нөмір түрі табылмады")
    return room_type


def _ensure_unique_name(session: Session, name: str, exclude_id: Optional[int] = None) -> None:
    query = select(RoomType).where(RoomType.name == name)
    if exclude_id is not None:
        query = query.where(RoomType.id != exclude_id)
    if session.exec(query).first():
        raise HTTPException(status_code=409, detail=f"«{name}» нөмір түрі бұрыннан бар")


@router.get("/", response_model=List[RoomTypePublic], summary="Нөмір түрлерінің тізімі (сүзгілермен)")
def read_room_types(
    search: Optional[str] = Query(None, description="Атауының бөлігі бойынша іздеу"),
    min_price: Optional[float] = Query(None, ge=0),
    max_price: Optional[float] = Query(None, ge=0),
    min_capacity: Optional[int] = Query(None, ge=1),
    session: Session = Depends(get_session),
):
    query = select(RoomType)
    if search:
        query = query.where(col(RoomType.name).ilike(f"%{search}%"))  # параметрленген сұраныс — SQL-инъекцияға қарсы
    if min_price is not None:
        query = query.where(RoomType.price_per_night >= min_price)
    if max_price is not None:
        query = query.where(RoomType.price_per_night <= max_price)
    if min_capacity is not None:
        query = query.where(RoomType.capacity >= min_capacity)
    return session.exec(query.order_by(RoomType.price_per_night)).all()


@router.get("/{type_id}", response_model=RoomTypePublic, summary="ID бойынша нөмір түрі")
def read_room_type(type_id: int, session: Session = Depends(get_session)):
    return _get_or_404(session, type_id)


@router.post("/", response_model=RoomTypePublic, status_code=status.HTTP_201_CREATED,
             summary="Нөмір түрін қосу")
def create_room_type(data: RoomTypeCreate, session: Session = Depends(get_session)):
    _ensure_unique_name(session, data.name)
    room_type = RoomType.model_validate(data)
    session.add(room_type)
    session.commit()
    session.refresh(room_type)
    return room_type


@router.patch("/{type_id}", response_model=RoomTypePublic, summary="Нөмір түрін ішінара жаңарту")
def update_room_type(type_id: int, data: RoomTypeUpdate, session: Session = Depends(get_session)):
    room_type = _get_or_404(session, type_id)
    update_data = data.model_dump(exclude_unset=True)   # тек клиент жіберген өрістер
    if "name" in update_data:
        _ensure_unique_name(session, update_data["name"], exclude_id=type_id)
    room_type.sqlmodel_update(update_data)
    session.add(room_type)
    session.commit()
    session.refresh(room_type)
    return room_type


@router.delete("/{type_id}", summary="Нөмір түрін жою")
def delete_room_type(type_id: int, session: Session = Depends(get_session)):
    room_type = _get_or_404(session, type_id)
    if session.exec(select(Room).where(Room.room_type_id == type_id)).first():
        raise HTTPException(
            status_code=409,
            detail="Түрді жоюға болмайды: оған нөмірлер байланған. Алдымен нөмірлерді жойыңыз не басқа түрге ауыстырыңыз.",
        )
    session.delete(room_type)
    session.commit()
    return {"ok": True, "message": f"«{room_type.name}» нөмір түрі жойылды"}
