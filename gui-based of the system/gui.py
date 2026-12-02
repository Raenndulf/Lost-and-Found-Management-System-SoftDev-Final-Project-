"""gui.py - PyQt5 main window. No SQL here."""
from PyQt5.QtCore import QDate
from PyQt5.QtWidgets import (
    QAbstractItemView, QComboBox, QDateEdit, QFormLayout, QGroupBox,
    QHBoxLayout, QHeaderView, QLabel, QLineEdit, QMainWindow, QMessageBox,
    QPushButton, QTableWidget, QTableWidgetItem, QVBoxLayout, QWidget)

from database import DatabaseError
from models import VALID_STATUSES, ValidationError

COLUMNS = ["ID", "Name", "Description", "Location", "Date", "Status", "Type"]


class MainWindow(QMainWindow):
    def __init__(self, manager):
        super().__init__()
        self.manager = manager
        self.setWindowTitle("Lost and Found Management System")
        self.resize(980, 640)
        self._build_ui()
        self._connect_signals()
        self.refresh_table()
        self.statusBar().showMessage("Ready")

    # ------------------------------------------------------------ UI
    def _build_ui(self):
        # --- New report form ---
        self.id_input = QLineEdit()
        self.name_input = QLineEdit()
        self.description_input = QLineEdit()
        self.location_input = QLineEdit()
        self.date_input = QDateEdit(QDate.currentDate())
        self.date_input.setCalendarPopup(True)
        self.date_input.setDisplayFormat("yyyy-MM-dd")
        self.type_input = QComboBox()
        self.type_input.addItems(["Lost", "Found"])

        form = QFormLayout()
        form.addRow("Item ID:", self.id_input)
        form.addRow("Name:", self.name_input)
        form.addRow("Description:", self.description_input)
        form.addRow("Location:", self.location_input)
        form.addRow("Date reported:", self.date_input)
        form.addRow("Report type:", self.type_input)

        self.add_button = QPushButton("Add Item")
        self.clear_button = QPushButton("Clear Form")
        form_buttons = QHBoxLayout()
        form_buttons.addWidget(self.add_button)
        form_buttons.addWidget(self.clear_button)

        report_box = QGroupBox("New Report")
        report_layout = QVBoxLayout(report_box)
        report_layout.addLayout(form)
        report_layout.addLayout(form_buttons)

        # --- Selected record ---
        self.selected_label = QLabel("No record selected")
        self.status_input = QComboBox()
        self.status_input.addItems(VALID_STATUSES)
        self.update_button = QPushButton("Update Status")
        self.delete_button = QPushButton("Delete Item")

        selected_box = QGroupBox("Selected Record")
        selected_layout = QVBoxLayout(selected_box)
        selected_layout.addWidget(self.selected_label)
        selected_layout.addWidget(QLabel("New status:"))
        selected_layout.addWidget(self.status_input)
        selected_layout.addWidget(self.update_button)
        selected_layout.addWidget(self.delete_button)
        selected_layout.addStretch()

        top_row = QHBoxLayout()
        top_row.addWidget(report_box, 3)
        top_row.addWidget(selected_box, 2)

        # --- Search bar ---
        self.search_input = QLineEdit()
        self.search_input.setPlaceholderText("Search by item name...")
        self.search_button = QPushButton("Search")
        self.show_all_button = QPushButton("Show All")
        search_row = QHBoxLayout()
        search_row.addWidget(self.search_input, 1)
        search_row.addWidget(self.search_button)
        search_row.addWidget(self.show_all_button)

        # --- Table ---
        self.table = QTableWidget(0, len(COLUMNS))
        self.table.setHorizontalHeaderLabels(COLUMNS)
        self.table.setEditTriggers(QAbstractItemView.NoEditTriggers)
        self.table.setSelectionBehavior(QAbstractItemView.SelectRows)
        self.table.setSelectionMode(QAbstractItemView.SingleSelection)
        self.table.horizontalHeader().setSectionResizeMode(QHeaderView.Stretch)
        self.table.verticalHeader().setVisible(False)

        central = QWidget()
        layout = QVBoxLayout(central)
        layout.addLayout(top_row)
        layout.addLayout(search_row)
        layout.addWidget(self.table, 1)
        self.setCentralWidget(central)

    def _connect_signals(self):
        self.add_button.clicked.connect(self.on_add_clicked)
        self.clear_button.clicked.connect(self.clear_form)
        self.update_button.clicked.connect(self.on_update_clicked)
        self.delete_button.clicked.connect(self.on_delete_clicked)
        self.search_button.clicked.connect(self.on_search_clicked)
        self.search_input.returnPressed.connect(self.on_search_clicked)
        self.show_all_button.clicked.connect(self.on_show_all_clicked)
        self.table.itemSelectionChanged.connect(self.on_selection_changed)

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

    def refresh_table(self, items=None):
        if items is None:
            items = self.manager.list_items()
        self.table.setRowCount(len(items))
        for row, item in enumerate(items):
            for col, value in enumerate(item.to_row()):
                self.table.setItem(row, col, QTableWidgetItem(str(value)))
        self.on_selection_changed()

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
        self.refresh_table()

    def on_update_clicked(self):
        item_id = self.selected_id()
        if item_id is None:
            self.show_error("Nothing selected", "Select a record in the table first.")
            return
        try:
            status = self.manager.change_status(item_id, self.status_input.currentText())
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

    def on_search_clicked(self):
        try:
            items = self.manager.search_items(self.search_input.text())
        except DatabaseError as error:
            self.show_error("Search failed", error)
            return
        self.refresh_table(items)
        self.statusBar().showMessage(f"{len(items)} record(s) found")

    def on_show_all_clicked(self):
        self.search_input.clear()
        self.refresh_table()
        self.statusBar().showMessage("Showing all records")

    def on_selection_changed(self):
        item_id = self.selected_id()
        if item_id is None:
            self.selected_label.setText("No record selected")
            return
        row = self.table.selectionModel().selectedRows()[0].row()
        current_status = self.table.item(row, 5).text()
        self.selected_label.setText(f"Selected ID: {item_id}")
        index = self.status_input.findText(current_status)
        if index >= 0:
            self.status_input.setCurrentIndex(index)
