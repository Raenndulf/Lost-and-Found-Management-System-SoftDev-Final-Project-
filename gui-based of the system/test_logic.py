"""test_logic.py - automated tests T01-T12 (models + SQLite, no GUI).

Run with:  python test_logic.py
"""
import os
import shutil
import tempfile
import unittest

from database import (DatabaseError, DuplicateItemError, ItemNotFoundError,
                      ItemRepository)
from models import FoundItem, Item, LostItem, ValidationError, create_item


class LostAndFoundTests(unittest.TestCase):
    def setUp(self):
        self.folder = tempfile.mkdtemp()
        self.path = os.path.join(self.folder, "test.db")
        self.repo = ItemRepository(self.path)

    def tearDown(self):
        try:
            self.repo.close()
        except Exception:
            pass
        shutil.rmtree(self.folder, ignore_errors=True)

    def add_wallet(self):
        self.repo.add(create_item("Lost", "L001", "Wallet", "Black", "Library",
                                  "2026-11-12"))

    def test_T01_create(self):
        self.add_wallet()
        items = self.repo.get_all()
        self.assertEqual(len(items), 1)
        self.assertIsInstance(items[0], LostItem)
        self.assertEqual(items[0].name, "Wallet")
        self.assertEqual(items[0].status, "Lost")

    def test_T02_duplicate_id_case_insensitive(self):
        self.add_wallet()
        with self.assertRaises(DuplicateItemError):
            self.repo.add(create_item("Lost", "l001", "Phone"))
        self.assertEqual(len(self.repo.get_all()), 1)

    def test_T03_blank_name(self):
        with self.assertRaises(ValidationError):
            create_item("Lost", "L002", "   ")
        self.assertEqual(len(self.repo.get_all()), 0)

    def test_T04_invalid_status_and_date(self):
        with self.assertRaises(ValidationError):
            create_item("Lost", "L003", "Bag", status="Stolen")
        with self.assertRaises(ValidationError):
            create_item("Lost", "L003", "Bag", date_reported="12-11-2026")
        self.assertEqual(len(self.repo.get_all()), 0)

    def test_T05_search(self):
        self.add_wallet()
        self.assertEqual([i.item_id for i in self.repo.search("WALL")], ["L001"])
        self.assertEqual(self.repo.search("Laptop"), [])

    def test_T06_update_and_history(self):
        self.add_wallet()
        self.repo.update_status("l001", "Claimed")
        self.assertEqual(self.repo.get("L001").status, "Claimed")
        history = [(old, new) for old, new, _ in self.repo.get_history("L001")]
        self.assertEqual(history, [("Lost", "Claimed")])

    def test_T07_missing_id(self):
        with self.assertRaises(ItemNotFoundError):
            self.repo.update_status("NOPE", "Claimed")
        with self.assertRaises(ItemNotFoundError):
            self.repo.delete("NOPE")

    def test_T08_delete_cascades_history(self):
        self.add_wallet()
        self.repo.update_status("L001", "Claimed")
        self.repo.delete("L001")
        self.assertIsNone(self.repo.get("L001"))
        self.assertEqual(self.repo.get_history("L001"), [])

    def test_T09_rollback_on_failure(self):
        self.add_wallet()
        self.repo._conn.execute("DROP TABLE status_history")
        self.repo._conn.commit()
        with self.assertRaises(DatabaseError):
            self.repo.update_status("L001", "Claimed")
        self.assertEqual(self.repo.get("L001").status, "Lost")

    def test_T10_persistence(self):
        self.add_wallet()
        self.repo.close()
        self.repo = ItemRepository(self.path)
        self.assertEqual(self.repo.get("L001").name, "Wallet")

    def test_T11_parameterized_sql(self):
        evil = "x'); DROP TABLE items;--"
        self.repo.add(create_item("Lost", "L9", evil))
        self.assertEqual(self.repo.get("L9").name, evil)
        self.assertEqual(len(self.repo.get_all()), 1)
        table = self.repo._conn.execute(
            "SELECT name FROM sqlite_master WHERE name = 'items'").fetchone()
        self.assertIsNotNone(table)

    def test_T12_polymorphism_and_abstract(self):
        lost = create_item("Lost", "A1", "Bag", location="Gym")
        found = create_item("Found", "A2", "Bag", location="Gym")
        self.assertIsInstance(found, FoundItem)
        self.assertNotEqual(lost.summary(), found.summary())
        self.assertNotEqual(lost.next_action(), found.next_action())
        with self.assertRaises(TypeError):
            Item("A3", "Bag")


if __name__ == "__main__":
    unittest.main(verbosity=2)
