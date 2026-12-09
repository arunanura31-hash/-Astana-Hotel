/* ═══════════════════════════════════════════════════════════════════════
   «Қонақүйді брондау» АЖ — HotelBookingDB дерекқоры (Microsoft SQL Server)
   Автор: Кенжеғали Аружан, ИС-24А

   SSMS-те орындау: File → Open → осы файл → Execute (F5).
   Скрипт дерекқорды, 5 кестені, байланыстарды (FOREIGN KEY), шектеулерді
   (CHECK, UNIQUE), 2 көріністі (VIEW) және тестілік деректерді жасайды.

   Жоба (FastAPI) осы дерекқорға .env файлы арқылы қосылады:
       DB_ENGINE=mssql,  MSSQL_SERVER=.\MSSQLSERVER01,  MSSQL_DATABASE=HotelBookingDB
   Ескерту: скрипт кестелерді ҚАЙТА жасайды — ескі деректер өшіріледі!
   Тест аккаунттар: admin / admin123,  manager / manager123
   ═══════════════════════════════════════════════════════════════════════ */

IF DB_ID(N'HotelBookingDB') IS NULL
    CREATE DATABASE HotelBookingDB;
GO
USE HotelBookingDB;
GO

/* ── Ескі нысандарды өшіру (тәуелділік ретімен) ── */
IF OBJECT_ID(N'dbo.v_bookings_full', N'V')  IS NOT NULL DROP VIEW  dbo.v_bookings_full;
IF OBJECT_ID(N'dbo.v_rooms_full', N'V')     IS NOT NULL DROP VIEW  dbo.v_rooms_full;
IF OBJECT_ID(N'dbo.bookings', N'U')         IS NOT NULL DROP TABLE dbo.bookings;
IF OBJECT_ID(N'dbo.rooms', N'U')            IS NOT NULL DROP TABLE dbo.rooms;
IF OBJECT_ID(N'dbo.guests', N'U')           IS NOT NULL DROP TABLE dbo.guests;
IF OBJECT_ID(N'dbo.room_types', N'U')       IS NOT NULL DROP TABLE dbo.room_types;
IF OBJECT_ID(N'dbo.users', N'U')            IS NOT NULL DROP TABLE dbo.users;
GO

/* ─────────── users — Жүйе пайдаланушылары (кіру / тіркеу) ─────────── */
CREATE TABLE dbo.users (
    id             INT IDENTITY(1,1) NOT NULL CONSTRAINT PK_users PRIMARY KEY,
    username       NVARCHAR(30)   NOT NULL,
    full_name      NVARCHAR(100)  NOT NULL,
    password_hash  NVARCHAR(MAX)  NOT NULL,          -- PBKDF2-SHA256 хэші, ашық құпиясөз емес
    role           VARCHAR(7)     NOT NULL CONSTRAINT DF_users_role DEFAULT 'manager',
    created_at     DATETIMEOFFSET NOT NULL CONSTRAINT DF_users_created DEFAULT SYSDATETIMEOFFSET(),
    CONSTRAINT CK_users_role CHECK (role IN ('admin', 'manager'))
);
CREATE UNIQUE INDEX ix_users_username ON dbo.users (username);

/* ─────────── room_types — Нөмір түрлері ─────────── */
CREATE TABLE dbo.room_types (
    id               INT IDENTITY(1,1) NOT NULL CONSTRAINT PK_room_types PRIMARY KEY,
    name             NVARCHAR(50)  NOT NULL,
    description      NVARCHAR(500) NULL,
    price_per_night  FLOAT         NOT NULL,
    capacity         INT           NOT NULL,
    CONSTRAINT CK_room_types_price    CHECK (price_per_night > 0),
    CONSTRAINT CK_room_types_capacity CHECK (capacity BETWEEN 1 AND 10)
);
CREATE UNIQUE INDEX ix_room_types_name ON dbo.room_types (name);

/* ─────────── rooms — Нөмірлер  (room_types 1 : N rooms) ─────────── */
CREATE TABLE dbo.rooms (
    id            INT IDENTITY(1,1) NOT NULL CONSTRAINT PK_rooms PRIMARY KEY,
    number        NVARCHAR(10) NOT NULL,
    floor         INT          NOT NULL,
    status        VARCHAR(11)  NOT NULL CONSTRAINT DF_rooms_status DEFAULT 'available',
    room_type_id  INT          NOT NULL,
    CONSTRAINT FK_rooms_room_types FOREIGN KEY (room_type_id) REFERENCES dbo.room_types (id),
    CONSTRAINT CK_rooms_status CHECK (status IN ('available', 'maintenance')),
    CONSTRAINT CK_rooms_floor  CHECK (floor BETWEEN 1 AND 100)
);
CREATE UNIQUE INDEX ix_rooms_number ON dbo.rooms (number);

/* ─────────── guests — Қонақтар ─────────── */
CREATE TABLE dbo.guests (
    id          INT IDENTITY(1,1) NOT NULL CONSTRAINT PK_guests PRIMARY KEY,
    full_name   NVARCHAR(100)  NOT NULL,
    email       NVARCHAR(100)  NOT NULL,
    phone       NVARCHAR(20)   NOT NULL,
    passport    NVARCHAR(20)   NOT NULL,
    created_at  DATETIMEOFFSET NOT NULL CONSTRAINT DF_guests_created DEFAULT SYSDATETIMEOFFSET()
);
CREATE UNIQUE INDEX ix_guests_email ON dbo.guests (email);
CREATE INDEX ix_guests_full_name ON dbo.guests (full_name);

/* ─────────── bookings — Брондаулар  (guests 1 : N bookings,  rooms 1 : N bookings) ─────────── */
CREATE TABLE dbo.bookings (
    id            INT IDENTITY(1,1) NOT NULL CONSTRAINT PK_bookings PRIMARY KEY,
    guest_id      INT            NOT NULL,
    room_id       INT            NOT NULL,
    check_in      DATE           NOT NULL,
    check_out     DATE           NOT NULL,
    guests_count  INT            NOT NULL CONSTRAINT DF_bookings_count DEFAULT 1,
    comment       NVARCHAR(300)  NULL,
    status        VARCHAR(10)    NOT NULL CONSTRAINT DF_bookings_status DEFAULT 'confirmed',
    total_price   FLOAT          NOT NULL CONSTRAINT DF_bookings_total DEFAULT 0,
    created_at    DATETIMEOFFSET NOT NULL CONSTRAINT DF_bookings_created DEFAULT SYSDATETIMEOFFSET(),
    CONSTRAINT FK_bookings_guests FOREIGN KEY (guest_id) REFERENCES dbo.guests (id),
    CONSTRAINT FK_bookings_rooms  FOREIGN KEY (room_id)  REFERENCES dbo.rooms (id),
    CONSTRAINT CK_bookings_dates  CHECK (check_out > check_in),
    CONSTRAINT CK_bookings_count  CHECK (guests_count BETWEEN 1 AND 10),
    CONSTRAINT CK_bookings_total  CHECK (total_price >= 0),
    CONSTRAINT CK_bookings_status CHECK (status IN ('confirmed', 'checked_in', 'completed', 'cancelled'))
);
CREATE INDEX ix_bookings_guest_id ON dbo.bookings (guest_id);
CREATE INDEX ix_bookings_room_id  ON dbo.bookings (room_id);
GO

/* ═══════════════════════════ Тестілік деректер ═══════════════════════════ */
INSERT INTO dbo.users (username, full_name, password_hash, role) VALUES
 (N'admin',   N'Жүйе әкімшісі',     N'pbkdf2$200000$nJvPvKojmEOLMbYERbARTQ==$1ij+NUMjjZX8oSaACx0OxGZ8w1RcEo5PDFeSxgUuzKc=',   'admin'),
 (N'manager', N'Ресепшн менеджері', N'pbkdf2$200000$i+PdZwncoJpN9FaZTOLVzQ==$S7qqlerRRKoLVUDQ7zDhm+mVFUOZN7wc/V4EBXOYar8=', 'manager');

INSERT INTO dbo.room_types (name, description, price_per_night, capacity) VALUES
 (N'Standard', N'Бір екі орындық төсегі бар жайлы нөмір, Wi-Fi, ТД', 25000, 2),
 (N'Deluxe',   N'Қалаға қарайтын кең нөмір, мини-бар', 42000, 3),
 (N'Family',   N'Балалы отбасыға арналған екі бөлмелі нөмір', 55000, 5),
 (N'Suite',    N'Қонақ бөлмесі, джакузи және Бәйтерекке панорамалық көрінісі бар люкс', 95000, 4);

INSERT INTO dbo.rooms (number, floor, status, room_type_id) VALUES
 (N'101', 1, 'available', 1), (N'102', 1, 'available', 1), (N'103', 1, 'maintenance', 1),
 (N'201', 2, 'available', 2), (N'202', 2, 'available', 2),
 (N'301', 3, 'available', 3), (N'302', 3, 'available', 3),
 (N'501', 5, 'available', 4);

INSERT INTO dbo.guests (full_name, email, phone, passport) VALUES
 (N'Айгерім Сапарова', N'guest1@example.com',   N'+7 000 000 0001', N'DEMO00001'),
 (N'Данияр Ахметов',   N'guest2@example.com', N'+7 000 000 0002', N'DEMO00002'),
 (N'Мәдина Ержанқызы', N'guest3@example.com',  N'+7 000 000 0003', N'DEMO00003'),
 (N'Ерлан Қасымов',    N'guest4@example.com',     N'+7 000 000 0004', N'DEMO00004'),
 (N'John Smith',       N'guest5@example.com',     N'+7 000 000 0005', N'DEMO00005');

/* Брондау күндері бүгінгі күнге қатысты есептеледі, баға = түн бағасы × түн саны */
DECLARE @today DATE = CAST(GETDATE() AS DATE);
INSERT INTO dbo.bookings (guest_id, room_id, check_in, check_out, guests_count, status, comment, total_price)
SELECT b.guest_id, b.room_id,
       DATEADD(DAY, b.start_day, @today), DATEADD(DAY, b.start_day + b.nights, @today),
       b.guests_count, b.status, b.comment, rt.price_per_night * b.nights
FROM (VALUES
   (1, 1, -10, 3, 2, 'completed',  NULL),
   (2, 4,  -1, 4, 2, 'checked_in', N'Кеш келеді'),
   (3, 8,   2, 3, 2, 'confirmed',  N'Үйлену тойының жылдығы, гүл дайындау'),
   (4, 6,   5, 7, 4, 'confirmed',  N'Балалар төсегі керек'),
   (5, 2,   1, 2, 1, 'cancelled',  NULL),
   (1, 5,  14, 5, 3, 'confirmed',  NULL)
) AS b(guest_id, room_id, start_day, nights, guests_count, status, comment)
JOIN dbo.rooms r       ON r.id = b.room_id
JOIN dbo.room_types rt ON rt.id = r.room_type_id;
GO

/* ═══════════════════════════ Көріністер (VIEW) — SSMS-те ыңғайлы қарау үшін ═══════════════════════════ */
CREATE VIEW dbo.v_bookings_full AS
SELECT  b.id            AS [№],
        g.full_name     AS [Қонақ],
        g.phone         AS [Телефон],
        r.number        AS [Нөмір],
        rt.name         AS [Нөмір түрі],
        b.check_in      AS [Келу],
        b.check_out     AS [Кету],
        DATEDIFF(DAY, b.check_in, b.check_out) AS [Түн],
        b.guests_count  AS [Адам],
        b.total_price   AS [Сомасы, ₸],
        CASE b.status WHEN 'confirmed'  THEN N'Расталды'
                      WHEN 'checked_in' THEN N'Қоныстанды'
                      WHEN 'completed'  THEN N'Аяқталды'
                      ELSE N'Бас тартылды' END AS [Мәртебе],
        b.comment       AS [Пікір]
FROM dbo.bookings b
JOIN dbo.guests g      ON g.id = b.guest_id
JOIN dbo.rooms r       ON r.id = b.room_id
JOIN dbo.room_types rt ON rt.id = r.room_type_id;
GO

CREATE VIEW dbo.v_rooms_full AS
SELECT  r.id, r.number AS [Нөмір], r.floor AS [Қабат], rt.name AS [Түрі],
        rt.price_per_night AS [Түннің бағасы, ₸], rt.capacity AS [Сыйымдылық],
        CASE r.status WHEN 'available' THEN N'Бос' ELSE N'Жөндеуде' END AS [Мәртебе],
        (SELECT COUNT(*) FROM dbo.bookings b WHERE b.room_id = r.id) AS [Брондау саны]
FROM dbo.rooms r
JOIN dbo.room_types rt ON rt.id = r.room_type_id;
GO

/* ── Тексеру ── */
SELECT * FROM dbo.v_bookings_full ORDER BY [Келу];
SELECT * FROM dbo.v_rooms_full ORDER BY [Нөмір];
