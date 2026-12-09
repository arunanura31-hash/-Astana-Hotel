# 🗄️ Дерекқор — HotelBookingDB

Жоба дерекқорға **SQLModel (ORM)** арқылы қосылады. Қай ДҚБЖ қолданылатыны жоба түбіріндегі
`.env` файлында таңдалады — екі нұсқада да дерекқорды бөлек бағдарламада ашуға болады.

| Файл | Мақсаты |
|---|---|
| `HotelBookingDB_sqlserver.sql` | **SQL Server** скрипті: дерекқор, 5 кесте, FOREIGN KEY, CHECK, UNIQUE, 2 VIEW, тестілік деректер |
| `hotel.db` | Қосымша бірінші рет іске қосылғанда жасалатын SQLite базасы |
| `hotel_sqlite.sql` | SQLite нұсқасының SQL-скрипті |

## 1-нұсқа: Microsoft SQL Server (SSMS) — негізгі

**A. Дерекқорды SSMS-те жасау**
1. SSMS ашып, серверге қосылыңыз (`.\MSSQLSERVER01`).
2. `File → Open → File…` → `HotelBookingDB_sqlserver.sql` → **Execute (F5)**.
3. Object Explorer → Databases → **HotelBookingDB** → Tables (`dbo.users`, `dbo.room_types`, `dbo.rooms`,
   `dbo.guests`, `dbo.bookings`) және Views (`v_bookings_full`, `v_rooms_full`).
4. Диаграмма: HotelBookingDB → **Database Diagrams → New Database Diagram** → барлық кестені қосыңыз.

> Скриптті міндетті түрде орындау қажет емес: жоба іске қосылғанда HotelBookingDB жоқ болса, оны
> өзі жасап, кестелерін құрып, тестілік деректермен толтырады.

**B. Жобаны SQL Server-ге қосу** — `.env` файлында:
```
DB_ENGINE=mssql
MSSQL_SERVER=.\MSSQLSERVER01
MSSQL_DATABASE=HotelBookingDB
```
`.` — осы компьютер. Қосылмаса, SSMS-тегі толық атауды жазыңыз: `MSSQL_SERVER=.\MSSQLSERVER01`.
Логин/құпиясөз бос — Windows аутентификациясы қолданылады.

Қажет: **ODBC Driver 17 немесе 18 for SQL Server** (әдетте SQL Server-мен бірге орнатылады;
тексеру: Пуск → «ODBC Data Sources (64-bit)» → Drivers). Жоқ болса — Microsoft сайтынан орнатыңыз.

**C. Байланысты тексеру.** `uvicorn app.main:app --reload` іске қосылғанда консольде:
```
✅ Дерекқор: SQL Server · .\MSSQLSERVER01 · HotelBookingDB
```
Интерфейстің бүйір панелінде де 🗄️ белгісімен көрсетіледі. Сайтта брондау жасап, SSMS-те
`SELECT * FROM v_bookings_full` орындасаңыз — жаңа жазба бірден көрінеді.

## 2-нұсқа: SQLite (Docker және SQL Server жоқ компьютер үшін)

`.env` → `DB_ENGINE=sqlite`. Қолмен іске қосқанда жоба `database/hotel.db` файлымен жұмыс істейді.
Windows-та `Start-Hotel.cmd` арқылы іске қосқанда жұмыс базасы `%LOCALAPPDATA%\GrandAstanaHotel\hotel.db` қалтасында сақталады.
Бөлек ашу: **DB Browser for SQLite** (sqlitebrowser.org) → Open Database → `hotel.db`,
немесе VS Code / Cursor-да «SQLite Viewer» кеңейтімі.

Docker-де әрқашан SQLite қолданылады (`hotel_data` томында сақталады).

## Дерекқорды қайта толтыру
```bash
python -m app.database.seed          # бос болса — тестілік деректер қосады
python -m app.database.seed --reset  # барлық кестені өшіріп, қайта жасайды
```
