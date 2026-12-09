"""
API-ға арналған автоматты интеграциялық тесттер (pytest + FastAPI TestClient).

Тесттер нақты hotel.db файлын қолданбайды: әр тест жадтағы (in-memory) бөлек SQLite
дерекқорында орындалады — get_session тәуелділігі тест сессиясымен ауыстырылады.

Іске қосу (жобаның түбірінен):  pytest -v
"""
import os
from datetime import date, timedelta

os.environ["SEED_ON_STARTUP"] = "false"   # тест кезінде нақты дерекқорды толтырмаймыз
os.environ["DATABASE_URL"] = "sqlite://"   # SQL Server / hotel.db-ге тимейміз — жадтағы дерекқор

import pytest
from fastapi.testclient import TestClient
from sqlmodel import Session, SQLModel, create_engine
from sqlmodel.pool import StaticPool

from app.database.db import configure_sqlite, get_session
from app.main import app

TODAY = date.today()


# ─────────────────────────── Фикстуралар ───────────────────────────
@pytest.fixture(name="session")
def session_fixture():
    engine = create_engine("sqlite://", connect_args={"check_same_thread": False}, poolclass=StaticPool)
    configure_sqlite(engine)
    SQLModel.metadata.create_all(engine)
    with Session(engine) as session:
        yield session


@pytest.fixture(name="client")
def client_fixture(session: Session):
    app.dependency_overrides[get_session] = lambda: session
    with TestClient(app) as client:
        yield client
    app.dependency_overrides.clear()


@pytest.fixture(name="auth_client")
def auth_client_fixture(client: TestClient):
    """Тіркелген және токені бар клиент."""
    resp = client.post("/auth/register", json={"username": "tester", "full_name": "Тест Қолданушы",
                                                "password": "secret123"})
    client.headers["Authorization"] = f"Bearer {resp.json()['access_token']}"
    return client


@pytest.fixture(name="hotel")
def hotel_fixture(auth_client: TestClient):
    """Бір нөмір түрі, бір нөмір және бір қонақ жасайды."""
    rt = auth_client.post("/room-types/", json={"name": "Standard", "price_per_night": 25000, "capacity": 2}).json()
    room = auth_client.post("/rooms/", json={"number": "101", "floor": 1, "room_type_id": rt["id"]}).json()
    guest = auth_client.post("/guests/", json={"full_name": "Айгерім Сапарова", "email": "aigerim@mail.kz",
                                               "phone": "+7 701 234 5678", "passport": "N12345678"}).json()
    return {"type": rt, "room": room, "guest": guest}


def booking_payload(hotel, start=1, nights=3, count=1):
    return {"guest_id": hotel["guest"]["id"], "room_id": hotel["room"]["id"],
            "check_in": str(TODAY + timedelta(days=start)),
            "check_out": str(TODAY + timedelta(days=start + nights)), "guests_count": count}


# ─────────────────────────── Кіру / Тіркелу ───────────────────────────
def test_root_is_public(client):
    assert client.get("/").json()["status"] == "ok"


def test_register_and_login(client):
    reg = client.post("/auth/register", json={"username": "ariana", "full_name": "Ещанова Ариана",
                                               "password": "qwerty12"})
    assert reg.status_code == 201
    assert reg.json()["user"]["role"] == "admin"          # бірінші пайдаланушы — әкімші
    assert "password_hash" not in reg.json()["user"]      # хэш сыртқа шықпайды

    ok = client.post("/auth/login", json={"username": "ariana", "password": "qwerty12"})
    assert ok.status_code == 200 and ok.json()["access_token"]

    bad = client.post("/auth/login", json={"username": "ariana", "password": "wrong"})
    assert bad.status_code == 401


def test_register_duplicate_username(client):
    data = {"username": "ariana", "full_name": "Ещанова Ариана", "password": "qwerty12"}
    client.post("/auth/register", json=data)
    assert client.post("/auth/register", json=data).status_code == 409


def test_protected_route_requires_token(client):
    assert client.get("/guests/").status_code == 401


# ─────────────────────────── GET / POST ───────────────────────────
def test_get_guests_returns_list(auth_client, hotel):
    resp = auth_client.get("/guests/")
    assert resp.status_code == 200
    assert isinstance(resp.json(), list) and len(resp.json()) == 1


def test_create_room_type_201(auth_client):
    resp = auth_client.post("/room-types/", json={"name": "Deluxe", "price_per_night": 42000, "capacity": 3})
    assert resp.status_code == 201
    assert resp.json()["id"] > 0 and resp.json()["name"] == "Deluxe"


def test_create_room_type_validation_422(auth_client):
    # Теріс баға және бос атау — Pydantic сұранысты бұғаттауы керек
    resp = auth_client.post("/room-types/", json={"name": "", "price_per_night": -100, "capacity": 2})
    assert resp.status_code == 422


def test_guest_invalid_email_422(auth_client):
    resp = auth_client.post("/guests/", json={"full_name": "Тест Тестов", "email": "not-an-email",
                                              "phone": "+7 701 000 0000", "passport": "N0000000"})
    assert resp.status_code == 422


def test_get_room_404(auth_client):
    assert auth_client.get("/rooms/999").status_code == 404


# ─────────────────────────── Брондау бизнес-логикасы ───────────────────────────
def test_create_booking_calculates_price(auth_client, hotel):
    resp = auth_client.post("/bookings/", json=booking_payload(hotel, nights=3))
    assert resp.status_code == 201
    assert resp.json()["total_price"] == 25000 * 3
    assert resp.json()["status"] == "confirmed"


def test_overlapping_booking_409(auth_client, hotel):
    assert auth_client.post("/bookings/", json=booking_payload(hotel, start=1, nights=3)).status_code == 201
    # 2-ші күннен басталатын брондау біріншімен қиылысады
    assert auth_client.post("/bookings/", json=booking_payload(hotel, start=2, nights=2)).status_code == 409
    # Кету күні = келесі қонақтың келу күні — рұқсат
    assert auth_client.post("/bookings/", json=booking_payload(hotel, start=4, nights=1)).status_code == 201


def test_booking_wrong_dates_and_capacity(auth_client, hotel):
    bad_dates = booking_payload(hotel)
    bad_dates["check_out"] = bad_dates["check_in"]
    assert auth_client.post("/bookings/", json=bad_dates).status_code == 422
    assert auth_client.post("/bookings/", json=booking_payload(hotel, count=5)).status_code == 422


# ─────────────────────────── PATCH / DELETE / сүзгілер ───────────────────────────
def test_patch_updates_only_sent_fields(auth_client, hotel):
    type_id = hotel["type"]["id"]
    resp = auth_client.patch(f"/room-types/{type_id}", json={"price_per_night": 30000})
    assert resp.status_code == 200
    assert resp.json()["price_per_night"] == 30000
    assert resp.json()["name"] == "Standard"  # өзгермеген өріс сол күйінде


def test_delete_then_patch_returns_404(auth_client, hotel):
    booking = auth_client.post("/bookings/", json=booking_payload(hotel)).json()
    assert auth_client.delete(f"/bookings/{booking['id']}").status_code == 200
    assert auth_client.patch(f"/bookings/{booking['id']}", json={"status": "cancelled"}).status_code == 404


def test_cannot_delete_guest_with_bookings(auth_client, hotel):
    auth_client.post("/bookings/", json=booking_payload(hotel))
    assert auth_client.delete(f"/guests/{hotel['guest']['id']}").status_code == 409


def test_search_is_case_insensitive_for_kazakh(auth_client, hotel):
    resp = auth_client.get("/guests/", params={"search": "айгерім"})
    assert len(resp.json()) == 1
    assert auth_client.get("/guests/", params={"search": "жоқ адам"}).json() == []


def test_available_rooms_filter(auth_client, hotel):
    auth_client.post("/bookings/", json=booking_payload(hotel, start=1, nights=3))
    busy = auth_client.get("/rooms/", params={"available_from": str(TODAY + timedelta(days=2)),
                                              "available_to": str(TODAY + timedelta(days=3))}).json()
    free = auth_client.get("/rooms/", params={"available_from": str(TODAY + timedelta(days=10)),
                                              "available_to": str(TODAY + timedelta(days=12))}).json()
    assert busy == [] and len(free) == 1
