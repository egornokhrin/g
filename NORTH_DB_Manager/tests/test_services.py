import tempfile
import unittest
from pathlib import Path

from north_db.data.database import Database
from north_db.data.repositories import AuthRepository, CatalogRepository, OrderRepository, AdminRepository
from north_db.application.services import Services
from north_db.domain.models import AccessDenied, ValidationError


class NorthServicesTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.db = Database(Path(self.temp.name) / "test.db")
        self.db.initialize()
        self.s = Services(AuthRepository(self.db), CatalogRepository(self.db), OrderRepository(self.db), AdminRepository(self.db))
        self.admin = self.s.login("admin", "north2026")
        self.manager = self.s.login("manager", "manager2026")
        self.viewer = self.s.login("viewer", "viewer2026")

    def tearDown(self):
        self.temp.cleanup()

    def test_passwords_are_hashed(self):
        with self.db.connection() as c:
            row = c.execute("SELECT password_hash,password_salt FROM users WHERE username='admin'").fetchone()
        self.assertNotEqual(row["password_hash"], "north2026")
        self.assertTrue(row["password_salt"])

    def test_login_rejects_bad_password(self):
        self.assertIsNone(self.s.login("admin", "wrong-password"))

    def test_viewer_can_read_but_cannot_write(self):
        self.assertGreaterEqual(len(self.s.products(self.viewer)), 1)
        with self.assertRaises(AccessDenied):
            self.s.add_product(self.viewer, "T-01", "test", None, 10, 1)

    def test_manager_can_add_but_not_delete_product(self):
        product_id = self.s.add_product(self.manager, "T-10", "Тестовый товар", None, 150, 4)
        self.assertIsNotNone(product_id)
        with self.assertRaises(AccessDenied):
            self.s.delete_product(self.manager, product_id)

    def test_admin_can_create_custom_column(self):
        self.s.add_custom_product_field(self.admin, "custom_color", "TEXT")
        with self.db.connection() as c:
            columns = {r[1] for r in c.execute("PRAGMA table_info(products)")}
        self.assertIn("custom_color", columns)

    def test_invalid_custom_column_is_rejected(self):
        with self.assertRaises(ValueError):
            self.s.add_custom_product_field(self.admin, "color; DROP TABLE products", "TEXT")

    def test_order_reduces_stock(self):
        product = self.s.products(self.manager)[0]
        before = product["stock"]
        self.s.create_order(self.manager, "Покупатель", product["id"], 1)
        after = self.s.catalog.product(product["id"])["stock"]
        self.assertEqual(after, before - 1)

    def test_order_with_insufficient_stock_does_not_change_stock(self):
        product = self.s.products(self.manager)[0]
        before = product["stock"]
        with self.assertRaises(ValidationError):
            self.s.create_order(self.manager, "Покупатель", product["id"], before + 1)
        after = self.s.catalog.product(product["id"])["stock"]
        self.assertEqual(after, before)

    def test_only_admin_can_manage_users(self):
        with self.assertRaises(AccessDenied):
            self.s.create_user(self.manager, "newuser", "New", "newpassword", "viewer")
        self.s.create_user(self.admin, "newuser", "New", "newpassword", "viewer")

    def test_health_checker(self):
        statuses = [status for status, _ in self.s.health_check(self.admin)]
        self.assertIn("OK", statuses)
        self.assertNotIn("FAIL", statuses)

    def test_audit_records_activity(self):
        self.s.add_product(self.manager, "T-11", "Аудит товар", None, 100, 2)
        entries = self.s.audit_rows(self.admin)
        self.assertTrue(any(row["action"] == "product_created" for row in entries))

    def test_viewer_cannot_open_system_tables(self):
        with self.assertRaises(AccessDenied):
            self.s.table_rows(self.viewer, "users")

    def test_category_manager_is_admin_only(self):
        with self.assertRaises(AccessDenied):
            self.s.add_category(self.manager, "Новая", "Описание")
        self.s.add_category(self.admin, "Новая", "Описание")


if __name__ == "__main__":
    unittest.main()
