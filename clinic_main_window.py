from PyQt6.QtCore import Qt
from PyQt6.QtWidgets import (
    QFrame,
    QHBoxLayout,
    QLabel,
    QMainWindow,
    QPushButton,
    QStackedWidget,
    QVBoxLayout,
    QWidget,
)

from clinic_pages import (
    AppointmentsPage,
    BillingPage,
    DashboardPage,
    PatientsPage,
)


class MainWindow(QMainWindow):
    NAV = [
        ("\u25A6  Dashboard", DashboardPage),
        ("\u263A  Patients", PatientsPage),
        ("\u25F7  Appointments", AppointmentsPage),
        ("\u00A4  Billing", BillingPage),
    ]

    def __init__(self, db):
        super().__init__()
        self.db = db
        self.setWindowTitle("Clinic Management System")
        self.resize(1280, 780)

        central = QWidget()
        self.setCentralWidget(central)
        outer = QVBoxLayout(central)
        outer.setContentsMargins(0, 0, 0, 0)
        outer.setSpacing(0)
        outer.addWidget(self._topbar())

        body = QHBoxLayout()
        body.setSpacing(0)
        outer.addLayout(body, 1)

        sidebar = QFrame()
        sidebar.setObjectName("sidebar")
        sidebar.setFixedWidth(270)
        side = QVBoxLayout(sidebar)
        side.setContentsMargins(12, 20, 12, 12)
        side.setSpacing(6)

        self.stack = QStackedWidget()
        self.pages = []
        self.nav_buttons = []
        for index, (label, page_class) in enumerate(self.NAV):
            nav_button = QPushButton(label)
            nav_button.setObjectName("navBtn")
            nav_button.setCheckable(True)
            nav_button.setCursor(Qt.CursorShape.PointingHandCursor)
            nav_button.clicked.connect(
                lambda _, page_index=index: self.go(page_index)
            )
            side.addWidget(nav_button)
            self.nav_buttons.append(nav_button)
            page = page_class(db, self)
            self.pages.append(page)
            self.stack.addWidget(page)
        side.addStretch()

        body.addWidget(sidebar)
        body.addWidget(self.stack, 1)
        self.go(0)

    def _topbar(self):
        bar = QFrame()
        bar.setObjectName("topbar")
        bar.setFixedHeight(70)
        layout = QHBoxLayout(bar)
        layout.setContentsMargins(24, 0, 28, 0)
        brand = QLabel("\u271A Clinic")
        brand.setObjectName("brand")
        sub = QLabel("|  Care Group")
        sub.setObjectName("brandSub")
        avatar = QLabel("A")
        avatar.setObjectName("avatar")
        avatar.setFixedSize(32, 32)
        avatar.setAlignment(Qt.AlignmentFlag.AlignCenter)
        user = QLabel("Admin  \u2304")
        user.setObjectName("user")
        layout.addWidget(brand)
        layout.addWidget(sub)
        layout.addStretch()
        layout.addWidget(avatar)
        layout.addWidget(user)
        return bar

    def go(self, index):
        for button_index, nav_button in enumerate(self.nav_buttons):
            nav_button.setChecked(button_index == index)
        self.stack.setCurrentIndex(index)
        self.pages[index].refresh()

    def refresh_all(self):
        for page in self.pages:
            page.refresh()

    def closeEvent(self, event):
        self.db.close()
        super().closeEvent(event)
