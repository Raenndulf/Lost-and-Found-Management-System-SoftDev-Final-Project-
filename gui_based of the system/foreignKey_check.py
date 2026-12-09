"""Shows why PRAGMA foreign_keys = ON is needed (documentation section 8.4)."""
import sqlite3

from database import SCHEMA

for mode in ("OFF", "ON"):
    db = sqlite3.connect(":memory:")
    db.execute(f"PRAGMA foreign_keys = {mode}")
    db.executescript(SCHEMA)
    db.execute("INSERT INTO items VALUES ('L1','Bag','','','2026-01-01','Lost','Lost')")
    db.execute("INSERT INTO status_history (item_id, old_status, new_status) "
               "VALUES ('L1','Lost','Claimed')")
    db.execute("DELETE FROM items")
    left = db.execute("SELECT COUNT(*) FROM status_history").fetchone()[0]
    print(f"foreign_keys={mode}: history rows left after deleting the item = {left}")
    db.close()
