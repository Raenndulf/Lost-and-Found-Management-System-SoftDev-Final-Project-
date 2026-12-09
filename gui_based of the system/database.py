"""database.py - ItemRepository: schema and all SQL. No GUI code here."""
import sqlite3

from models import ValidationError, create_item


class DatabaseError(Exception):
    """Base class for database problems."""


class DuplicateItemError(DatabaseError):
    """The item ID already exists."""


class ItemNotFoundError(DatabaseError):
    """No item has that ID."""


SCHEMA = """
CREATE TABLE IF NOT EXISTS items (
    id            TEXT PRIMARY KEY COLLATE NOCASE,
    name          TEXT NOT NULL,
    description   TEXT NOT NULL DEFAULT '',
    location      TEXT NOT NULL DEFAULT '',
    date_reported TEXT NOT NULL,
    status        TEXT NOT NULL CHECK (status IN ('Lost', 'Found', 'Claimed')),
    item_type     TEXT NOT NULL CHECK (item_type IN ('Lost', 'Found'))
);

CREATE TABLE IF NOT EXISTS status_history (
    history_id INTEGER PRIMARY KEY AUTOINCREMENT,
    item_id    TEXT NOT NULL,
    old_status TEXT NOT NULL,
    new_status TEXT NOT NULL,
    changed_at TEXT NOT NULL DEFAULT (datetime('now', 'localtime')),
    FOREIGN KEY (item_id) REFERENCES items (id) ON DELETE CASCADE
);

CREATE TABLE IF NOT EXISTS deleted_items (
    item_id    TEXT NOT NULL,
    name       TEXT NOT NULL,
    history    TEXT NOT NULL,
    deleted_at TEXT NOT NULL DEFAULT (datetime('now', 'localtime'))
);
"""


class ItemRepository:
    """The only class that talks to SQLite."""

    def __init__(self, db_path="lost_and_found.db"):
        try:
            self._conn = sqlite3.connect(db_path)
            self._conn.row_factory = sqlite3.Row
            # SQLite ignores foreign keys unless this is switched on per connection.
            self._conn.execute("PRAGMA foreign_keys = ON")
            self._conn.executescript(SCHEMA)
            # Upgrade databases made by the older version.
            columns = [r["name"] for r in
                       self._conn.execute("PRAGMA table_info(status_history)")]
            if "note" not in columns:
                self._conn.execute("ALTER TABLE status_history "
                                   "ADD COLUMN note TEXT NOT NULL DEFAULT ''")
            self._conn.commit()
        except sqlite3.Error as error:
            raise DatabaseError(f"Could not open database: {error}")

    # ---------- helpers ----------
    @staticmethod
    def _row_to_item(row):
        try:
            return create_item(row["item_type"], row["id"], row["name"],
                               row["description"], row["location"],
                               row["date_reported"], row["status"])
        except ValidationError as error:
            raise DatabaseError(f"Bad record {row['id']}: {error}")

    # ---------- Create ----------
    def add(self, item):
        try:
            self._conn.execute(
                "INSERT INTO items (id, name, description, location, "
                "date_reported, status, item_type) VALUES (?, ?, ?, ?, ?, ?, ?)",
                item.to_row())
            self._conn.commit()
        except sqlite3.IntegrityError as error:
            self._conn.rollback()
            if "UNIQUE" in str(error).upper() or "PRIMARY KEY" in str(error).upper():
                raise DuplicateItemError(f"Item ID already exists: {item.item_id}")
            raise DatabaseError(f"Could not add item: {error}")
        except sqlite3.Error as error:
            self._conn.rollback()
            raise DatabaseError(f"Could not add item: {error}")

    # ---------- Read ----------
    def get_all(self):
        try:
            rows = self._conn.execute(
                "SELECT * FROM items ORDER BY date_reported DESC, id").fetchall()
        except sqlite3.Error as error:
            raise DatabaseError(f"Could not read items: {error}")
        return [self._row_to_item(r) for r in rows]

    def get(self, item_id):
        """Return the Item, or None if the ID does not exist."""
        try:
            row = self._conn.execute(
                "SELECT * FROM items WHERE id = ?", (str(item_id).strip(),)).fetchone()
        except sqlite3.Error as error:
            raise DatabaseError(f"Could not read item: {error}")
        return self._row_to_item(row) if row else None

    def search(self, keyword):
        keyword = str(keyword).strip()
        if not keyword:
            return self.get_all()
        escaped = (keyword.replace("\\", "\\\\")
                          .replace("%", "\\%")
                          .replace("_", "\\_"))
        try:
            rows = self._conn.execute(
                "SELECT * FROM items WHERE id LIKE ?1 ESCAPE '\\' "
                "OR name LIKE ?1 ESCAPE '\\' OR description LIKE ?1 ESCAPE '\\' "
                "OR location LIKE ?1 ESCAPE '\\' "
                "ORDER BY date_reported DESC, id", (f"%{escaped}%",)).fetchall()
        except sqlite3.Error as error:
            raise DatabaseError(f"Could not search items: {error}")
        return [self._row_to_item(r) for r in rows]

    # ---------- Update ----------
    def update_status(self, item_id, new_status, note=""):
        current = self.get(item_id)
        if current is None:
            raise ItemNotFoundError(f"Item ID not found: {item_id}")
        try:
            self._conn.execute("UPDATE items SET status = ? WHERE id = ?",
                               (new_status, current.item_id))
            self._conn.execute(
                "INSERT INTO status_history (item_id, old_status, new_status, note) "
                "VALUES (?, ?, ?, ?)",
                (current.item_id, current.status, new_status, note))
            self._conn.commit()
        except sqlite3.Error as error:
            self._conn.rollback()
            raise DatabaseError(f"Could not update status: {error}")

    def claim_pair(self, first, second, note):
        """Mark two matched items Claimed in one transaction."""
        try:
            for item, other in ((first, second), (second, first)):
                self._conn.execute("UPDATE items SET status = 'Claimed' WHERE id = ?",
                                   (item.item_id,))
                self._conn.execute(
                    "INSERT INTO status_history (item_id, old_status, new_status, note) "
                    "VALUES (?, ?, 'Claimed', ?)",
                    (item.item_id, item.status, f"{note} (matched with {other.item_id})"))
            self._conn.commit()
        except sqlite3.Error as error:
            self._conn.rollback()
            raise DatabaseError(f"Could not claim match: {error}")

    # ---------- Delete ----------
    def delete(self, item_id):
        current = self.get(item_id)
        if current is None:
            raise ItemNotFoundError(f"Item ID not found: {item_id}")
        history = "; ".join(f"{o} -> {n} ({t}) {note}".strip()
                            for o, n, t, note in self.get_history(current.item_id))
        try:
            self._conn.execute(
                "INSERT INTO deleted_items (item_id, name, history) VALUES (?, ?, ?)",
                (current.item_id, current.name, history))
            self._conn.execute("DELETE FROM items WHERE id = ?", (current.item_id,))
            self._conn.commit()
        except sqlite3.Error as error:
            self._conn.rollback()
            raise DatabaseError(f"Could not delete item: {error}")

    # ---------- History ----------
    def get_history(self, item_id):
        """List of (old_status, new_status, changed_at, note), oldest first."""
        try:
            rows = self._conn.execute(
                "SELECT old_status, new_status, changed_at, note FROM status_history "
                "WHERE item_id = ? COLLATE NOCASE ORDER BY history_id",
                (str(item_id).strip(),)).fetchall()
        except sqlite3.Error as error:
            raise DatabaseError(f"Could not read history: {error}")
        return [(r["old_status"], r["new_status"], r["changed_at"], r["note"]) for r in rows]

    # ---------- Edit ----------
    def update_details(self, item):
        try:
            self._conn.execute(
                "UPDATE items SET name = ?, description = ?, location = ? WHERE id = ?",
                (item.name, item.description, item.location, item.item_id))
            self._conn.commit()
        except sqlite3.Error as error:
            self._conn.rollback()
            raise DatabaseError(f"Could not edit item: {error}")

    def used_ids(self):
        """Every ID ever used, including deleted ones."""
        try:
            rows = self._conn.execute(
                "SELECT id FROM items UNION SELECT item_id FROM deleted_items")
            return [r[0] for r in rows]
        except sqlite3.Error as error:
            raise DatabaseError(f"Could not read IDs: {error}")

    def close(self):
        self._conn.close()
