import sys
from PyQt6.QtWidgets import (
    QApplication,
    QWidget,
    QLabel,
    QLineEdit,
    QPushButton,
    QVBoxLayout,
    QHBoxLayout,
    QMessageBox,
)
from PyQt6.QtCore import Qt


class SimpleWindow(QWidget):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("Simple PyQt GUI")
        self.resize(320, 220)
        self.init_ui()

    def init_ui(self):
        # --- Widgets ---
        self.prompt_label = QLabel("Enter your name:")
        self.prompt_label.setAlignment(Qt.AlignmentFlag.AlignCenter)

        self.name_input = QLineEdit()
        self.name_input.setPlaceholderText("Your name")
        self.name_input.returnPressed.connect(self.greet)  # Enter key submits

        self.greet_button = QPushButton("Greet")
        self.greet_button.clicked.connect(self.greet)

        self.clear_button = QPushButton("Clear")
        self.clear_button.clicked.connect(self.clear)

        self.result_label = QLabel("")
        self.result_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.result_label.setStyleSheet("font-size: 16px; font-weight: bold;")

        # --- Layouts ---
        button_row = QHBoxLayout()
        button_row.addWidget(self.greet_button)
        button_row.addWidget(self.clear_button)

        main_layout = QVBoxLayout()
        main_layout.addWidget(self.prompt_label)
        main_layout.addWidget(self.name_input)
        main_layout.addLayout(button_row)
        main_layout.addWidget(self.result_label)
        main_layout.addStretch()

        self.setLayout(main_layout)

    def greet(self):
        name = self.name_input.text().strip()
        if not name:
            QMessageBox.warning(self, "Missing name", "Please type your name first.")
            return
        self.result_label.setText(f"Hello, {name}! 👋")

    def clear(self):
        self.name_input.clear()
        self.result_label.setText("")
        self.name_input.setFocus()


if __name__ == "__main__":
    app = QApplication(sys.argv)
    window = SimpleWindow()
    window.show()
    sys.exit(app.exec())