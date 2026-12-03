from __future__ import annotations

import re
from datetime import datetime, timedelta, timezone

from north_db.domain.models import AccessDenied, Role, User, ValidationError
from north_db.domain.permissions import can
from north_db.application.security import hash_password, verify_password
from north_db.data.repositories import AdminRepository, AuthRepository, CatalogRepository, OrderRepository


class Services:
    def __init__(self, auth: AuthRepository, catalog: CatalogRepository, orders: OrderRepository, admin: AdminRepository):
        self.auth, self.catalog, self.orders, self.admin = auth, catalog, orders, admin

    def _require(self, user: User, permission: str):
        if user.role == Role.SYSTEM or not can(user.role, permission):
            raise AccessDenied(f"Доступ запрещён: роли {user.role.value} недоступно действие {permission}")

    def _audit(self, user: User, action: str, entity: str = "", entity_id: str = "", details: str = ""):
        self.admin.audit(user.id, user.username, action, entity, entity_id, details)

    def login(self, username: str, password: str) -> User | None:
        row = self.auth.get_by_username(username.strip())
        if row is None or not row["is_active"] or row["role_code"] == "system":
            return None
        if row["locked_until"]:
            try:
                until = datetime.fromisoformat(row["locked_until"])
                if until > datetime.now(timezone.utc):
                    return None
            except ValueError:
                pass
        if not verify_password(password, row["password_hash"], row["password_salt"]):
            failures = int(row["failed_login_attempts"]) + 1
            locked = (datetime.now(timezone.utc) + timedelta(minutes=5)).isoformat() if failures >= 5 else None
            self.auth.set_login_state(row["id"], 0 if locked else failures, locked)
            self.admin.audit(row["id"], row["username"], "login_failed", "users", str(row["id"]), "Неверные учётные данные")
            return None
        self.auth.set_login_state(row["id"], 0, None)
        user = User(int(row["id"]), row["username"], row["display_name"], Role(row["role_code"]), bool(row["is_active"]))
        self._audit(user, "login", "users", str(user.id), "Успешный вход")
        return user

    def products(self, user: User, search: str = ""):
        self._require(user, "products.view")
        return self.catalog.products(search)

    def add_product(self, user: User, sku: str, name: str, category_id: int | None, price: float, stock: int):
        self._require(user, "products.create")
        self._validate_product(sku, name, price, stock)
        product_id = self.catalog.add_product(sku.strip(), name.strip(), category_id, price, stock)
        self._audit(user, "product_created", "products", str(product_id), sku.strip())
        return product_id

    def update_product(self, user: User, product_id: int, sku: str, name: str, category_id: int | None, price: float, stock: int, active: bool = True):
        self._require(user, "products.update")
        self._validate_product(sku, name, price, stock)
        if self.catalog.product(product_id) is None:
            raise ValidationError("Товар не найден")
        self.catalog.update_product(product_id, sku.strip(), name.strip(), category_id, price, stock, active)
        self._audit(user, "product_updated", "products", str(product_id), sku.strip())

    def delete_product(self, user: User, product_id: int):
        self._require(user, "products.delete")
        self.catalog.delete_product(product_id)
        self._audit(user, "product_deleted", "products", str(product_id))

    @staticmethod
    def _validate_product(sku: str, name: str, price: float, stock: int):
        if not sku.strip() or not name.strip():
            raise ValidationError("Артикул и название обязательны")
        if len(sku) > 40 or len(name) > 120:
            raise ValidationError("Слишком длинный артикул или название")
        if price < 0:
            raise ValidationError("Цена не может быть отрицательной")
        if stock < 0:
            raise ValidationError("Остаток не может быть отрицательным")

    def categories(self, user: User):
        self._require(user, "categories.view")
        return self.catalog.categories()

    def add_category(self, user: User, name: str, description: str):
        self._require(user, "categories.manage")
        if not name.strip():
            raise ValidationError("Название категории обязательно")
        category_id = self.catalog.add_category(name.strip(), description.strip())
        self._audit(user, "category_created", "categories", str(category_id), name)
        return category_id

    def update_category(self, user: User, category_id: int, name: str, description: str):
        self._require(user, "categories.manage")
        if not name.strip():
            raise ValidationError("Название категории обязательно")
        self.catalog.update_category(category_id, name.strip(), description.strip())
        self._audit(user, "category_updated", "categories", str(category_id), name)

    def delete_category(self, user: User, category_id: int):
        self._require(user, "categories.manage")
        self.catalog.delete_category(category_id)
        self._audit(user, "category_deleted", "categories", str(category_id))

    def create_order(self, user: User, customer: str, product_id: int, quantity: int):
        self._require(user, "orders.create")
        if not customer.strip():
            raise ValidationError("Укажите имя покупателя")
        try:
            order_id = self.orders.create_order(customer.strip(), user.id, [(product_id, quantity)])
        except ValueError as exc:
            raise ValidationError(str(exc)) from exc
        self._audit(user, "order_created", "orders", str(order_id), f"product_id={product_id}; quantity={quantity}")
        return order_id

    def order_list(self, user: User):
        self._require(user, "orders.view")
        return self.orders.list_orders()

    def create_user(self, actor: User, username: str, display: str, password: str, role: str):
        self._require(actor, "users.manage")
        username = username.strip()
        if not re.fullmatch(r"[A-Za-z0-9_.-]{3,32}", username):
            raise ValidationError("Логин: 3–32 латинских символа, цифры, точка, _ или -")
        if len(password) < 8:
            raise ValidationError("Пароль должен содержать не менее 8 символов")
        if role not in {"admin", "manager", "viewer"}:
            raise ValidationError("Недопустимая роль")
        pwd_hash, salt = hash_password(password)
        user_id = self.auth.create_user(username, display.strip() or username, pwd_hash, salt, role)
        self._audit(actor, "user_created", "users", str(user_id), f"{username}; role={role}")
        return user_id

    def set_user_active(self, actor: User, user_id: int, active: bool):
        self._require(actor, "users.manage")
        if actor.id == user_id and not active:
            raise ValidationError("Нельзя отключить собственную учётную запись")
        self.auth.set_active(user_id, active)
        self._audit(actor, "user_activated" if active else "user_deactivated", "users", str(user_id))

    def users(self, actor: User):
        self._require(actor, "users.manage")
        return self.auth.list_users()

    def change_password(self, actor: User, old_password: str, new_password: str):
        row = self.auth.get_by_username(actor.username)
        if row is None or not verify_password(old_password, row["password_hash"], row["password_salt"]):
            raise ValidationError("Текущий пароль указан неверно")
        if len(new_password) < 8:
            raise ValidationError("Новый пароль должен содержать не менее 8 символов")
        pwd_hash, salt = hash_password(new_password)
        self.auth.change_password(actor.id, pwd_hash, salt)
        self._audit(actor, "password_changed", "users", str(actor.id))

    def add_custom_product_field(self, actor: User, name: str, kind: str):
        self._require(actor, "schema.alter")
        self.catalog.add_custom_field(name, kind)
        self._audit(actor, "schema_field_added", "products", name, kind.upper())

    def table_names(self, actor: User):
        self._require(actor, "schema.view")
        return self.admin.table_names()

    def table_rows(self, actor: User, table: str):
        self._require(actor, "schema.view")
        if table in {"users", "audit_log"} and actor.role != Role.ADMIN:
            raise AccessDenied("Системные таблицы доступны только администратору")
        return self.admin.table_rows(table)

    def health_check(self, actor: User):
        self._require(actor, "health.run")
        result = self.admin.health_check()
        self._audit(actor, "health_check", "database", details="Health Checker выполнен")
        return result

    def audit_rows(self, actor: User):
        self._require(actor, "audit.view")
        return self.admin.audit_rows()
