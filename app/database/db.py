"""
Дерекқорға қосылуды баптау (engine) және сессиялар генераторы.

Жоба екі ДҚБЖ-мен жұмыс істейді (таңдау — жоба түбіріндегі .env файлында):

    DB_ENGINE=mssql   → Microsoft SQL Server, HotelBookingDB дерекқоры
                        (SSMS-те бөлек ашылады; жоқ болса — автоматты жасалады)
    DB_ENGINE=sqlite  → database/hotel.db файлы
                        (DB Browser for SQLite бағдарламасында бөлек ашылады)

DATABASE_URL айнымалысы берілсе (мысалы, Docker-де), ол басым болады.
"""
import os
import re
from pathlib import Path
from urllib.parse import quote_plus

from dotenv import load_dotenv
from sqlalchemy import event
from sqlalchemy.ext.compiler import compiles
from sqlalchemy.types import String
from sqlmodel import Session, SQLModel, create_engine

PROJECT_ROOT = Path(__file__).resolve().parents[2]
load_dotenv(PROJECT_ROOT / ".env")  # .env-тегі баптауларды оқимыз (бар айнымалыларды алмастырмайды)

DB_ENGINE = os.getenv("DB_ENGINE", "sqlite").lower()
SQLITE_PATH = Path(os.getenv("SQLITE_PATH", PROJECT_ROOT / "database" / "hotel.db"))

MSSQL_SERVER = os.getenv("MSSQL_SERVER", r".\MSSQLSERVER01")   # . = осы компьютер
MSSQL_DATABASE = os.getenv("MSSQL_DATABASE", "HotelBookingDB")
MSSQL_USER = os.getenv("MSSQL_USER", "")                       # бос болса — Windows аутентификациясы
MSSQL_PASSWORD = os.getenv("MSSQL_PASSWORD", "")


# ─────────────────────────── SQL Server көмекшілері ───────────────────────────
@compiles(String, "mssql")
def _mssql_nvarchar(type_, compiler, **kw):
    """SQL Server-де мәтінді NVARCHAR етіп сақтаймыз — әйтпесе қазақ әріптері (ә, і, ң…) «?» болып кетеді."""
    return f"NVARCHAR({type_.length or 'max'})"


def _mssql_driver() -> str:
    """Компьютерде орнатылған ең жаңа «ODBC Driver XX for SQL Server» драйверін табады."""
    if os.getenv("MSSQL_DRIVER"):
        return os.environ["MSSQL_DRIVER"]
    import pyodbc

    found = sorted(d for d in pyodbc.drivers() if re.fullmatch(r"ODBC Driver \d+ for SQL Server", d))
    if not found:
        raise RuntimeError(
            "SQL Server-ге арналған ODBC драйвері табылмады. «ODBC Driver 18 for SQL Server» орнатыңыз "
            "немесе .env файлында DB_ENGINE=sqlite қойыңыз."
        )
    return found[-1]


def _mssql_url(database: str) -> str:
    parts = [f"DRIVER={{{_mssql_driver()}}}", f"SERVER={MSSQL_SERVER}", f"DATABASE={database}",
             "TrustServerCertificate=yes"]
    if MSSQL_USER:
        parts += [f"UID={MSSQL_USER}", f"PWD={MSSQL_PASSWORD}"]
    else:
        parts.append("Trusted_Connection=yes")
    return "mssql+pyodbc:///?odbc_connect=" + quote_plus(";".join(parts))


def _ensure_mssql_database() -> None:
    """HotelBookingDB дерекқоры SQL Server-де жоқ болса, оны жасайды (master арқылы)."""
    if not re.fullmatch(r"\w+", MSSQL_DATABASE):
        raise ValueError("MSSQL_DATABASE атауында тек әріптер, сандар және _ болуы керек")
    master = create_engine(_mssql_url("master"), isolation_level="AUTOCOMMIT")
    with master.connect() as conn:
        conn.exec_driver_sql(f"IF DB_ID(N'{MSSQL_DATABASE}') IS NULL CREATE DATABASE [{MSSQL_DATABASE}]")
    master.dispose()


# ─────────────────────────── Engine ───────────────────────────
if os.getenv("DATABASE_URL"):
    DATABASE_URL = os.environ["DATABASE_URL"]
elif DB_ENGINE == "mssql":
    DATABASE_URL = _mssql_url(MSSQL_DATABASE)
else:
    SQLITE_PATH.parent.mkdir(parents=True, exist_ok=True)
    DATABASE_URL = f"sqlite:///{SQLITE_PATH.as_posix()}"

IS_SQLITE = DATABASE_URL.startswith("sqlite")
IS_MSSQL = DATABASE_URL.startswith("mssql")

# SQLite үшін check_same_thread=False қажет, себебі FastAPI сұраныстарды әртүрлі ағындарда өңдейді
connect_args = {"check_same_thread": False} if IS_SQLITE else {}

# echo=True консольге SQL-логтарды (CREATE TABLE, INSERT, SELECT…) шығарады — жөндеуге ыңғайлы
ECHO_SQL = os.getenv("ECHO_SQL", "false").lower() == "true"
engine = create_engine(DATABASE_URL, echo=ECHO_SQL, connect_args=connect_args, pool_pre_ping=True)


def describe_database() -> str:
    """Қай дерекқорға қосылғанымызды адамға түсінікті түрде қайтарады (UI мен /-де көрсетіледі)."""
    if IS_MSSQL:
        return f"SQL Server · {MSSQL_SERVER} · {MSSQL_DATABASE}"
    if IS_SQLITE:
        path = DATABASE_URL.replace("sqlite:///", "") or ":memory:"
        return f"SQLite · {path}"
    return DATABASE_URL.split(":")[0]


def _unicode_lower(value):
    return value.lower() if isinstance(value, str) else value


def configure_sqlite(target_engine) -> None:
    """
    SQLite-тың кірістірілген LOWER() функциясы тек латын әріптерін түсінеді, сондықтан
    «айгерим» деп іздегенде «Айгерим» табылмас еді. Оны Unicode қолдайтын Python нұсқасымен
    алмастырамыз және сыртқы кілттерді тексеруді қосамыз (SQLite-та әдепкіде өшірулі).
    """
    @event.listens_for(target_engine, "connect")
    def _on_connect(dbapi_connection, _):
        dbapi_connection.create_function("lower", 1, _unicode_lower, deterministic=True)
        dbapi_connection.execute("PRAGMA foreign_keys = ON")


if IS_SQLITE:
    configure_sqlite(engine)


def init_db() -> None:
    """Дерекқорды (SQL Server-де) және models.py-да сипатталған кестелерді жасайды (егер әлі жоқ болса)."""
    from app.database import models  # noqa: F401 — модельдерді metadata-ға тіркейді

    if IS_MSSQL:
        _ensure_mssql_database()
    SQLModel.metadata.create_all(engine)


def get_session():
    """FastAPI тәуелділігі: бір сұранысқа сессия ашады және оны міндетті түрде жабады."""
    with Session(engine) as session:
        yield session
