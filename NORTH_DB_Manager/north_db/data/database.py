from __future__ import annotations

import sqlite3
from contextlib import contextmanager
from pathlib import Path
from typing import Iterator


SCHEMA = """
CREATE TABLE IF NOT EXISTS roles (
    code TEXT PRIMARY KEY, name TEXT NOT NULL, description TEXT NOT NULL DEFAULT ''
);
CREATE TABLE IF NOT EXISTS permissions (
    code TEXT PRIMARY KEY, description TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS role_permissions (
    role_code TEXT NOT NULL REFERENCES roles(code) ON DELETE CASCADE,
    permission_code TEXT NOT NULL REFERENCES permissions(code) ON DELETE CASCADE,
    PRIMARY KEY (role_code, permission_code)
);
CREATE TABLE IF NOT EXISTS users (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    username TEXT NOT NULL UNIQUE COLLATE NOCASE,
    display_name TEXT NOT NULL,
    password_hash TEXT NOT NULL,
    password_salt TEXT NOT NULL,
    role_code TEXT NOT NULL REFERENCES roles(code),
    is_active INTEGER NOT NULL DEFAULT 1 CHECK (is_active IN (0,1)),
    failed_login_attempts INTEGER NOT NULL DEFAULT 0,
    locked_until TEXT,
    created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
);
CREATE TABLE IF NOT EXISTS categories (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    name TEXT NOT NULL UNIQUE,
    description TEXT NOT NULL DEFAULT ''
);
CREATE TABLE IF NOT EXISTS products (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    sku TEXT NOT NULL UNIQUE,
    name TEXT NOT NULL,
    category_id INTEGER REFERENCES categories(id) ON DELETE SET NULL,
    price REAL NOT NULL CHECK (price >= 0),
    stock INTEGER NOT NULL DEFAULT 0 CHECK (stock >= 0),
    active INTEGER NOT NULL DEFAULT 1 CHECK (active IN (0,1)),
    created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
);
CREATE TABLE IF NOT EXISTS orders (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    order_no TEXT NOT NULL UNIQUE,
    customer_name TEXT NOT NULL,
    status TEXT NOT NULL DEFAULT 'created' CHECK (status IN ('created','paid','cancelled')),
    total REAL NOT NULL CHECK (total >= 0),
    created_by INTEGER REFERENCES users(id) ON DELETE SET NULL,
    created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
);
CREATE TABLE IF NOT EXISTS order_items (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    order_id INTEGER NOT NULL REFERENCES orders(id) ON DELETE CASCADE,
    product_id INTEGER NOT NULL REFERENCES products(id) ON DELETE RESTRICT,
    quantity INTEGER NOT NULL CHECK (quantity > 0),
    unit_price REAL NOT NULL CHECK (unit_price >= 0)
);
CREATE TABLE IF NOT EXISTS audit_log (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    user_id INTEGER REFERENCES users(id) ON DELETE SET NULL,
    username TEXT NOT NULL,
    action TEXT NOT NULL,
    entity_type TEXT,
    entity_id TEXT,
    details TEXT NOT NULL DEFAULT '',
    created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
);
CREATE TABLE IF NOT EXISTS system_meta (key TEXT PRIMARY KEY, value TEXT NOT NULL);
CREATE INDEX IF NOT EXISTS idx_products_name ON products(name);
CREATE INDEX IF NOT EXISTS idx_orders_created_at ON orders(created_at);
CREATE INDEX IF NOT EXISTS idx_audit_created_at ON audit_log(created_at);
"""


class Database:
    def __init__(self, path: str | Path):
        self.path = Path(path)
        self.path.parent.mkdir(parents=True, exist_ok=True)

    def connect(self) -> sqlite3.Connection:
        conn = sqlite3.connect(self.path, timeout=10)
        conn.row_factory = sqlite3.Row
        conn.execute("PRAGMA foreign_keys = ON")
        conn.execute("PRAGMA busy_timeout = 10000")
        return conn

    @contextmanager
    def connection(self) -> Iterator[sqlite3.Connection]:
        conn = self.connect()
        try:
            yield conn
            conn.commit()
        except Exception:
            conn.rollback()
            raise
        finally:
            conn.close()

    @contextmanager
    def transaction(self) -> Iterator[sqlite3.Connection]:
        conn = self.connect()
        try:
            conn.execute("BEGIN IMMEDIATE")
            yield conn
            conn.commit()
        except Exception:
            conn.rollback()
            raise
        finally:
            conn.close()

    def initialize(self) -> None:
        with self.connection() as conn:
            conn.executescript(SCHEMA)
            roles = [
                ("admin", "Администратор", "Полное управление системой"),
                ("manager", "Менеджер", "Работа с каталогом и заказами"),
                ("viewer", "Наблюдатель", "Только просмотр данных"),
                ("system", "Системная роль", "Внутренние операции; вход запрещён"),
            ]
            conn.executemany("INSERT OR IGNORE INTO roles(code,name,description) VALUES(?,?,?)", roles)
            from north_db.domain.permissions import ROLE_PERMISSIONS
            descriptions = {
                "products.view": "Просмотр товаров", "products.create": "Добавление товаров",
                "products.update": "Изменение товаров", "products.delete": "Удаление товаров",
                "categories.view": "Просмотр категорий", "categories.manage": "Управление категориями",
                "orders.view": "Просмотр заказов", "orders.create": "Создание заказов",
                "users.manage": "Управление пользователями", "schema.view": "Просмотр структуры БД",
                "schema.alter": "Изменение структуры БД", "audit.view": "Просмотр журнала",
                "health.run": "Проверка состояния БД",
            }
            conn.executemany("INSERT OR IGNORE INTO permissions(code,description) VALUES(?,?)", descriptions.items())
            for role, permissions in ROLE_PERMISSIONS.items():
                conn.executemany(
                    "INSERT OR IGNORE INTO role_permissions(role_code,permission_code) VALUES(?,?)",
                    [(role.value, permission) for permission in permissions],
                )
            conn.execute("INSERT OR IGNORE INTO system_meta(key,value) VALUES('schema_version','2')")
            if conn.execute("SELECT COUNT(*) FROM users").fetchone()[0] == 0:
                from north_db.application.security import hash_password
                for username, display, password, role in [
                    ("admin", "Администратор NORTH", "north2026", "admin"),
                    ("manager", "Менеджер магазина", "manager2026", "manager"),
                    ("viewer", "Наблюдатель", "viewer2026", "viewer"),
                ]:
                    pwd_hash, salt = hash_password(password)
                    conn.execute(
                        "INSERT INTO users(username,display_name,password_hash,password_salt,role_code) VALUES(?,?,?,?,?)",
                        (username, display, pwd_hash, salt, role),
                    )
            if conn.execute("SELECT COUNT(*) FROM categories").fetchone()[0] == 0:
                conn.executemany("INSERT INTO categories(name,description) VALUES(?,?)", [
                    ("Верхняя одежда", "Куртки, пальто и жилеты"),
                    ("Базовая одежда", "Футболки, свитшоты и брюки"),
                    ("Аксессуары", "Сумки, ремни и головные уборы"),
                ])
            if conn.execute("SELECT COUNT(*) FROM products").fetchone()[0] == 0:
                conn.executemany(
                    "INSERT INTO products(sku,name,category_id,price,stock) VALUES(?,?,?,?,?)",
                    [("NTH-001", "Куртка NORTH Essential", 1, 7990, 12),
                     ("NTH-002", "Футболка NORTH Basic", 2, 1990, 38),
                     ("NTH-003", "Сумка NORTH Daily", 3, 3490, 9)],
                )
