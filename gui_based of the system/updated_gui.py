"""gui.py - PyQt5 main window. No SQL here."""
from PyQt5.QtCore import QDate, Qt
from PyQt5.QtWidgets import (
    QAbstractItemView, QApplication, QComboBox, QDateEdit, QDialog,
    QDialogButtonBox, QFormLayout, QFrame, QInputDialog,
    QGroupBox, QHBoxLayout, QHeaderView, QLabel, QLineEdit, QMainWindow,
    QMessageBox, QPushButton, QTableWidget, QTableWidgetItem, QTabWidget, QVBoxLayout,
    QWidget)

from database import DatabaseError
from models import ValidationError

COLUMNS = ["ID", "Name", "Description", "Location", "Date", "Status", "Type"]

# Light gray theme. All colors and spacing live here.
STYLE = """
QWidget { font-family: "Segoe UI", Arial, sans-serif; font-size: 10pt; color: #1f2933; }
QMainWindow, QMessageBox, QDialog { background: #eef0f2; }

QFrame#header { background: #dfe3e8; border-bottom: 1px solid #c5ccd3; }
QLabel#title { font-size: 18pt; font-weight: bold; }
QLabel#subtitle { color: #52606d; }
QLabel#selected { font-weight: bold; }

QGroupBox {
    background: #f9fafb; border: 1px solid #cfd5dc; border-radius: 8px;
    margin-top: 24px; padding: 12px; font-weight: bold;
}
QGroupBox::title { subcontrol-origin: margin; left: 4px; top: 2px; }

QLineEdit, QComboBox, QDateEdit {
    background: #ffffff; border: 1px solid #c5ccd3; border-radius: 5px;
    padding: 5px 8px; min-height: 20px;
}
QLineEdit:focus, QComboBox:focus, QDateEdit:focus { border: 1px solid #3b6ea5; }

QPushButton {
    background: #ffffff; border: 1px solid #b8c0c8; border-radius: 5px;
    padding: 7px 18px; font-weight: bold;
}
QPushButton:hover { background: #e9ecef; }
QPushButton:pressed { background: #dde1e5; }
QPushButton:focus { border: 2px solid #1f4e79; }

QPushButton#primary { background: #3b6ea5; border-color: #335f8f; color: #ffffff; }
QPushButton#primary:hover { background: #335f8f; }
QPushButton#primary:pressed { background: #2a5078; }

QPushButton#danger { color: #b42318; border-color: #d9a29d; }
QPushButton#danger:hover { background: #fdecea; }
QPushButton#danger:pressed { background: #f9d6d2; }

QPushButton:disabled, QPushButton#primary:disabled, QPushButton#danger:disabled {
    background: #e4e7eb; border-color: #cfd5dc; color: #9aa5b1;
}

QTableWidget {
    background: #ffffff; alternate-background-color: #f5f6f8;
    border: 1px solid #cfd5dc; gridline-color: #e4e7eb;
    selection-background-color: #cfe0f3; selection-color: #1f2933;
}
QHeaderView::section {
    background: #dfe3e8; border: none; border-right: 1px solid #c5ccd3;
    border-bottom: 1px solid #c5ccd3; padding: 8px; font-weight: bold;
}

QStatusBar { background: #dfe3e8; color: #52606d; }
"""


class MainWindow(QMainWindow):
    def __init__(self, manager):
        super().__init__()
        self.manager = manager
        self.keyword = ""  # active search
        self.setWindowTitle("Lost and Found Management System")
        self.resize(1100, 720)
        QApplication.instance().setStyle("Fusion")  # same look on every OS
        self.setStyleSheet(STYLE)
        self._build_ui()
        self._connect_signals()
        self.refresh_table()
        self.statusBar().showMessage("Ready")

    # ------------------------------------------------------------ UI
    def _build_ui(self):
        # --- Header ---
        header = QFrame()
        header.setObjectName("header")
        title = QLabel("Lost and Found Management System")
        title.setObjectName("title")
        subtitle = QLabel("Report, search, and track lost and found items")
        subtitle.setObjectName("subtitle")
        header_layout = QVBoxLayout(header)
        header_layout.setContentsMargins(20, 14, 20, 14)
        header_layout.setSpacing(2)
        header_layout.addWidget(title)
        header_layout.addWidget(subtitle)

        # --- New report form ---
        self.id_input = QLineEdit()
        self.id_input.setPlaceholderText("Leave blank to auto-number")
        self.name_input = QLineEdit()
        self.name_input.setPlaceholderText("e.g. Wallet")
        self.description_input = QLineEdit()
        self.description_input.setPlaceholderText("Color, brand, other details")
        self.location_input = QLineEdit()
        self.location_input.setPlaceholderText("e.g. Library")
        self.date_input = QDateEdit(QDate.currentDate())
        self.date_input.setCalendarPopup(True)
        self.date_input.setDisplayFormat("yyyy-MM-dd")
        self.date_input.setMaximumDate(QDate.currentDate())
        for box, limit in ((self.id_input, 20), (self.name_input, 80),
                           (self.description_input, 200), (self.location_input, 80)):
            box.setMaxLength(limit)
        self.type_input = QComboBox()
        self.type_input.addItems(["Lost", "Found"])

        form = QFormLayout()
        form.setFieldGrowthPolicy(QFormLayout.AllNonFixedFieldsGrow)
        form.setLabelAlignment(Qt.AlignRight | Qt.AlignVCenter)
        form.setHorizontalSpacing(12)
        form.setVerticalSpacing(8)
        form.addRow("Item ID:", self.id_input)
        form.addRow("Name:", self.name_input)
        form.addRow("Description:", self.description_input)
        form.addRow("Location:", self.location_input)
        form.addRow("Date reported:", self.date_input)
        form.addRow("Report type:", self.type_input)

        self.add_button = self._button("Add Item", "primary")
        self.clear_button = self._button("Clear Form")
        form_buttons = QHBoxLayout()
        form_buttons.addStretch()
        form_buttons.addWidget(self.clear_button)
        form_buttons.addWidget(self.add_button)

        report_box = QGroupBox("New Report")
        report_layout = QVBoxLayout(report_box)
        report_layout.setSpacing(12)
        report_layout.addLayout(form)
        report_layout.addLayout(form_buttons)

        # --- Selected record ---
        self.selected_label = QLabel("No record selected")
        self.selected_label.setObjectName("selected")
        self.status_input = QComboBox()
        self.update_button = self._button("Update Status", "primary")
        self.edit_button = self._button("Edit Details")
        self.history_button = self._button("View History")
        self.match_button = self._button("Find Match")
        self.delete_button = self._button("Delete Item", "danger")

        selected_box = QGroupBox("Selected Record")
        selected_layout = QVBoxLayout(selected_box)
        selected_layout.setSpacing(10)
        selected_layout.addWidget(self.selected_label)
        selected_layout.addWidget(QLabel("New status:"))
        selected_layout.addWidget(self.status_input)
        selected_layout.addWidget(self.update_button)
        selected_layout.addWidget(self.edit_button)
        selected_layout.addWidget(self.history_button)
        selected_layout.addWidget(self.match_button)
        selected_layout.addStretch()
        selected_layout.addWidget(self.delete_button)

        top_row = QHBoxLayout()
        top_row.setSpacing(16)
        top_row.addWidget(report_box, 3)
        top_row.addWidget(selected_box, 2)

        # --- Search bar ---
        self.search_input = QLineEdit()
        self.search_input.setPlaceholderText("Search ID, name, description or location...")
        self.search_button = self._button("Search", "primary")
        self.show_all_button = self._button("Show All")
        search_row = QHBoxLayout()
        search_row.addWidget(self.search_input, 1)
        search_row.addWidget(self.search_button)
        search_row.addWidget(self.show_all_button)

        # --- Tables: open reports and claimed items ---
        self.active_table = self._make_table()
        self.claimed_table = self._make_table()
        self.tabs = QTabWidget()
        self.tabs.addTab(self.active_table, "Active Reports")
        self.tabs.addTab(self.claimed_table, "Claimed Items")
        self.table = self.active_table  # the table on the open tab

        body = QVBoxLayout()
        body.setContentsMargins(20, 8, 20, 16)
        body.setSpacing(12)
        body.addLayout(top_row)
        body.addLayout(search_row)
        body.addWidget(self.tabs, 1)

        central = QWidget()
        layout = QVBoxLayout(central)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.addWidget(header)
        layout.addLayout(body, 1)
        self.setCentralWidget(central)

    def _make_table(self):
        table = QTableWidget(0, len(COLUMNS))
        table.setHorizontalHeaderLabels(COLUMNS)
        table.setEditTriggers(QAbstractItemView.NoEditTriggers)
        table.setSelectionBehavior(QAbstractItemView.SelectRows)
        table.setSelectionMode(QAbstractItemView.SingleSelection)
        table.setAlternatingRowColors(True)
        header_view = table.horizontalHeader()
        header_view.setSectionResizeMode(QHeaderView.Stretch)
        for column in (0, 4, 5, 6):  # short columns fit their text
            header_view.setSectionResizeMode(column, QHeaderView.ResizeToContents)
        header_view.setHighlightSections(False)
        table.verticalHeader().setVisible(False)
        table.verticalHeader().setDefaultSectionSize(34)
        table.setSortingEnabled(True)
        header_view.setSortIndicator(4, Qt.DescendingOrder)
        return table

    @staticmethod
    def _button(text, role=""):
        """Create a button; role ('primary' or 'danger') picks its color."""
        button = QPushButton(text)
        button.setObjectName(role)
        button.setCursor(Qt.PointingHandCursor)
        return button

    def _connect_signals(self):
        self.add_button.clicked.connect(self.on_add_clicked)
        self.clear_button.clicked.connect(self.clear_form)
        self.update_button.clicked.connect(self.on_update_clicked)
        self.edit_button.clicked.connect(self.on_edit_clicked)
        self.history_button.clicked.connect(self.on_history_clicked)
        self.match_button.clicked.connect(self.on_match_clicked)
        self.delete_button.clicked.connect(self.on_delete_clicked)
        self.search_button.clicked.connect(self.on_search_clicked)
        self.search_input.returnPressed.connect(self.on_search_clicked)
        self.show_all_button.clicked.connect(self.on_show_all_clicked)
        for table in (self.active_table, self.claimed_table):
            table.itemSelectionChanged.connect(self.on_selection_changed)
        self.tabs.currentChanged.connect(self.on_tab_changed)

    # ------------------------------------------------------------ helpers
    def selected_id(self):
        rows = self.table.selectionModel().selectedRows()
        if not rows:
            return None
        return self.table.item(rows[0].row(), 0).text()

    def show_error(self, title, error):
        QMessageBox.warning(self, title, str(error))
        self.statusBar().showMessage(f"Error: {error}")

    def clear_form(self):
        self.id_input.clear()
        self.name_input.clear()
        self.description_input.clear()
        self.location_input.clear()
        self.date_input.setDate(QDate.currentDate())
        self.type_input.setCurrentIndex(0)

    def refresh_table(self):
        try:
            items = self.manager.search_items(self.keyword)
        except DatabaseError as error:
            self.show_error("Could not load records", error)
            return
        self._fill(self.active_table, [i for i in items if i.status != "Claimed"])
        self._fill(self.claimed_table, [i for i in items if i.status == "Claimed"])
        self.on_selection_changed()

    def _fill(self, table, items):
        table.clearSelection()  # never carry a highlight to another record
        table.setSortingEnabled(False)
        table.setRowCount(len(items))
        for row, item in enumerate(items):
            for col, value in enumerate(item.to_row()):
                cell = QTableWidgetItem(str(value))
                cell.setToolTip(str(value))
                table.setItem(row, col, cell)
        table.setSortingEnabled(True)

    # ------------------------------------------------------------ slots
    def on_add_clicked(self):
        try:
            item = self.manager.add_item(
                self.type_input.currentText(),
                self.id_input.text(),
                self.name_input.text(),
                self.description_input.text(),
                self.location_input.text(),
                self.date_input.date().toString("yyyy-MM-dd"))
        except (ValidationError, DatabaseError) as error:
            self.show_error("Could not add item", error)
            return
        self.statusBar().showMessage(f"Item added: {item.summary()}")
        self.clear_form()
        self.keyword = ""
        self.search_input.clear()
        self.refresh_table()

    def on_update_clicked(self):
        item_id = self.selected_id()
        if item_id is None:
            self.show_error("Nothing selected", "Select a record in the table first.")
            return
        new_status = self.status_input.currentText()
        note = ""
        if new_status == "Claimed":
            note, ok = QInputDialog.getText(
                self, "Claim details", "Claimant name and proof of ownership:")
            if not ok:
                return
        try:
            status = self.manager.change_status(item_id, new_status, note)
        except (ValidationError, DatabaseError) as error:
            self.show_error("Could not update status", error)
            return
        self.statusBar().showMessage(f"{item_id} is now {status}")
        self.refresh_table()

    def on_delete_clicked(self):
        item_id = self.selected_id()
        if item_id is None:
            self.show_error("Nothing selected", "Select a record in the table first.")
            return
        answer = QMessageBox.question(
            self, "Confirm delete", f"Delete item {item_id}? This cannot be undone.",
            QMessageBox.Yes | QMessageBox.No, QMessageBox.No)
        if answer != QMessageBox.Yes:
            return
        try:
            self.manager.delete_item(item_id)
        except DatabaseError as error:
            self.show_error("Could not delete item", error)
            return
        self.statusBar().showMessage(f"Item {item_id} deleted")
        self.refresh_table()

    def on_tab_changed(self):
        self.table.clearSelection()
        self.table = self.tabs.currentWidget()
        self.on_selection_changed()

    def on_match_clicked(self):
        item_id = self.selected_id()
        if item_id is None:
            return
        try:
            matches = self.manager.find_matches(item_id)
        except DatabaseError as error:
            self.show_error("Could not search for matches", error)
            return
        if not matches:
            QMessageBox.information(self, "Find Match", "No possible match found.")
            return
        choices = [f"{m.item_id} | {m.name} | {m.location} | {m.date_reported}"
                   f" | {m.description}" for m in matches]
        choice, ok = QInputDialog.getItem(
            self, "Possible matches", f"Which report matches {item_id}?",
            choices, 0, False)
        if not ok:
            return
        other = matches[choices.index(choice)]
        note, ok = QInputDialog.getText(
            self, "Confirm match",
            f"Claim both {item_id} and {other.item_id}.\nClaimant name and proof:")
        if not ok:
            return
        try:
            self.manager.claim_match(item_id, other.item_id, note)
        except (ValidationError, DatabaseError) as error:
            self.show_error("Could not claim match", error)
            return
        self.refresh_table()
        self.statusBar().showMessage(f"{item_id} and {other.item_id} claimed")

    def on_edit_clicked(self):
        item_id = self.selected_id()
        if item_id is None:
            return
        row = self.table.currentRow()
        dialog = QDialog(self)
        dialog.setWindowTitle(f"Edit {item_id}")
        dialog.setMinimumWidth(420)
        form = QFormLayout(dialog)
        boxes = []
        for column, limit in ((1, 80), (2, 200), (3, 80)):
            box = QLineEdit(self.table.item(row, column).text())
            box.setMaxLength(limit)
            form.addRow(f"{COLUMNS[column]}:", box)
            boxes.append(box)
        buttons = QDialogButtonBox(QDialogButtonBox.Save | QDialogButtonBox.Cancel)
        buttons.accepted.connect(dialog.accept)
        buttons.rejected.connect(dialog.reject)
        form.addRow(buttons)
        if dialog.exec_() != QDialog.Accepted:
            return
        try:
            self.manager.edit_item(item_id, *(box.text() for box in boxes))
        except (ValidationError, DatabaseError) as error:
            self.show_error("Could not edit item", error)
            return
        self.refresh_table()
        self.statusBar().showMessage(f"{item_id} updated")

    def on_history_clicked(self):
        item_id = self.selected_id()
        if item_id is None:
            return
        try:
            history = self.manager.get_history(item_id)
        except DatabaseError as error:
            self.show_error("Could not read history", error)
            return
        lines = [f"{when}: {old} \u2192 {new}" + (f"\n    {note}" if note else "")
                 for old, new, when, note in history]
        QMessageBox.information(self, f"History of {item_id}",
                                "\n".join(lines) or "No status changes yet.")

    def on_search_clicked(self):
        self.keyword = self.search_input.text()
        self.refresh_table()
        self.statusBar().showMessage(f"Found {self.active_table.rowCount()} active, "
            f"{self.claimed_table.rowCount()} claimed")

    def on_show_all_clicked(self):
        self.search_input.clear()
        self.keyword = ""
        self.refresh_table()
        self.statusBar().showMessage("Showing all records")

    def on_selection_changed(self):
        item_id = self.selected_id()
        allowed = ()
        if item_id is not None:
            try:
                allowed = self.manager.allowed_statuses(item_id)
            except DatabaseError as error:
                self.show_error("Could not read record", error)
        self.selected_label.setText(
            f"Selected ID: {item_id}" if item_id else "No record selected")
        self.status_input.clear()
        self.status_input.addItems(allowed)
        self.update_button.setEnabled(bool(allowed))
        for button in (self.edit_button, self.history_button, self.delete_button):
            button.setEnabled(item_id is not None)
        self.match_button.setEnabled(bool(allowed))
