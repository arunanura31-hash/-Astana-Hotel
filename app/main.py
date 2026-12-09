"""
«Қонақүйді брондау» АЖ FastAPI-бэкендінің кіру нүктесі.

Жергілікті іске қосу (жобаның түбірінен):
    uvicorn app.main:app --reload
Swagger UI құжаттамасы: http://127.0.0.1:8000/docs
"""
import os
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.database.db import describe_database, init_db
from app.routers import auth, bookings, guests, room_types, rooms, stats


@asynccontextmanager
async def lifespan(app: FastAPI):
    # Сервер іске қосылғанда кестелерді (және қажет болса — тестілік деректерді) жасаймыз
    try:
        init_db()
        if os.getenv("SEED_ON_STARTUP", "true").lower() == "true":
            from app.database.seed import seed_if_empty

            seed_if_empty()
    except Exception as exc:
        raise RuntimeError(
            f"Дерекқорға қосылу мүмкін болмады ({describe_database()}). "
            ".env файлындағы DB_ENGINE / MSSQL_SERVER баптауларын және SQL Server қосулы екенін тексеріңіз."
        ) from exc
    print(f"✅ Дерекқор: {describe_database()}")
    yield


app = FastAPI(
    title="🏨 Hotel Booking API — Қонақүйді брондау АЖ",
    description=(
        "**«Қонақүйді брондау»** ақпараттық жүйесінің REST API-і.\n\n"
        "Сущностер: **Қонақтар**, **Нөмірлер**, **Брондаулар**, **Нөмір түрлері**, **Пайдаланушылар**.\n\n"
        "Толық CRUD, сүзгілеу, күндердің қиылысуын тексеру және құнды автоматты есептеу іске асырылған.\n\n"
        "🔐 Маршруттарды тексеру үшін жоғарыдағы **Authorize** батырмасын басып, кіріңіз "
        "(тест аккаунт: `admin` / `admin123`)."
    ),
    version="1.0.0",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(auth.router)
app.include_router(room_types.router)
app.include_router(rooms.router)
app.include_router(guests.router)
app.include_router(bookings.router)
app.include_router(stats.router)


@app.get("/", tags=["Жүйе"], summary="Сервер жұмысын тексеру")
def root():
    return {"status": "ok", "service": "Hotel Booking API", "database": describe_database(), "docs": "/docs"}
