from .models import Role

ROLE_PERMISSIONS: dict[Role, frozenset[str]] = {
    Role.ADMIN: frozenset({
        "products.view", "products.create", "products.update", "products.delete",
        "categories.view", "categories.manage", "orders.view", "orders.create",
        "users.manage", "schema.view", "schema.alter", "audit.view", "health.run",
    }),
    Role.MANAGER: frozenset({
        "products.view", "products.create", "products.update",
        "categories.view", "orders.view", "orders.create",
    }),
    Role.VIEWER: frozenset({"products.view", "categories.view", "orders.view"}),
    Role.SYSTEM: frozenset(),
}


def can(role: Role, permission: str) -> bool:
    return permission in ROLE_PERMISSIONS.get(role, frozenset())
