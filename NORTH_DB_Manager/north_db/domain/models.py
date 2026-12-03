from dataclasses import dataclass
from enum import Enum
from typing import Any


class Role(str, Enum):
    ADMIN = "admin"
    MANAGER = "manager"
    VIEWER = "viewer"
    SYSTEM = "system"


class AccessDenied(PermissionError):
    pass


class ValidationError(ValueError):
    pass


@dataclass(frozen=True)
class User:
    id: int
    username: str
    display_name: str
    role: Role
    is_active: bool = True


@dataclass(frozen=True)
class Product:
    id: int
    sku: str
    name: str
    category_id: int | None
    category_name: str | None
    price: float
    stock: int
    active: bool


@dataclass(frozen=True)
class Category:
    id: int
    name: str
    description: str


@dataclass(frozen=True)
class OrderLine:
    product_id: int
    quantity: int


@dataclass(frozen=True)
class ServiceResult:
    ok: bool
    message: str
    details: dict[str, Any] | None = None
