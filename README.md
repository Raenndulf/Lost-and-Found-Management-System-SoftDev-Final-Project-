# Lost and Found Management System (OOP + SQLite + PyQt Edition)

## 1. Project Information

| Field | Details |
|---|---|
| Project title | Lost and Found Management System |
| Student name | Renier John Dulfo |
| Course | CS 26 – Software Development |
| Python version | 3.12 |
| SQLite version | 3.45.1 |
| GUI toolkit | PyQt5 |
| Base project | Exam 2 console program (lists, tuples, dictionaries, JSON file) |

---

## 2. System Overview and Objectives

### 2.1 Problem and users

Schools and universities handle many lost belongings such as wallets, ID cards, phones and bags. Tracking them by memory or on paper makes it hard to search for an item or tell whether it has already been returned. The system gives **school staff and student helpers** one place to record every report, search it, and track whether the item is still lost, found, or already claimed.

### 2.2 What changed from Exam 2

Exam 2 was a console program that stored dictionaries in a JSON file. Exam 3 keeps the same idea and the same three statuses (Lost, Found, Claimed), but rebuilds it in three ways:

| Concern | Exam 2 | Exam 3 |
|---|---|---|
| Data model | Plain dictionaries | Classes (`Item`, `LostItem`, `FoundItem`) |
| Storage | JSON file | SQLite database (`lost_and_found.db`) |
| Interface | Text menu with `input()` | PyQt5 window with forms, buttons, and a table |

### 2.3 Objectives

1. Represent lost and found reports as objects, using encapsulation, inheritance and polymorphism instead of loose dictionaries.
2. Store records in a SQLite database with constraints so that bad or duplicate data cannot be saved.
3. Provide a PyQt window where a user can add, view, search, update and delete records without typing commands.
4. Keep an audit trail of every status change so staff can see when an item was claimed.
5. Report errors (empty name, duplicate ID, nothing selected) to the user in a dialog instead of crashing.

### 2.4 Input–Process–Output

| Stage | Description |
|---|---|
| **Input** | Item ID, name, description, location, date reported, report type (Lost/Found), new status, search keyword |
| **Process** | The GUI collects the input → `ItemManager` builds and validates an item object → `ItemRepository` runs parameterized SQL in SQLite |
| **Output** | Updated table of records, search results, status-bar messages, error dialogs, and rows in the `status_history` table |

### 2.5 Functional requirements

| ID | Requirement | Status |
|---|---|---|
| FR1 | Add a Lost or Found report with ID, name, description, location, date | Completed |
| FR2 | Auto-number a blank ID; reject a missing name, bad or future dates, invalid statuses and duplicate IDs (case-insensitive) | Completed |
| FR3 | View all records in a table | Completed |
| FR4 | Search by ID, name, description or location (partial, case-insensitive) | Completed |
| FR5 | Update an item's status and log the change | Completed |
| FR6 | Delete a record after confirmation | Completed |
| FR7 | Keep records after the program closes | Completed |
| FR8 | Show a status-history view in the GUI | Completed (View History button) |
| FR9 | Import the old Exam 2 JSON records | *Not yet implemented* |
| FR10 | User login, image upload, match notifications | *Not yet implemented* (future enhancement) |
| FR11 | Edit details; follow status rules (Lost → Found or Claimed, Found → Claimed, Claimed is final); require claim details; keep history of deleted items | Completed |

### 2.6 Project structure

```text
lost_and_found_app/
├── main.py            # starts QApplication and connects the layers
├── gui.py             # PyQt5 MainWindow (forms, table, slots)
├── item_manager.py    # business logic between GUI and database
├── database.py        # ItemRepository: schema + all SQL
├── models.py          # Item, LostItem, FoundItem, validation
├── fk_check.py        # foreign key check (section 8.4)
├── test_logic.py      # automated tests for models + database
├── lost_and_found.db  # created automatically on first run
└── screenshots/       # evidence images for the PDF
```

Each file has one job. The GUI never writes SQL, and the database layer never touches widgets, which keeps each part easy to test and change.

---

## 3. Functional Requirements and Workflow

### 3.1 Complete transaction: reporting a lost wallet

1. The user types `L001` as the ID, `Wallet` as the name, a description, a location, picks the date, and chooses **Lost** in the *Report Type* box.
2. The user clicks **Add Item**. The `clicked` signal calls `MainWindow.on_add_clicked`.
3. `on_add_clicked` reads the widgets and calls `ItemManager.add_item("Lost", "L001", "Wallet", ...)`.
4. `ItemManager` calls `create_item(...)`, which picks the `LostItem` class and runs the constructor. Each attribute passes through its property setter, so a blank name or bad date raises `ValidationError` here.
5. `ItemManager` passes the object to `ItemRepository.add(item)`, which runs the parameterized `INSERT` and calls `commit()`.
6. If the ID already exists, SQLite raises `IntegrityError`; the repository calls `rollback()` and raises `DuplicateItemError`.
7. On success, the GUI shows `Item added: [LOST] Wallet - last seen at ...` in the status bar, clears the form, and reloads the table from the database.
8. On failure, the GUI shows a warning dialog with the error message and keeps the typed data so the user can fix it.

### 3.2 Flow of every user action

```text
User action → PyQt signal → slot in MainWindow → ItemManager (validation)
            → ItemRepository (SQL + commit/rollback) → SQLite file
            → result or exception → GUI feedback (table, status bar, dialog)
```

---

## 4. OOP Design

### 4.1 Classes, Attributes, and Methods

```text
            ┌──────────────────────────┐
            │ Item  (abstract, ABC)    │
            │ - _item_id, _name,       │
            │   _description,          │
            │   _location,             │
            │   _date_reported,        │
            │   _status                │
            │ + summary()   «abstract» │
            │ + next_action() «abstract»│
            │ + to_row()               │
            └────────────┬─────────────┘
                 inherits│
          ┌──────────────┴─────────────┐
   ┌──────┴───────┐             ┌──────┴───────┐
   │  LostItem    │             │  FoundItem   │
   │ item_type=Lost│            │ item_type=Found│
   └──────────────┘             └──────────────┘

   ItemManager ──uses──▶ ItemRepository ──stores/reads──▶ Item objects
   MainWindow  ──uses──▶ ItemManager
```

| Class | Responsibility | Key attributes | Key methods |
|---|---|---|---|
| `Item` (abstract) | Holds and validates the data shared by every report | `_item_id`, `_name`, `_description`, `_location`, `_date_reported`, `_status`, `item_type`, `default_status` | property getters/setters, `to_row()`, abstract `summary()` and `next_action()` |
| `LostItem` | A report made by an owner who lost something | `item_type = "Lost"`, `default_status = "Lost"` | `summary()`, `next_action()` |
| `FoundItem` | A report made by someone who found something | `item_type = "Found"`, `default_status = "Found"` | `summary()`, `next_action()` |
| `ValidationError` | Signals that data broke a business rule | — | — |
| `ItemRepository` | The only class that talks to SQLite | `_conn` (connection) | `add`, `get_all`, `get`, `search`, `update_status`, `delete`, `get_history`, `close` |
| `ItemManager` | Business logic between GUI and database | `_repo` | `add_item`, `list_items`, `search_items`, `change_status`, `delete_item` |
| `MainWindow` | The PyQt screen and its event handlers | `manager`, input widgets, `table` | `on_add_clicked`, `on_update_clicked`, `on_delete_clicked`, `on_search_clicked`, `refresh_table` |

Why these classes exist: `Item` replaces the Exam 2 dictionary so that the rules (name required, valid date, valid status) live in one place and cannot be skipped. The Lost/Found split exists because the two reports lead to different follow-up work. `ItemRepository` isolates SQL so a change to the database does not affect the GUI. `ItemManager` sits in between so the GUI can stay thin.

### 4.2 Encapsulation, Inheritance, and Polymorphism

**Objects and constructors.** An object is created by calling a class constructor. `Item.__init__` assigns each value through a property, so validation runs at creation time:

```python
def __init__(self, item_id, name, description="", location="",
             date_reported=None, status=None):
    # Every assignment goes through a property setter, so validation always runs.
    self.item_id = item_id
    self.name = name
    self.description = description
    self.location = location
    self.date_reported = date_reported or date.today().isoformat()
    self.status = status or self.default_status
```

**Encapsulation.** The real data is stored in underscore-prefixed attributes (`_name`, `_status`, ...). Other code reads and writes them through properties, which can reject bad values:

```python
@name.setter
def name(self, value):
    value = str(value).strip()
    if not value:
        raise ValidationError("Item name is required")
    self._name = value
```

Python does not truly block access to `_name`, so this is encapsulation by convention. It still guarantees that normal code (the GUI, the manager, and the repository) cannot create an item with an empty name or an invalid status.

**Inheritance.** `LostItem` and `FoundItem` inherit all fields, validation and `to_row()` from `Item`, and only change what differs:

```python
class LostItem(Item):
    """An item that its owner has reported as missing."""

    item_type = "Lost"
    default_status = "Lost"
```

**Polymorphism.** `Item` declares `summary()` and `next_action()` as abstract methods. Each subclass overrides them, so calling `item.summary()` produces different text depending on the real class, and the caller does not need an `if` statement:

```python
# LostItem
def summary(self):
    return f"[LOST] {self.name} - last seen at {self.location or 'unknown location'} on {self.date_reported}"

# FoundItem
def summary(self):
    return f"[FOUND] {self.name} - found at {self.location or 'unknown location'} on {self.date_reported}"
```

The GUI uses this when it shows `item.summary()` in the status bar after an add. Because `Item` is abstract, `Item("A3", "Bag")` raises `TypeError` (verified in test T12).

**Factory function.** `create_item(item_type, ...)` looks up the right subclass in the `ITEM_CLASSES` dictionary. The repository uses the same function to turn database rows back into the correct subclass, so an item stored as `Found` comes back as a `FoundItem`.

**Collaboration in a real operation.** See section 3.1: `MainWindow` → `ItemManager.add_item` → `create_item` → `LostItem.__init__` (validation) → `ItemRepository.add` (SQL) → SQLite.

---

## 5. SQLite Database Design

### 5.1 Tables and Relationships

The database file is `lost_and_found.db`, created automatically by `ItemRepository.__init__` the first time the program runs. Two tables are used:

```sql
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
```

A third table, `deleted_items` (`item_id`, `name`, `history`, `deleted_at`), keeps a record of deletions, and `status_history` has a `note` column for claim details.

**`items`**

| Column | Type | Constraint | Purpose |
|---|---|---|---|
| `id` | TEXT | PRIMARY KEY, `COLLATE NOCASE` | User-entered ID; `L001` and `l001` count as the same ID |
| `name` | TEXT | NOT NULL | Item name |
| `description` | TEXT | NOT NULL, default `''` | Details such as color or brand |
| `location` | TEXT | NOT NULL, default `''` | Where it was lost or found |
| `date_reported` | TEXT | NOT NULL | Date in `YYYY-MM-DD` format |
| `status` | TEXT | NOT NULL, CHECK in (Lost, Found, Claimed) | Current state |
| `item_type` | TEXT | NOT NULL, CHECK in (Lost, Found) | Decides whether the row loads as a `LostItem` or `FoundItem` |

**`status_history`**

| Column | Type | Constraint | Purpose |
|---|---|---|---|
| `history_id` | INTEGER | PRIMARY KEY AUTOINCREMENT | Row number |
| `item_id` | TEXT | NOT NULL, FOREIGN KEY → `items.id`, ON DELETE CASCADE | Which item changed |
| `old_status` / `new_status` | TEXT | NOT NULL | Before and after |
| `changed_at` | TEXT | NOT NULL, default current local time | When the change happened |

**Relationship:** one item has zero or many history rows (one-to-many).

```text
┌────────────────────┐ 1        0..* ┌──────────────────────┐
│ items              │───────────────│ status_history       │
│ PK id              │  item_id (FK) │ PK history_id        │
│ name, description… │               │ item_id, old/new     │
└────────────────────┘               │ changed_at           │
                                      └──────────────────────┘
```

The two layers of defense are intentional: the Python setters reject bad data first for friendly error messages, and the `CHECK`, `NOT NULL` and `PRIMARY KEY` constraints protect the database even if some other code writes to it.

### 5.2 CRUD Operations and Transactions

All SQL is **parameterized** (`?` placeholders). User text is never concatenated into SQL.

| Operation | Repository method | SQL |
|---|---|---|
| **Create** | `add(item)` | `INSERT INTO items (id, name, description, location, date_reported, status, item_type) VALUES (?, ?, ?, ?, ?, ?, ?)` |
| **Read (all)** | `get_all()` | `SELECT * FROM items ORDER BY date_reported DESC, id` |
| **Read (one)** | `get(item_id)` | `SELECT * FROM items WHERE id = ?` |
| **Read (search)** | `search(keyword)` | `SELECT * FROM items WHERE name LIKE ? ESCAPE '\' ORDER BY date_reported DESC, id` |
| **Update** | `update_status(item_id, new_status)` | `UPDATE items SET status = ? WHERE id = ?` followed by `INSERT INTO status_history (item_id, old_status, new_status) VALUES (?, ?, ?)` |
| **Delete** | `delete(item_id)` | `DELETE FROM items WHERE id = ?` |

**Connection management.** One connection is opened in `ItemRepository.__init__` and closed by `close()` when the window closes (called from `main.py`). `row_factory = sqlite3.Row` lets the code read columns by name. The connection runs `PRAGMA foreign_keys = ON`, because SQLite ignores foreign keys unless this is switched on for each connection (see the debugging investigation in section 8.4).

**Commit and rollback.** Every write follows the same pattern. The update is the most important because it runs two statements that must succeed together:

```python
try:
    self._conn.execute("UPDATE items SET status = ? WHERE id = ?", (new_status, item_id))
    self._conn.execute(
        "INSERT INTO status_history (item_id, old_status, new_status) VALUES (?, ?, ?)",
        (current.item_id, current.status, new_status))
    self._conn.commit()
except sqlite3.Error as error:
    self._conn.rollback()
    raise DatabaseError(f"Could not update status: {error}")
```

If the history insert fails, `rollback()` also undoes the status change, so the table never says "Claimed" without a history record (test T09).

**Search escaping.** `%` and `_` are wildcards in `LIKE`. The repository escapes them first so that searching for `50%` looks for the literal text.

**Error handling.** `sqlite3.IntegrityError` for a repeated primary key becomes `DuplicateItemError`; other `sqlite3.Error` cases become `DatabaseError`; a missing ID becomes `ItemNotFoundError`. All three inherit from `DatabaseError`, so the GUI can catch them in one `except` clause and show a dialog.

---

## 6. PyQt GUI Design and Integration

### 6.1 Screen

The application has **one main window** (`MainWindow`, a `QMainWindow`) so every operation is visible at once.

| Area | Widgets | Purpose |
|---|---|---|
| New Report (form) | `QLineEdit` ×4 (ID, name, description, location), `QDateEdit` with calendar popup, `QComboBox` (Lost/Found), `QPushButton` Add Item, Clear Form | Create records |
| Selected Record | `QLabel`, `QComboBox` of statuses, `QPushButton` Update Status, Delete Item | Update or delete the highlighted row |
| Search bar | `QLineEdit`, `QPushButton` Search, Show All | Read/filter records |
| Records tables | `QTabWidget` with two tabs (Active Reports, Claimed Items), each a `QTableWidget`, 7 columns, read-only, whole-row single selection | Display data |
| Status bar | `QStatusBar` | One-line feedback after each action |

**Layout.** Group boxes and `QFormLayout`, `QHBoxLayout` and `QVBoxLayout` are nested instead of using fixed coordinates, so the window can be resized.

### 6.2 Signals and slots

```python
self.add_button.clicked.connect(self.on_add_clicked)
self.update_button.clicked.connect(self.on_update_clicked)
self.delete_button.clicked.connect(self.on_delete_clicked)
self.search_button.clicked.connect(self.on_search_clicked)
self.search_input.returnPressed.connect(self.on_search_clicked)
self.table.itemSelectionChanged.connect(self.on_selection_changed)
```

| Signal | Slot | Effect |
|---|---|---|
| `add_button.clicked` | `on_add_clicked` | Create flow (section 3.1) |
| `update_button.clicked` | `on_update_clicked` | Change status of the selected row |
| `delete_button.clicked` | `on_delete_clicked` | Ask for confirmation, then delete |
| `search_button.clicked`, `search_input.returnPressed` | `on_search_clicked` | Filter the table (Enter key also works) |
| `show_all_button.clicked` | `on_show_all_clicked` | Clear search and reload |
| `table.itemSelectionChanged` | `on_selection_changed` | Show the selected ID and preselect its current status |

### 6.3 Input validation and user feedback

* **Form data:** validated in `Item` setters. The date is picked from a `QDateEdit`, so a badly formatted date is prevented by the widget itself.
* **Nothing selected:** `on_update_clicked` and `on_delete_clicked` check `selected_id()` and show "Select a record in the table first."
* **Delete:** `QMessageBox.question` asks for confirmation before running `DELETE`.
* **Errors:** `ValidationError` and `DatabaseError` are caught in each slot and shown with `QMessageBox.warning` and in the status bar, so no traceback reaches the user. This fixes the Exam 2 defect where an uncaught `ValueError` ended the program.

```python
try:
    item = self.manager.add_item(...)
except (ValidationError, DatabaseError) as error:
    self.show_error("Could not add item", error)
    return
```

### 6.4 Screenshots

Screenshots are stored in `screenshots/` and compiled into `CS26_Exam3_Dulfo.pdf`.

| Figure | File | What it shows |
|---|---|---|
| Fig. 1 | `screenshots/01_main_window.png` | Main window on first launch |
| Fig. 2 | `screenshots/02_add_item.png` | Form filled in before clicking Add Item |
| Fig. 3 | `screenshots/03_table_after_add.png` | Table and status-bar message after a successful add |
| Fig. 4 | `screenshots/04_duplicate_error.png` | Duplicate-ID warning dialog |
| Fig. 5 | `screenshots/05_search.png` | Search results for a keyword |
| Fig. 6 | `screenshots/06_update_status.png` | Status changed to Claimed |
| Fig. 7 | `screenshots/07_delete_confirm.png` | Delete confirmation dialog |
| Fig. 8 | `screenshots/08_logic_tests.png` | Terminal output of `python test_logic.py` |

![Main window](screenshots/01_main_window.png)

---

## 7. Implemented Functions

| Function | Where | What it does |
|---|---|---|
| Add item | `ItemManager.add_item` → `ItemRepository.add` | Builds and validates an object, then inserts it |
| View items | `ItemManager.list_items` → `get_all`, `MainWindow.refresh_table` | Loads all rows and fills the table |
| Search item | `ItemManager.search_items` → `search` | Partial, case-insensitive name search; blank keyword returns everything |
| Update status | `ItemManager.change_status` → `update_status` | Validates the status, updates the row, writes history |
| Delete item | `ItemManager.delete_item` → `delete` | Removes the row; history rows are removed by `ON DELETE CASCADE` |
| Status history | `ItemRepository.get_history` | Returns old/new status and time for an item (code only; no GUI view yet) |

**Validation rules**

| Rule | Where enforced | How the user sees it |
|---|---|---|
| ID and name required | `Item` setters | Warning dialog "Item ID is required" / "Item name is required" |
| Date must be `YYYY-MM-DD` | `Item.date_reported` setter | Warning dialog (the date picker normally prevents this) |
| Status must be Lost, Found or Claimed | `Item.status` setter and `CHECK` constraint | Warning dialog "Invalid item status" |
| ID must be unique, ignoring case | `PRIMARY KEY … COLLATE NOCASE` | Warning dialog "Item ID already exists" |
| Record must exist for update/delete | `ItemNotFoundError` | Warning dialog "Item ID not found" |

---

## 8. Testing, Debugging, and Results

### 8.1 How the tests were run

* **T01–T12** are automated unit tests in `test_logic.py`. They use a temporary SQLite file, so they exercise the real classes and real SQL without needing the GUI. Command: `python test_logic.py`. Observed output: **`Ran 18 tests` / `OK`** (Python 3.12.3, SQLite 3.45.1).
* **G01–G09** are manual tests of the PyQt window. They must be run on a desktop and recorded with screenshots, because a GUI cannot be driven from a text-only environment. Their actual results are left blank until they are run.

### 8.2 Automated test cases (logic, OOP and SQLite)

| Test ID | Feature | Input / precondition | Expected result | Observed actual result | Status | Evidence |
|---|---|---|---|---|---|---|
| T01 | Create | Add Lost item `L001`, Wallet, 2026-11-12 | Row saved; reloads as `LostItem` with status Lost; 1 row | Matched: `LostItem`, name Wallet, status Lost, 1 row | Pass | Fig. 8 |
| T02 | Duplicate ID | `L001` exists; add `l001` (different case) | `DuplicateItemError`; still 1 row | Error raised; 1 row remained | Pass | Fig. 8 |
| T03 | Validation | Name is only spaces | `ValidationError`; 0 rows | Error raised; 0 rows | Pass | Fig. 8 |
| T04 | Validation / boundary | Status `Stolen`; date `12-11-2026` | `ValidationError` for each; 0 rows | Both raised; 0 rows | Pass | Fig. 8 |
| T05 | Search | `L001` Wallet exists; search `WALL`, then `Laptop` | `WALL` → `L001`; `Laptop` → empty list | `['L001']` then `[]` | Pass | Fig. 8 |
| T06 | Update + history | Change `l001` to `claimed` | Status Claimed; one history row (Lost → Claimed) | Status Claimed; history `[('Lost','Claimed')]` | Pass | Fig. 8 |
| T07 | Missing ID | Update and delete ID `NOPE` | `ItemNotFoundError` each time | Both raised | Pass | Fig. 8 |
| T08 | Delete + cascade | Item with one history row; delete item | Item gone; history rows gone | Item `None`; history `[]` | Pass | Fig. 8 |
| T09 | Rollback | Drop `status_history`, then update status | `DatabaseError`; status unchanged | Error raised; status still Lost | Pass | Fig. 8 |
| T10 | Persistence | Add, close connection, reopen file | Record still present | Name Wallet found after reopen | Pass | Fig. 8 |
| T11 | Parameterized SQL | Name `x'); DROP TABLE items;--` | Stored as plain text; table intact | Name stored exactly; 1 row; table intact | Pass | Fig. 8 |
| T12 | Polymorphism / abstract class | Compare `LostItem` and `FoundItem` methods; instantiate `Item` | Different text from each subclass; `Item(...)` raises `TypeError` | Texts differed; `TypeError` raised | Pass | Fig. 8 |

Added tests (all passed): T13 status rules and required claim details, T14 future date rejected, T15 auto ID not reused after delete, T16 edit and wider search, T17 history kept after delete, T18 matching Lost and Found reports and claiming both.

### 8.3 Manual GUI test cases (to be completed after running the application)

Replace each "Not yet run" with what you actually see, set the status honestly, and attach the matching screenshot.

| Test ID | Feature | Input / precondition | Expected result | Observed actual result | Status | Evidence |
|---|---|---|---|---|---|---|
| G01 | Launch | Run `python main.py` with no database file | Window opens; empty table; `lost_and_found.db` created | Not yet run | Pending | Fig. 1 |
| G02 | Add via form | ID `L001`, name Wallet, type Lost, click Add Item | Row appears; form clears; status bar shows `Item added: [LOST] Wallet…` | Not yet run | Pending | Fig. 2, 3 |
| G03 | Duplicate ID in GUI | Add `L001` again | Warning dialog "Item ID already exists"; table unchanged | Not yet run | Pending | Fig. 4 |
| G04 | Empty name | Leave name blank, click Add Item | Warning dialog "Item name is required" | Not yet run | Pending | — |
| G05 | Search | Type `wal`, press Enter | Only matching rows shown; status bar shows count | Not yet run | Pending | Fig. 5 |
| G06 | Update status | Select `L001`, choose Claimed, click Update Status | Table shows Claimed | Not yet run | Pending | Fig. 6 |
| G07 | Nothing selected | Open the window with no row selected | Update, Edit, History and Delete buttons are disabled | Not yet run | Pending | — |
| G08 | Delete with confirmation | Select `L001`, click Delete Item, answer No, then Yes | No → nothing changes; Yes → row removed | Not yet run | Pending | Fig. 7 |
| G09 | Persistence | Close the window and run again | Remaining records still listed | Not yet run | Pending | — |

### 8.4 Debugging / verification investigation: does `ON DELETE CASCADE` really work?

**Why I checked.** The schema relies on `ON DELETE CASCADE` so that deleting an item also removes its history. I had read that SQLite does not enforce foreign keys unless asked, so I wanted evidence instead of assuming it worked.

**What I checked.** I wrote a short script (`fk_check.py`) that creates the schema twice in memory, once with `PRAGMA foreign_keys = OFF` and once with `ON`. Each time it inserts one item and one history row, deletes the item, and counts the remaining history rows.

**Evidence.**

```text
foreign_keys=OFF: history rows left after deleting the item = 1
foreign_keys=ON: history rows left after deleting the item = 0
```

**Finding.** No defect was present in the final code, because `ItemRepository.__init__` already runs `PRAGMA foreign_keys = ON`. The investigation shows that this line is necessary: without it the foreign key is silently ignored and orphaned history rows would stay in the database forever.

**Retest.** Test T08 (delete cascades history) passes with the pragma in place. This is a verification investigation, not a bug I hit in my own code.

**Lesson carried over from Exam 2.** In Exam 2, `add_item` raised `ValueError` for duplicates but `add_option` did not catch it, so the program crashed. In Exam 3 each GUI slot catches `ValidationError` and `DatabaseError`, and tests T02 and G03 cover that path.

---

## 9. Conclusion and Limitations

### 9.1 Objectives achieved

* **Objective 1 (OOP):** achieved. Items are objects with validated properties, an abstract base class, two subclasses and polymorphic methods.
* **Objective 2 (SQLite):** achieved. Two related tables with constraints, parameterized CRUD, commit/rollback, and tested persistence.
* **Objective 3 (PyQt GUI):** the window is implemented. Its behavior is recorded in G01–G09, which are pending until the manual tests are run.
* **Objective 4 (history):** achieved at the database level. History is written and tested, but there is no screen for it yet.
* **Objective 5 (error reporting):** achieved in code through dialogs in every slot; to be confirmed by G03, G04 and G07.

### 9.2 Limitations

* Deleted records are kept in the database but not shown in the GUI.
* A status set to Claimed by mistake cannot be undone in the GUI.
* Python properties do not make attributes truly private.
* There is a single-user, single-window design with no login.
* Old Exam 2 JSON records are not imported.
* The GUI has been verified only by manual tests, not by automated GUI tests.

### 9.3 Future enhancements (not yet implemented)

Deleted-records view, JSON import, user login, image uploads, and match notifications.

The **Find Match** button suggests open reports of the opposite type that share a name word or location; staff confirm the match, and both are marked Claimed in one transaction.

---

## 10. References

* Python Software Foundation. *sqlite3 — DB-API 2.0 interface for SQLite databases.* https://docs.python.org/3/library/sqlite3.html
* Python Software Foundation. *abc — Abstract Base Classes.* https://docs.python.org/3/library/abc.html
* SQLite. *Foreign Key Support.* https://www.sqlite.org/foreignkeys.html
* Riverbank Computing. *PyQt5 Reference Guide.* https://www.riverbankcomputing.com/static/Docs/PyQt5/
* Own previous work: *Lost and Found Management System*, CS 26 Exam 2.

### Acknowledgement

I used Claude (an AI assistant by Anthropic) to help build the program structure and draft this document, and I ran and reviewed the code and tests myself to make sure I understand the design. This disclosure follows my institution's academic-integrity policy.

I used Claude (an AI assistant by Anthropic) to help build the program structure and draft this document, and I ran and reviewed the code and tests myself to make sure I understand the design. This disclosure follows my institution's academic-integrity policy.
