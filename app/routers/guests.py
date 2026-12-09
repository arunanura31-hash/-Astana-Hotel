"""«Қонақ» сущностіне арналған CRUD-маршруттар."""
from typing import List, Optional

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlmodel import Session, col, or_, select

from app.database.db import get_session
from app.security import get_current_user
from app.database.models import (
    Booking,
    Guest,
    GuestCreate,
    GuestPublic,
    GuestUpdate,
)

router = APIRouter(prefix="/guests", tags=["Қонақтар"],
                   dependencies=[Depends(get_current_user)])


def _get_or_404(session: Session, guest_id: int) -> Guest:
    guest = session.get(Guest, guest_id)
    if not guest:
        raise HTTPException(status_code=404, detail=f"id={guest_id} қонақ табылмады")
    return guest


def _ensure_unique_email(session: Session, email: str, exclude_id: Optional[int] = None) -> None:
    query = select(Guest).where(Guest.email == email)
    if exclude_id is not None:
        query = query.where(Guest.id != exclude_id)
    if session.exec(query).first():
        raise HTTPException(status_code=409, detail=f"{email} email-і бар қонақ бұрыннан тіркелген")


@router.get("/", response_model=List[GuestPublic], summary="Қонақтар тізімі (іздеумен)")
def read_guests(
    search: Optional[str] = Query(None, description="Аты-жөні, email немесе телефон бойынша іздеу"),
    skip: int = Query(0, ge=0),
    limit: int = Query(100, ge=1, le=500),
    session: Session = Depends(get_session),
):
    query = select(Guest)
    if search:
        pattern = f"%{search}%"
        query = query.where(
            or_(
                col(Guest.full_name).ilike(pattern),
                col(Guest.email).ilike(pattern),
                col(Guest.phone).ilike(pattern),
            )
        )
    return session.exec(query.order_by(Guest.full_name).offset(skip).limit(limit)).all()


@router.get("/{guest_id}", response_model=GuestPublic, summary="ID бойынша қонақ")
def read_guest(guest_id: int, session: Session = Depends(get_session)):
    return _get_or_404(session, guest_id)


@router.post("/", response_model=GuestPublic, status_code=status.HTTP_201_CREATED,
             summary="Қонақты тіркеу")
def create_guest(data: GuestCreate, session: Session = Depends(get_session)):
    _ensure_unique_email(session, data.email)
    guest = Guest.model_validate(data)
    session.add(guest)
    session.commit()
    session.refresh(guest)
    return guest


@router.patch("/{guest_id}", response_model=GuestPublic, summary="Қонақ деректерін ішінара жаңарту")
def update_guest(guest_id: int, data: GuestUpdate, session: Session = Depends(get_session)):
    guest = _get_or_404(session, guest_id)
    update_data = data.model_dump(exclude_unset=True)
    if "email" in update_data:
        _ensure_unique_email(session, update_data["email"], exclude_id=guest_id)
    guest.sqlmodel_update(update_data)
    session.add(guest)
    session.commit()
    session.refresh(guest)
    return guest


@router.delete("/{guest_id}", summary="Қонақты жою")
def delete_guest(guest_id: int, session: Session = Depends(get_session)):
    guest = _get_or_404(session, guest_id)
    if session.exec(select(Booking).where(Booking.guest_id == guest_id)).first():
        raise HTTPException(
            status_code=409,
            detail="Қонақты жоюға болмайды: оның брондаулары бар. Алдымен брондауларды жойыңыз.",
        )
    session.delete(guest)
    session.commit()
    return {"ok": True, "message": f"«{guest.full_name}» қонағы жойылды"}
