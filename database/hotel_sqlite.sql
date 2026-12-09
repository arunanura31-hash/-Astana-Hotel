-- ═══════════════════════════════════════════════════════════════
--  «Қонақүйді брондау» АЖ — дерекқор скрипті (SQLite нұсқасы)
--  Кестелер: users, room_types, rooms, guests, bookings
--  Құрылымы SQLModel модельдерінен (app/database/models.py) алынған.
--
--  Дайын файл: database/hotel.db  (DB Browser for SQLite-та ашыңыз)
--  Скрипттен қайта жасау: DB Browser → New Database → Execute SQL
--  SQL Server нұсқасы: database/HotelBookingDB_sqlserver.sql
--  Тест аккаунттар: admin / admin123,  manager / manager123
-- ═══════════════════════════════════════════════════════════════
PRAGMA foreign_keys = ON;
BEGIN TRANSACTION;


-- ─────────── users — Жүйе пайдаланушылары (кіру / тіркеу) ───────────
CREATE TABLE users (
	id INTEGER NOT NULL, 
	username VARCHAR(30) NOT NULL, 
	full_name VARCHAR(100) NOT NULL, 
	password_hash VARCHAR NOT NULL, 
	role VARCHAR(7) NOT NULL, 
	created_at DATETIME NOT NULL, 
	PRIMARY KEY (id)
);
CREATE UNIQUE INDEX ix_users_username ON users (username);
INSERT INTO users (id, username, full_name, password_hash, role, created_at) VALUES (1, 'admin', 'Жүйе әкімшісі', 'pbkdf2$200000$NryKAN0GVJDNiIriszrX5Q==$Vbs+pLfOCFSnHrxV3fG9iGLMptbuW5mZZEUVW5pKaCI=', 'admin', '2026-12-09 08:20:02.186036');
INSERT INTO users (id, username, full_name, password_hash, role, created_at) VALUES (2, 'manager', 'Ресепшн менеджері', 'pbkdf2$200000$nXnNrmgqxGwduEdMeS8Dqg==$7qST0BPg6WoHr19pH5G8kCDNXigTMMbFgbuD3wGdHpg=', 'manager', '2026-12-09 08:20:02.217578');

-- ─────────── room_types — Нөмір түрлері ───────────
CREATE TABLE room_types (
	name VARCHAR(50) NOT NULL, 
	description VARCHAR(500), 
	price_per_night FLOAT NOT NULL, 
	capacity INTEGER NOT NULL, 
	id INTEGER NOT NULL, 
	PRIMARY KEY (id)
);
CREATE UNIQUE INDEX ix_room_types_name ON room_types (name);
INSERT INTO room_types (name, description, price_per_night, capacity, id) VALUES ('Standard', 'Бір екі орындық төсегі бар жайлы нөмір, Wi-Fi, ТД', 25000.0, 2, 1);
INSERT INTO room_types (name, description, price_per_night, capacity, id) VALUES ('Deluxe', 'Қалаға қарайтын кең нөмір, мини-бар', 42000.0, 3, 2);
INSERT INTO room_types (name, description, price_per_night, capacity, id) VALUES ('Family', 'Балалы отбасыға арналған екі бөлмелі нөмір', 55000.0, 5, 3);
INSERT INTO room_types (name, description, price_per_night, capacity, id) VALUES ('Suite', 'Қонақ бөлмесі, джакузи және Бәйтерекке панорамалық көрінісі бар люкс', 95000.0, 4, 4);

-- ─────────── rooms — Нөмірлер ───────────
CREATE TABLE rooms (
	number VARCHAR(10) NOT NULL, 
	floor INTEGER NOT NULL, 
	status VARCHAR(11) NOT NULL, 
	room_type_id INTEGER NOT NULL, 
	id INTEGER NOT NULL, 
	PRIMARY KEY (id), 
	FOREIGN KEY(room_type_id) REFERENCES room_types (id)
);
CREATE UNIQUE INDEX ix_rooms_number ON rooms (number);
INSERT INTO rooms (number, floor, status, room_type_id, id) VALUES ('101', 1, 'available', 1, 1);
INSERT INTO rooms (number, floor, status, room_type_id, id) VALUES ('102', 1, 'available', 1, 2);
INSERT INTO rooms (number, floor, status, room_type_id, id) VALUES ('103', 1, 'maintenance', 1, 3);
INSERT INTO rooms (number, floor, status, room_type_id, id) VALUES ('201', 2, 'available', 2, 4);
INSERT INTO rooms (number, floor, status, room_type_id, id) VALUES ('202', 2, 'available', 2, 5);
INSERT INTO rooms (number, floor, status, room_type_id, id) VALUES ('301', 3, 'available', 3, 6);
INSERT INTO rooms (number, floor, status, room_type_id, id) VALUES ('302', 3, 'available', 3, 7);
INSERT INTO rooms (number, floor, status, room_type_id, id) VALUES ('501', 5, 'available', 4, 8);

-- ─────────── guests — Қонақтар ───────────
CREATE TABLE guests (
	full_name VARCHAR(100) NOT NULL, 
	email VARCHAR(100) NOT NULL, 
	phone VARCHAR(20) NOT NULL, 
	passport VARCHAR(20) NOT NULL, 
	id INTEGER NOT NULL, 
	created_at DATETIME NOT NULL, 
	PRIMARY KEY (id)
);
CREATE INDEX ix_guests_full_name ON guests (full_name);
CREATE UNIQUE INDEX ix_guests_email ON guests (email);
INSERT INTO guests (full_name, email, phone, passport, id, created_at) VALUES ('Айгерім Сапарова', 'guest1@example.com', '+7 000 000 0001', 'DEMO00001', 1, '2026-12-09 08:20:02.230575');
INSERT INTO guests (full_name, email, phone, passport, id, created_at) VALUES ('Данияр Ахметов', 'guest2@example.com', '+7 000 000 0002', 'DEMO00002', 2, '2026-12-09 08:20:02.230675');
INSERT INTO guests (full_name, email, phone, passport, id, created_at) VALUES ('Мәдина Ержанқызы', 'guest3@example.com', '+7 000 000 0003', 'DEMO00003', 3, '2026-12-09 08:20:02.230720');
INSERT INTO guests (full_name, email, phone, passport, id, created_at) VALUES ('Ерлан Қасымов', 'guest4@example.com', '+7 000 000 0004', 'DEMO00004', 4, '2026-12-09 08:20:02.230796');
INSERT INTO guests (full_name, email, phone, passport, id, created_at) VALUES ('John Smith', 'guest5@example.com', '+7 000 000 0005', 'DEMO00005', 5, '2026-12-09 08:20:02.230837');

-- ─────────── bookings — Брондаулар ───────────
CREATE TABLE bookings (
	guest_id INTEGER NOT NULL, 
	room_id INTEGER NOT NULL, 
	check_in DATE NOT NULL, 
	check_out DATE NOT NULL, 
	guests_count INTEGER NOT NULL, 
	comment VARCHAR(300), 
	id INTEGER NOT NULL, 
	status VARCHAR(10) NOT NULL, 
	total_price FLOAT NOT NULL, 
	created_at DATETIME NOT NULL, 
	PRIMARY KEY (id), 
	FOREIGN KEY(guest_id) REFERENCES guests (id), 
	FOREIGN KEY(room_id) REFERENCES rooms (id)
);
CREATE INDEX ix_bookings_guest_id ON bookings (guest_id);
CREATE INDEX ix_bookings_room_id ON bookings (room_id);
INSERT INTO bookings (guest_id, room_id, check_in, check_out, guests_count, comment, id, status, total_price, created_at) VALUES (1, 1, '2026-11-29', '2026-12-02', 2, NULL, 1, 'completed', 75000.0, '2026-12-09 08:20:02.236037');
INSERT INTO bookings (guest_id, room_id, check_in, check_out, guests_count, comment, id, status, total_price, created_at) VALUES (2, 4, '2026-12-08', '2026-12-12', 2, 'Кеш келеді', 2, 'checked_in', 168000.0, '2026-12-09 08:20:02.236550');
INSERT INTO bookings (guest_id, room_id, check_in, check_out, guests_count, comment, id, status, total_price, created_at) VALUES (3, 8, '2026-12-11', '2026-12-14', 2, 'Үйлену тойының жылдығы, гүл дайындау', 3, 'confirmed', 285000.0, '2026-12-09 08:20:02.237004');
INSERT INTO bookings (guest_id, room_id, check_in, check_out, guests_count, comment, id, status, total_price, created_at) VALUES (4, 6, '2026-12-14', '2026-12-21', 4, 'Балалар төсегі керек', 4, 'confirmed', 385000.0, '2026-12-09 08:20:02.237380');
INSERT INTO bookings (guest_id, room_id, check_in, check_out, guests_count, comment, id, status, total_price, created_at) VALUES (5, 2, '2026-12-10', '2026-12-12', 1, NULL, 5, 'cancelled', 50000.0, '2026-12-09 08:20:02.237597');
INSERT INTO bookings (guest_id, room_id, check_in, check_out, guests_count, comment, id, status, total_price, created_at) VALUES (1, 5, '2026-12-23', '2026-12-28', 3, NULL, 6, 'confirmed', 210000.0, '2026-12-09 08:20:02.237855');

COMMIT;
