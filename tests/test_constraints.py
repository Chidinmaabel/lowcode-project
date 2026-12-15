"""Constraint tests for the Customer Enquiry Tracker database.

Every test builds a fresh temporary database from the files in schema/
(run in number order) and never touches app.db or enquiries.db.

Each "bad data" test tries to put wrong data in and checks that the
database REJECTS it, and that nothing was saved.
"""
import os
import sqlite3
import sys
import tempfile
import unittest
from pathlib import Path

# ---------------------------------------------------------------------------
# Find the project folders, wherever tests/ sits (next to schema/ and db.py,
# or next to an enquiry_tracker/ folder that holds db.py).
# ---------------------------------------------------------------------------
TESTS_DIR = Path(__file__).resolve().parent
PROJECT_DIR = TESTS_DIR.parent


def find_folder_containing(name):
    """Return the first likely project folder that contains `name`."""
    candidates = [PROJECT_DIR, PROJECT_DIR / "enquiry_tracker", PROJECT_DIR.parent]
    for folder in candidates:
        if (folder / name).exists():
            return folder
    raise FileNotFoundError(f"Could not find '{name}' near {PROJECT_DIR}")


SCHEMA_DIR = find_folder_containing("schema") / "schema"
sys.path.insert(0, str(find_folder_containing("db.py")))

import db  # noqa: E402  (must come after the sys.path line above)


class ConstraintTests(unittest.TestCase):
    def setUp(self):
        # A fresh, empty database file in a temporary folder for every test.
        temp_dir = tempfile.TemporaryDirectory()
        self.addCleanup(temp_dir.cleanup)
        self.db_file = os.path.join(temp_dir.name, "test.db")

        # db.get_connection() reads the file name from DATABASE_PATH, so this
        # points it at the temporary file instead of app.db.
        old_value = os.environ.get("DATABASE_PATH")
        os.environ["DATABASE_PATH"] = self.db_file
        self.addCleanup(self.restore_database_path, old_value)

        self.conn = db.get_connection()
        self.addCleanup(self.conn.close)
        self.apply_schema(self.conn)

    @staticmethod
    def restore_database_path(old_value):
        if old_value is None:
            os.environ.pop("DATABASE_PATH", None)
        else:
            os.environ["DATABASE_PATH"] = old_value

    def apply_schema(self, conn):
        """Run every .sql file in schema/ in number order."""
        files = sorted(SCHEMA_DIR.glob("*.sql"))
        if not files:
            self.fail(f"No .sql files found in {SCHEMA_DIR}")
        for sql_file in files:
            conn.executescript(sql_file.read_text(encoding="utf-8"))

    # ----- small helpers (all values go in through ? placeholders) -----

    def insert_customer(self, conn=None, name="Sam Murphy", phone="087 123 4567",
                        email=None, customer_id=None):
        """Insert a customer and return its id. customer_id=None lets SQLite choose."""
        conn = conn or self.conn
        cursor = conn.execute(
            "INSERT INTO customer (id, name, phone, email) VALUES (?, ?, ?, ?)",
            (customer_id, name, phone, email),
        )
        return cursor.lastrowid

    def insert_enquiry(self, customer_id, status="New"):
        cursor = self.conn.execute(
            "INSERT INTO enquiry (customer_id, service_type, status) VALUES (?, ?, ?)",
            (customer_id, "Interior painting", status),
        )
        return cursor.lastrowid

    def count_customers(self):
        return self.conn.execute("SELECT COUNT(*) FROM customer").fetchone()[0]

    def count_enquiries(self):
        return self.conn.execute("SELECT COUNT(*) FROM enquiry").fetchone()[0]

    # ----- the tests -----

    def test_duplicate_primary_key_is_rejected(self):
        # The schema has no UNIQUE column apart from the primary keys
        # (phone and email are deliberately NOT unique), so this test uses
        # a duplicate primary key instead.
        self.insert_customer(customer_id=1)
        with self.assertRaisesRegex(sqlite3.IntegrityError, "UNIQUE|PRIMARY KEY"):
            self.insert_customer(name="Alex Byrne", phone="086 555 0101", customer_id=1)
        self.assertEqual(self.count_customers(), 1)

    def test_check_rules_reject_bad_values(self):
        customer_id = self.insert_customer()
        bad_inserts = {
            "customer name is spaces only": (
                "INSERT INTO customer (name, phone) VALUES (?, ?)",
                ("   ", "087 111 2222"),
            ),
            "customer name is 101 characters": (
                "INSERT INTO customer (name, phone) VALUES (?, ?)",
                ("a" * 101, "087 111 2222"),
            ),
            "customer has neither phone nor email": (
                "INSERT INTO customer (name, phone, email) VALUES (?, ?, ?)",
                ("Pat Doyle", None, None),
            ),
            "enquiry status is not one of the five allowed": (
                "INSERT INTO enquiry (customer_id, status) VALUES (?, ?)",
                (customer_id, "Pending"),
            ),
        }
        for label, (sql, values) in bad_inserts.items():
            with self.subTest(label):
                with self.assertRaisesRegex(sqlite3.IntegrityError, "CHECK"):
                    self.conn.execute(sql, values)
        # Only the one good customer was saved; no bad row got in.
        self.assertEqual(self.count_customers(), 1)
        self.assertEqual(self.count_enquiries(), 0)

    def test_missing_required_values_are_rejected(self):
        customer_id = self.insert_customer()
        with self.subTest("customer without a name"):
            with self.assertRaisesRegex(sqlite3.IntegrityError, "NOT NULL"):
                self.conn.execute(
                    "INSERT INTO customer (name, phone) VALUES (?, ?)",
                    (None, "087 111 2222"),
                )
        with self.subTest("enquiry without a customer"):
            with self.assertRaisesRegex(sqlite3.IntegrityError, "NOT NULL"):
                self.conn.execute(
                    "INSERT INTO enquiry (customer_id, service_type) VALUES (?, ?)",
                    (None, "Gutter repair"),
                )
        self.assertEqual(self.count_customers(), 1)
        self.assertEqual(self.count_enquiries(), 0)

    def test_enquiry_for_a_customer_that_does_not_exist_is_rejected(self):
        # Proves db.get_connection() switched foreign keys on.
        self.assertEqual(self.conn.execute("PRAGMA foreign_keys").fetchone()[0], 1)
        with self.assertRaisesRegex(sqlite3.IntegrityError, "FOREIGN KEY"):
            self.insert_enquiry(customer_id=999)
        self.assertEqual(self.count_enquiries(), 0)

    def test_delete_rule_restrict_blocks_deleting_a_customer_with_enquiries(self):
        customer_id = self.insert_customer()
        enquiry_id = self.insert_enquiry(customer_id)

        with self.assertRaisesRegex(sqlite3.IntegrityError, "FOREIGN KEY"):
            self.conn.execute("DELETE FROM customer WHERE id = ?", (customer_id,))
        # Both rows are still there.
        self.assertEqual(self.count_customers(), 1)
        self.assertEqual(self.count_enquiries(), 1)

        # Once the enquiry has been dealt with, the delete is allowed.
        self.conn.execute("DELETE FROM enquiry WHERE id = ?", (enquiry_id,))
        self.conn.execute("DELETE FROM customer WHERE id = ?", (customer_id,))
        self.assertEqual(self.count_customers(), 0)

    def test_saved_records_survive_closing_and_reopening_the_file(self):
        customer_id = self.insert_customer(name="Sam Murphy")
        self.insert_enquiry(customer_id)
        self.conn.commit()
        self.conn.close()

        reopened = db.get_connection()  # same file, a brand-new connection
        self.addCleanup(reopened.close)
        row = reopened.execute(
            "SELECT customer.name, enquiry.service_type "
            "FROM enquiry JOIN customer ON customer.id = enquiry.customer_id"
        ).fetchone()
        self.assertIsNotNone(row)
        self.assertEqual(row["name"], "Sam Murphy")
        self.assertEqual(row["service_type"], "Interior painting")

    def test_asking_for_an_id_that_does_not_exist_returns_none(self):
        self.assertIsNone(db.get_customer(self.conn, 999))
        self.assertIsNone(db.get_enquiry(self.conn, 999))


if __name__ == "__main__":
    unittest.main()
