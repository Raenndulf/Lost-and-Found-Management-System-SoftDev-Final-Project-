"""main.py - starts the application and connects the layers."""
import os
import sys

from PyQt5.QtWidgets import QApplication, QMessageBox

from database import DatabaseError, ItemRepository
from updated_gui import MainWindow
from item_manager import ItemManager


def main():
    db_path = os.path.join(os.path.dirname(os.path.abspath(__file__)),
                           "lost_and_found.db")
    app = QApplication(sys.argv)
    try:
        repository = ItemRepository(db_path)
    except DatabaseError as error:
        QMessageBox.critical(None, "Cannot start", str(error))
        sys.exit(1)
    manager = ItemManager(repository)
    window = MainWindow(manager)
    window.show()
    app.aboutToQuit.connect(repository.close)
    sys.exit(app.exec_())


if __name__ == "__main__":
    main()
