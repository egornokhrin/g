from __future__ import annotations

import re
from typing import Any

from .database import Database


class AuthRepository:
    def __init__(self, db: Database): self.db = db
    def get_by_username(self, username: str):
        with self.db.connection() as c:
            return c.execute("SELECT * FROM users WHERE username=? COLLATE NOCASE", (username,)).fetchone()
    def list_users(self):
        with self.db.connection() as c:
            return c.execute("SELECT id,username,display_name,role_code,is_active,created_at FROM users ORDER BY id").fetchall()
    def set_login_state(self, user_id: int, failed: int, locked_until: str | None):
        with self.db.connection() as c:
            c.execute("UPDATE users SET failed_login_attempts=?,locked_until=? WHERE id=?", (failed, locked_until, user_id))
    def create_user(self, username: str, display: str, pwd_hash: str, salt: str, role: str):
        with self.db.connection() as c:
            cur = c.execute("INSERT INTO users(username,display_name,password_hash,password_salt,role_code) VALUES(?,?,?,?,?)", (username,display,pwd_hash,salt,role))
            return int(cur.lastrowid)
    def set_active(self, user_id: int, active: bool):
        with self.db.connection() as c: c.execute("UPDATE users SET is_active=? WHERE id=?", (int(active),user_id))
    def change_password(self, user_id: int, pwd_hash: str, salt: str):
        with self.db.connection() as c: c.execute("UPDATE users SET password_hash=?,password_salt=?,failed_login_attempts=0,locked_until=NULL WHERE id=?", (pwd_hash,salt,user_id))


class CatalogRepository:
    def __init__(self, db: Database): self.db = db
    def products(self, search: str = ""):
        sql = """SELECT p.id,p.sku,p.name,p.category_id,c.name AS category_name,p.price,p.stock,p.active
                 FROM products p LEFT JOIN categories c ON c.id=p.category_id"""
        args: tuple[Any, ...] = ()
        if search.strip():
            term=f"%{search.strip()}%"
            sql += " WHERE p.sku LIKE ? OR p.name LIKE ? OR c.name LIKE ?"
            args=(term,term,term)
        sql += " ORDER BY p.id DESC"
        with self.db.connection() as c: return c.execute(sql,args).fetchall()
    def product(self, product_id: int):
        with self.db.connection() as c: return c.execute("SELECT * FROM products WHERE id=?", (product_id,)).fetchone()
    def add_product(self, sku, name, category_id, price, stock):
        with self.db.connection() as c:
            cur=c.execute("INSERT INTO products(sku,name,category_id,price,stock) VALUES(?,?,?,?,?)",(sku,name,category_id,price,stock))
            return int(cur.lastrowid)
    def update_product(self, product_id, sku, name, category_id, price, stock, active):
        with self.db.connection() as c:
            c.execute("UPDATE products SET sku=?,name=?,category_id=?,price=?,stock=?,active=? WHERE id=?",(sku,name,category_id,price,stock,int(active),product_id))
    def delete_product(self, product_id: int):
        with self.db.connection() as c: c.execute("DELETE FROM products WHERE id=?", (product_id,))
    def categories(self):
        with self.db.connection() as c: return c.execute("SELECT id,name,description FROM categories ORDER BY name").fetchall()
    def add_category(self, name, description):
        with self.db.connection() as c:
            cur=c.execute("INSERT INTO categories(name,description) VALUES(?,?)",(name,description)); return int(cur.lastrowid)
    def update_category(self, category_id, name, description):
        with self.db.connection() as c: c.execute("UPDATE categories SET name=?,description=? WHERE id=?",(name,description,category_id))
    def delete_category(self, category_id: int):
        with self.db.connection() as c: c.execute("DELETE FROM categories WHERE id=?", (category_id,))
    def add_custom_field(self, name: str, kind: str):
        if not re.fullmatch(r"custom_[a-z][a-z0-9_]{0,30}", name):
            raise ValueError("Имя поля должно начинаться с custom_ и содержать только латинские буквы, цифры и _")
        sql_type=kind.upper()
        if sql_type not in {"TEXT","INTEGER","REAL"}: raise ValueError("Допустимые типы: TEXT, INTEGER, REAL")
        with self.db.connection() as c:
            existing={r[1] for r in c.execute("PRAGMA table_info(products)")}
            if name in existing: raise ValueError("Такое поле уже существует")
            c.execute(f'ALTER TABLE products ADD COLUMN "{name}" {sql_type}')


class OrderRepository:
    def __init__(self, db: Database): self.db = db
    def list_orders(self):
        with self.db.connection() as c:
            return c.execute("""SELECT o.id,o.order_no,o.customer_name,o.status,o.total,o.created_at,u.username
                               FROM orders o LEFT JOIN users u ON u.id=o.created_by ORDER BY o.id DESC""").fetchall()
    def create_order(self, customer: str, created_by: int, lines: list[tuple[int,int]]) -> int:
        with self.db.transaction() as c:
            expanded=[]; total=0.0
            for product_id, quantity in lines:
                row=c.execute("SELECT id,name,price,stock FROM products WHERE id=? AND active=1",(product_id,)).fetchone()
                if row is None: raise ValueError(f"Товар ID {product_id} не найден или отключён")
                if quantity<=0: raise ValueError("Количество должно быть больше нуля")
                if row["stock"]<quantity: raise ValueError(f"Недостаточно товара «{row['name']}» на складе")
                total+=float(row["price"])*quantity
                expanded.append((product_id,quantity,float(row["price"])))
            from datetime import datetime
            order_no=f"NTH-{datetime.now():%y%m%d%H%M%S%f}"
            cur=c.execute("INSERT INTO orders(order_no,customer_name,total,created_by) VALUES(?,?,?,?)",(order_no,customer,total,created_by))
            order_id=int(cur.lastrowid)
            for product_id,quantity,price in expanded:
                c.execute("INSERT INTO order_items(order_id,product_id,quantity,unit_price) VALUES(?,?,?,?)",(order_id,product_id,quantity,price))
                c.execute("UPDATE products SET stock=stock-? WHERE id=?",(quantity,product_id))
            return order_id


class AdminRepository:
    def __init__(self, db: Database): self.db = db
    def audit(self, user_id, username, action, entity="", entity_id="", details=""):
        with self.db.connection() as c:
            c.execute("INSERT INTO audit_log(user_id,username,action,entity_type,entity_id,details) VALUES(?,?,?,?,?,?)",(user_id,username,action,entity,entity_id,details))
    def audit_rows(self):
        with self.db.connection() as c:
            return c.execute("SELECT created_at,username,action,entity_type,entity_id,details FROM audit_log ORDER BY id DESC LIMIT 300").fetchall()
    def table_names(self):
        with self.db.connection() as c:
            return [r[0] for r in c.execute("SELECT name FROM sqlite_master WHERE type='table' AND name NOT LIKE 'sqlite_%' ORDER BY name")]
    def table_rows(self, table: str):
        if not re.fullmatch(r"[A-Za-z_][A-Za-z0-9_]*",table): raise ValueError("Недопустимое имя таблицы")
        with self.db.connection() as c:
            if not c.execute("SELECT 1 FROM sqlite_master WHERE type='table' AND name=?",(table,)).fetchone(): raise ValueError("Таблица не найдена")
            return c.execute(f'SELECT * FROM "{table}" LIMIT 200').fetchall()
    def health_check(self):
        results=[]
        with self.db.connection() as c:
            results.append(("OK","Соединение с SQLite установлено"))
            integrity=c.execute("PRAGMA integrity_check").fetchone()[0]
            results.append(("OK" if integrity=="ok" else "FAIL",f"PRAGMA integrity_check: {integrity}"))
            fk=c.execute("PRAGMA foreign_key_check").fetchall()
            results.append(("OK" if not fk else "FAIL",f"Проверка внешних ключей: нарушений {len(fk)}"))
            tables=self.table_names()
            results.append(("OK",f"Таблиц найдено: {len(tables)}"))
            for table in tables:
                safe=table.replace('"','""')
                count=c.execute(f'SELECT COUNT(*) FROM "{safe}"').fetchone()[0]
                results.append(("OK",f"{table}: {count} записей"))
        results.append(("INFO",f"Размер файла БД: {self.db.path.stat().st_size if self.db.path.exists() else 0} байт"))
        return results
