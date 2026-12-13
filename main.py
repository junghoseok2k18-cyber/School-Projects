import sys

from PyQt6.QtWidgets import QApplication

from clinic_main_window import MainWindow
from clinic_store import Store
from clinic_ui import STYLE


def main():
    app = QApplication(sys.argv)
    app.setStyleSheet(STYLE)
    window = MainWindow(Store())
    window.show()
    sys.exit(app.exec())


if __name__ == "__main__":
    main()
