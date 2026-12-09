import sys
import sqlite3
from datetime import datetime
from pathlib import Path

from PyQt6.QtCore import Qt, QDate, QDateTime
from PyQt6.QtWidgets import (
    QApplication, QMainWindow, QWidget, QFrame, QLabel, QPushButton, QLineEdit,
    QComboBox, QStackedWidget, QTableWidget, QTableWidgetItem, QHeaderView,
    QAbstractItemView, QHBoxLayout, QVBoxLayout, QFormLayout,
    QDialog, QDialogButtonBox, QDateEdit, QDateTimeEdit, QDoubleSpinBox,
    QMessageBox, QCheckBox, QPlainTextEdit,
)

DATE_FMT = "%Y-%m-%d"
DATETIME_FMT = "%Y-%m-%d %H:%M"


class ValidationError(Exception):
    pass


# =========================================================== data layer
class Store:
    _COLUMNS = {
        "patients": {"full_name", "dob", "gender", "phone", "address", "created_at"},
        "appointments": {"patient_id", "appt_datetime", "reason", "status"},
        "medical_records": {"appointment_id", "diagnosis", "prescription", "notes"},
        "bills": {"appointment_id", "amount", "paid", "issued_at"},
    }

    def __init__(self, db_path=None):
        if db_path is None:
            db_path = Path(__file__).with_name("clinic.db")
        self.connection = sqlite3.connect(str(db_path))
        self.connection.row_factory = sqlite3.Row
        self.connection.execute("PRAGMA foreign_keys = ON")
        self.connection.executescript("""
            CREATE TABLE IF NOT EXISTS patients (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                full_name TEXT NOT NULL,
                dob TEXT NOT NULL,
                gender TEXT NOT NULL,
                phone TEXT,
                address TEXT,
                created_at TEXT NOT NULL
            );
            CREATE TABLE IF NOT EXISTS appointments (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                patient_id INTEGER NOT NULL REFERENCES patients(id),
                appt_datetime TEXT NOT NULL,
                reason TEXT,
                status TEXT NOT NULL
            );
            CREATE TABLE IF NOT EXISTS medical_records (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                appointment_id INTEGER NOT NULL UNIQUE REFERENCES appointments(id),
                diagnosis TEXT NOT NULL,
                prescription TEXT,
                notes TEXT
            );
            CREATE TABLE IF NOT EXISTS bills (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                appointment_id INTEGER NOT NULL UNIQUE REFERENCES appointments(id),
                amount REAL NOT NULL,
                paid INTEGER NOT NULL DEFAULT 0 CHECK (paid IN (0, 1)),
                issued_at TEXT NOT NULL
            );
        """)

    def _validate_table(self, table):
        if table not in self._COLUMNS:
            raise ValueError(f"Unknown table: {table}")

    def _validate_columns(self, table, columns):
        self._validate_table(table)
        unknown = set(columns) - self._COLUMNS[table]
        if unknown:
            raise ValueError(f"Unknown column(s) for {table}: {', '.join(sorted(unknown))}")

    @staticmethod
    def _as_dict(row, table):
        result = dict(row)
        if table == "bills":
            result["paid"] = bool(result["paid"])
        return result

    def all(self, table):
        self._validate_table(table)
        rows = self.connection.execute(f"SELECT * FROM {table} ORDER BY id").fetchall()
        return [self._as_dict(r, table) for r in rows]

    def get(self, table, record_id):
        self._validate_table(table)
        row = self.connection.execute(
            f"SELECT * FROM {table} WHERE id = ?", (record_id,)).fetchone()
        return self._as_dict(row, table) if row is not None else None

    def insert(self, table, values):
        self._validate_columns(table, values)
        if not values:
            raise ValueError("At least one value is required.")
        columns = list(values)
        placeholders = ", ".join("?" for _ in columns)
        sql = f"INSERT INTO {table} ({', '.join(columns)}) VALUES ({placeholders})"
        with self.connection:
            cursor = self.connection.execute(sql, [values[c] for c in columns])
        return cursor.lastrowid

    def update(self, table, record_id, **values):
        self._validate_columns(table, values)
        if not values:
            raise ValueError("At least one value is required.")
        assignments = ", ".join(f"{c} = ?" for c in values)
        sql = f"UPDATE {table} SET {assignments} WHERE id = ?"
        with self.connection:
            self.connection.execute(sql, [*values.values(), record_id])

    def close(self):
        self.connection.close()


# =========================================================== styles
ACCENT = "#cd2f2f"
STYLE = f"""
* {{ font-family: 'Muli', 'Segoe UI', 'Helvetica Neue', Arial, sans-serif; color: #334155; }}
QMainWindow, QStackedWidget, #page {{ background: #f1f5f9; }}
QDialog {{ background: white; }}

#topbar {{ background: white; border-bottom: 1px solid #e2e8f0; }}
#brand {{ font-size: 17px; font-weight: 700; color: {ACCENT}; }}
#brandSub {{ font-size: 13px; color: #475569; }}
#user {{ font-size: 14px; color: #64748b; }}
#avatar {{ background: {ACCENT}; color: white; border-radius: 16px; font-weight: 700; }}

#sidebar {{ background: white; border-right: 1px solid #e2e8f0; }}
#navBtn {{
    text-align: left; padding: 11px 14px; border: none; border-radius: 4px;
    font-size: 15px; color: #475569; background: transparent;
}}
#navBtn:hover {{ background: #f1f5f9; }}
#navBtn:checked {{ background: {ACCENT}; color: white; }}

#pageTitle {{ font-size: 24px; font-weight: 700; color: #334155; }}

#card, #panel {{ background: white; border: 1px solid #e2e8f0; border-radius: 4px; }}
#cardValue {{ font-size: 32px; font-weight: 700; color: #334155; border: none; }}
#cardLabel {{ font-size: 15px; color: #64748b; border: none; }}
#cardIcon {{ background: {ACCENT}; color: white; border-radius: 4px; font-size: 18px; border: none; }}

#panelHeader {{
    font-size: 13px; font-weight: 700; padding: 9px 18px;
    background: #f8fafc; border: none; border-bottom: 1px solid #e2e8f0;
    border-top-left-radius: 4px; border-top-right-radius: 4px;
}}

QTableWidget {{ border: none; background: white; gridline-color: transparent;
    selection-background-color: #e0f2fe; selection-color: #0f172a; outline: 0; }}
QTableWidget::item {{ padding: 6px 8px; border: none; }}
QHeaderView::section {{
    background: white; border: none; color: #64748b; font-weight: 400;
    padding: 8px; text-align: left;
}}

QPushButton#primary {{ background: {ACCENT}; color: white; border: none; border-radius: 4px; padding: 8px 16px; font-weight: 600; }}
QPushButton#primary:hover {{ background: #2589b6; }}
QPushButton#primary:disabled {{ background: #94c9e0; }}
QPushButton#secondary {{ background: white; color: #475569; border: 1px solid #cbd5e1; border-radius: 4px; padding: 8px 16px; }}
QPushButton#secondary:hover {{ background: #f1f5f9; }}
QPushButton#danger {{ background: white; color: #dc2626; border: 1px solid #fca5a5; border-radius: 4px; padding: 8px 16px; }}
QPushButton#danger:hover {{ background: #fef2f2; }}

QLineEdit, QComboBox, QDateEdit, QDateTimeEdit, QDoubleSpinBox, QPlainTextEdit {{
    background: white; border: 1px solid #cbd5e1; border-radius: 4px; padding: 6px 10px; min-height: 20px;
}}
QLineEdit:focus, QComboBox:focus, QDateEdit:focus, QDateTimeEdit:focus,
QDoubleSpinBox:focus, QPlainTextEdit:focus {{ border: 1px solid {ACCENT}; }}
"""


# =========================================================== helpers
def make_table(headers):
    t = QTableWidget(0, len(headers))
    t.setHorizontalHeaderLabels(headers)
    t.verticalHeader().setVisible(False)
    t.setEditTriggers(QAbstractItemView.EditTrigger.NoEditTriggers)
    t.setSelectionBehavior(QAbstractItemView.SelectionBehavior.SelectRows)
    t.setSelectionMode(QAbstractItemView.SelectionMode.SingleSelection)
    t.setShowGrid(False)
    t.setFocusPolicy(Qt.FocusPolicy.NoFocus)
    t.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeMode.Stretch)
    t.horizontalHeader().setHighlightSections(False)
    t.horizontalHeader().setDefaultAlignment(Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignVCenter)
    t.verticalHeader().setDefaultSectionSize(38)
    # short fixed-width columns fit their content; text columns share the rest
    for i, h in enumerate(headers):
        if h in ("ID", "Bill ID", "Time", "Issued", "DOB", "Gender", "Registered", "Status", "Amount"):
            t.horizontalHeader().setSectionResizeMode(i, QHeaderView.ResizeMode.ResizeToContents)
    return t


def fill_table(table, rows, keys, id_key="id"):
    """Fill `table` with dict rows; the record id is stored on column 0."""
    table.setRowCount(len(rows))
    for r, row in enumerate(rows):
        for c, key in enumerate(keys):
            value = row.get(key)
            text = "" if value is None else str(value)
            item = QTableWidgetItem(text)
            if c == 0:
                item.setData(Qt.ItemDataRole.UserRole, row.get(id_key))
            table.setItem(r, c, item)


def selected_id(table):
    row = table.currentRow()
    if row < 0:
        return None
    return table.item(row, 0).data(Qt.ItemDataRole.UserRole)


def warn(parent, message):
    QMessageBox.warning(parent, "Cannot continue", message)


def button(text, kind="primary"):
    b = QPushButton(text)
    b.setObjectName(kind)
    b.setCursor(Qt.CursorShape.PointingHandCursor)
    return b


class Panel(QFrame):
   #white box

    def __init__(self, title, headers):
        super().__init__()
        self.setObjectName("panel")
        lay = QVBoxLayout(self)
        lay.setContentsMargins(0, 0, 0, 0)
        lay.setSpacing(0)
        head = QLabel(title)
        head.setObjectName("panelHeader")
        self.table = make_table(headers)
        lay.addWidget(head)
        lay.addWidget(self.table)


class StatCard(QFrame):
    def __init__(self, label, icon):
        super().__init__()
        self.setObjectName("card")
        self.setMinimumHeight(110)
        self.value = QLabel("0")
        self.value.setObjectName("cardValue")
        text = QLabel(label)
        text.setObjectName("cardLabel")
        ico = QLabel(icon)
        ico.setObjectName("cardIcon")
        ico.setFixedSize(46, 46)
        ico.setAlignment(Qt.AlignmentFlag.AlignCenter)

        left = QVBoxLayout()
        left.addStretch()
        left.addWidget(self.value)
        left.addWidget(text)
        left.addStretch()
        lay = QHBoxLayout(self)
        lay.setContentsMargins(22, 12, 22, 12)
        lay.addLayout(left)
        lay.addStretch()
        lay.addWidget(ico, alignment=Qt.AlignmentFlag.AlignTop)
        lay.setAlignment(ico, Qt.AlignmentFlag.AlignTop)

    def set_value(self, v):
        self.value.setText(str(v))


# =========================================================== dialog
class BaseDialog(QDialog):
    def __init__(self, parent, title, width=420):
        super().__init__(parent)
        self.setWindowTitle(title)
        self.setMinimumWidth(width)
        self.form = QFormLayout()
        self.form.setVerticalSpacing(12)
        buttons = QDialogButtonBox(
            QDialogButtonBox.StandardButton.Ok | QDialogButtonBox.StandardButton.Cancel)
        buttons.accepted.connect(self._try_accept)
        buttons.rejected.connect(self.reject)
        lay = QVBoxLayout(self)
        lay.setContentsMargins(22, 22, 22, 18)
        lay.setSpacing(16)
        lay.addLayout(self.form)
        lay.addWidget(buttons)

    def _try_accept(self):
        try:
            self.validate()
        except ValidationError as e:
            warn(self, str(e))
            return
        self.accept()

    def validate(self):
        pass


class PatientDialog(BaseDialog):
    def __init__(self, parent):
        super().__init__(parent, "Register patient")
        self.name = QLineEdit()
        self.dob = QDateEdit(QDate(1990, 1, 1))
        self.dob.setCalendarPopup(True)
        self.dob.setDisplayFormat("yyyy-MM-dd")
        self.dob.setMaximumDate(QDate.currentDate())
        self.gender = QComboBox()
        self.gender.addItems(["Male", "Female", "Other"])
        self.phone = QLineEdit()
        self.address = QLineEdit()
        for label, w in [("Full name *", self.name), ("Date of birth *", self.dob),
                         ("Gender *", self.gender), ("Phone", self.phone),
                         ("Address", self.address)]:
            self.form.addRow(label, w)

    def validate(self):
        if not self.name.text().strip():
            raise ValidationError("Full name is required.")
        if self.dob.date() > QDate.currentDate():
            raise ValidationError("Date of birth cannot be in the future.")

    def values(self):
        return {
            "full_name": self.name.text().strip(),
            "dob": self.dob.date().toString("yyyy-MM-dd"),
            "gender": self.gender.currentText(),
            "phone": self.phone.text().strip() or None,
            "address": self.address.text().strip() or None,
            "created_at": datetime.now().strftime(DATETIME_FMT),
        }


class BookDialog(BaseDialog):
    def __init__(self, parent, db):
        super().__init__(parent, "Book appointment")
        self.patient = QComboBox()
        for p in db.all("patients"):
            self.patient.addItem(f"{p['full_name']}  (ID {p['id']})", p["id"])
        self.when = QDateTimeEdit(QDateTime.currentDateTime().addSecs(3600))
        self.when.setCalendarPopup(True)
        self.when.setDisplayFormat("yyyy-MM-dd HH:mm")
        self.reason = QLineEdit()
        self.form.addRow("Patient *", self.patient)
        self.form.addRow("Date & time *", self.when)
        self.form.addRow("Reason", self.reason)

    def validate(self):
        if self.patient.currentData() is None:
            raise ValidationError("Register a patient first.")
        if self.when.dateTime() < QDateTime.currentDateTime():
            raise ValidationError("Cannot book in the past.")

    def values(self):
        return {
            "patient_id": self.patient.currentData(),
            "appt_datetime": self.when.dateTime().toString("yyyy-MM-dd HH:mm"),
            "reason": self.reason.text().strip() or None,
            "status": "Scheduled",
        }


class CompleteDialog(BaseDialog):
    def __init__(self, parent):
        super().__init__(parent, "Complete visit", 460)
        self.diagnosis = QLineEdit()
        self.prescription = QLineEdit()
        self.notes = QPlainTextEdit()
        self.notes.setFixedHeight(70)
        self.amount = QDoubleSpinBox()
        self.amount.setRange(0, 1_000_000)
        self.amount.setDecimals(2)
        self.amount.setPrefix("$ ")
        self.form.addRow("Diagnosis *", self.diagnosis)
        self.form.addRow("Prescription", self.prescription)
        self.form.addRow("Notes", self.notes)
        self.form.addRow("Bill amount *", self.amount)

    def validate(self):
        if not self.diagnosis.text().strip():
            raise ValidationError("Diagnosis is required.")

    def values(self):
        return (
            {"diagnosis": self.diagnosis.text().strip(),
             "prescription": self.prescription.text().strip() or None,
             "notes": self.notes.toPlainText().strip() or None},
            round(self.amount.value(), 2),
        )


class HistoryDialog(QDialog):
    def __init__(self, parent, db, patient):
        super().__init__(parent)
        self.setWindowTitle(f"History - {patient['full_name']}")
        self.resize(720, 420)
        records = {r["appointment_id"]: r for r in db.all("medical_records")}
        rows = []
        for a in db.all("appointments"):
            if a["patient_id"] == patient["id"]:
                rec = records.get(a["id"], {})
                rows.append({**a, "diagnosis": rec.get("diagnosis"),
                             "prescription": rec.get("prescription")})
        rows.sort(key=lambda r: r["appt_datetime"], reverse=True)
        table = make_table(["Time", "Status", "Diagnosis", "Prescription"])
        fill_table(table, rows, ["appt_datetime", "status", "diagnosis", "prescription"])
        lay = QVBoxLayout(self)
        lay.addWidget(table)


# =========================================================== pages
class Page(QWidget):
    title = ""

    def __init__(self, db, window):
        super().__init__()
        self.setObjectName("page")
        self.db = db
        self.win = window
        self.root = QVBoxLayout(self)
        self.root.setContentsMargins(36, 40, 36, 30)
        self.root.setSpacing(18)
        t = QLabel(self.title)
        t.setObjectName("pageTitle")
        self.root.addWidget(t)

    def refresh(self):
        raise NotImplementedError


class DashboardPage(Page):
    title = "Dashboard"

    def __init__(self, db, window):
        super().__init__(db, window)
        grid = QHBoxLayout()
        grid.setSpacing(20)
        self.c_patients = StatCard("Patients", "\U0001F464")
        self.c_appts = StatCard("Scheduled", "\U0001F4C5")
        self.c_unpaid = StatCard("Unpaid bills", "\U0001F9FE")
        self.c_revenue = StatCard("Revenue collected", "$")
        for c in (self.c_patients, self.c_appts, self.c_unpaid, self.c_revenue):
            grid.addWidget(c)
        self.root.addLayout(grid)

        panels = QHBoxLayout()
        panels.setSpacing(20)
        self.upcoming = Panel("Upcoming appointments", ["Patient", "Time", "Reason", "Status"])
        self.recent = Panel("New registered patients", ["Name", "Gender", "Registered", "Phone"])
        panels.addWidget(self.upcoming)
        panels.addWidget(self.recent)
        self.root.addLayout(panels)
        self.root.addStretch()
        for panel in (self.upcoming, self.recent):
            panel.table.setFixedHeight(34 + 38 * 8)

    def refresh(self):
        db = self.db
        patients = db.all("patients")
        names = {p["id"]: p["full_name"] for p in patients}
        appts = db.all("appointments")
        bills = db.all("bills")

        scheduled = [a for a in appts if a["status"] == "Scheduled"]
        self.c_patients.set_value(len(patients))
        self.c_appts.set_value(len(scheduled))
        self.c_unpaid.set_value(sum(1 for b in bills if not b["paid"]))
        self.c_revenue.set_value(f"{sum(b['amount'] for b in bills if b['paid']):,.2f}")

        scheduled.sort(key=lambda a: a["appt_datetime"])
        rows = [{**a, "patient": names.get(a["patient_id"], "?")} for a in scheduled[:8]]
        fill_table(self.upcoming.table, rows, ["patient", "appt_datetime", "reason", "status"])

        newest = sorted(patients, key=lambda p: p["id"], reverse=True)[:8]
        rows = [{**p, "created_at": p["created_at"].split(" ")[0]} for p in newest]
        fill_table(self.recent.table, rows, ["full_name", "gender", "created_at", "phone"])


class PatientsPage(Page):
    title = "Patients"

    def __init__(self, db, window):
        super().__init__(db, window)
        bar = QHBoxLayout()
        self.search = QLineEdit()
        self.search.setPlaceholderText("Search by name or phone...")
        self.search.textChanged.connect(self.refresh)
        self.search.setMaximumWidth(340)
        add = button("+ Register patient")
        add.clicked.connect(self.add_patient)
        hist = button("View history", "secondary")
        hist.clicked.connect(self.view_history)
        bar.addWidget(self.search)
        bar.addStretch()
        bar.addWidget(hist)
        bar.addWidget(add)
        self.root.addLayout(bar)

        box = Panel("All patients", ["ID", "Name", "DOB", "Gender", "Phone", "Address"])
        self.table = box.table
        self.table.doubleClicked.connect(self.view_history)
        self.root.addWidget(box, 1)

    def refresh(self):
        term = self.search.text().strip().lower()
        rows = [p for p in self.db.all("patients")
                if term in p["full_name"].lower() or term in (p.get("phone") or "").lower()]
        rows.sort(key=lambda p: p["full_name"].lower())
        fill_table(self.table, rows, ["id", "full_name", "dob", "gender", "phone", "address"])

    def add_patient(self):
        dlg = PatientDialog(self)
        if dlg.exec():
            self.db.insert("patients", dlg.values())
            self.win.refresh_all()

    def view_history(self):
        pid = selected_id(self.table)
        if pid is None:
            return warn(self, "Select a patient first.")
        HistoryDialog(self, self.db, self.db.get("patients", pid)).exec()


class AppointmentsPage(Page):
    title = "Appointments"

    def __init__(self, db, window):
        super().__init__(db, window)
        bar = QHBoxLayout()
        self.filter = QComboBox()
        self.filter.addItems(["All", "Scheduled", "Completed", "Cancelled"])
        self.filter.currentIndexChanged.connect(self.refresh)
        book = button("+ Book appointment")
        book.clicked.connect(self.book)
        done = button("Complete visit", "secondary")
        done.clicked.connect(self.complete)
        cancel = button("Cancel appointment", "danger")
        cancel.clicked.connect(self.cancel)
        bar.addWidget(QLabel("Status:"))
        bar.addWidget(self.filter)
        bar.addStretch()
        bar.addWidget(cancel)
        bar.addWidget(done)
        bar.addWidget(book)
        self.root.addLayout(bar)

        box = Panel("Appointments", ["ID", "Patient", "Time", "Reason", "Status"])
        self.table = box.table
        self.root.addWidget(box, 1)

    def refresh(self):
        names = {p["id"]: p["full_name"] for p in self.db.all("patients")}
        status = self.filter.currentText()
        rows = [{**a, "patient": names.get(a["patient_id"], "?")}
                for a in self.db.all("appointments")
                if status == "All" or a["status"] == status]
        rows.sort(key=lambda a: a["appt_datetime"])
        fill_table(self.table, rows, ["id", "patient", "appt_datetime", "reason", "status"])

    def _selected_scheduled(self):
        aid = selected_id(self.table)
        appt = self.db.get("appointments", aid) if aid is not None else None
        if not appt or appt["status"] != "Scheduled":
            warn(self, "Select a scheduled appointment first.")
            return None
        return appt

    def book(self):
        if not self.db.all("patients"):
            return warn(self, "Register a patient first.")
        dlg = BookDialog(self, self.db)
        if dlg.exec():
            self.db.insert("appointments", dlg.values())
            self.win.refresh_all()

    def cancel(self):
        appt = self._selected_scheduled()
        if appt:
            self.db.update("appointments", appt["id"], status="Cancelled")
            self.win.refresh_all()

    def complete(self):
        appt = self._selected_scheduled()
        if not appt:
            return
        dlg = CompleteDialog(self)
        if dlg.exec():
            record, amount = dlg.values()
            self.db.insert("medical_records", {"appointment_id": appt["id"], **record})
            self.db.insert("bills", {
                "appointment_id": appt["id"], "amount": amount, "paid": False,
                "issued_at": datetime.now().strftime(DATETIME_FMT),
            })
            self.db.update("appointments", appt["id"], status="Completed")
            self.win.refresh_all()


class BillingPage(Page):
    title = "Billing"

    def __init__(self, db, window):
        super().__init__(db, window)
        bar = QHBoxLayout()
        self.only_unpaid = QCheckBox("Show unpaid only")
        self.only_unpaid.setChecked(True)
        self.only_unpaid.stateChanged.connect(self.refresh)
        pay = button("Mark as paid")
        pay.clicked.connect(self.pay)
        bar.addWidget(self.only_unpaid)
        bar.addStretch()
        bar.addWidget(pay)
        self.root.addLayout(bar)

        box = Panel("Bills", ["Bill ID", "Patient", "Amount", "Issued", "Status"])
        self.table = box.table
        self.root.addWidget(box, 1)

    def refresh(self):
        appts = {a["id"]: a for a in self.db.all("appointments")}
        names = {p["id"]: p["full_name"] for p in self.db.all("patients")}
        rows = []
        for b in self.db.all("bills"):
            if self.only_unpaid.isChecked() and b["paid"]:
                continue
            appt = appts.get(b["appointment_id"], {})
            rows.append({**b, "patient": names.get(appt.get("patient_id"), "?"),
                         "amount": f"{b['amount']:,.2f}",
                         "status": "Paid" if b["paid"] else "Unpaid"})
        fill_table(self.table, rows, ["id", "patient", "amount", "issued_at", "status"])

    def pay(self):
        bid = selected_id(self.table)
        bill = self.db.get("bills", bid) if bid is not None else None
        if not bill or bill["paid"]:
            return warn(self, "Select an unpaid bill first.")
        self.db.update("bills", bill["id"], paid=True)
        self.win.refresh_all()


# =========================================================== main window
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
        for i, (label, cls) in enumerate(self.NAV):
            b = QPushButton(label)
            b.setObjectName("navBtn")
            b.setCheckable(True)
            b.setCursor(Qt.CursorShape.PointingHandCursor)
            b.clicked.connect(lambda _, idx=i: self.go(idx))
            side.addWidget(b)
            self.nav_buttons.append(b)
            page = cls(db, self)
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
        lay = QHBoxLayout(bar)
        lay.setContentsMargins(24, 0, 28, 0)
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
        lay.addWidget(brand)
        lay.addWidget(sub)
        lay.addStretch()
        lay.addWidget(avatar)
        lay.addWidget(user)
        return bar

    def go(self, index):
        for i, b in enumerate(self.nav_buttons):
            b.setChecked(i == index)
        self.stack.setCurrentIndex(index)
        self.pages[index].refresh()

    def refresh_all(self):
        for p in self.pages:
            p.refresh()

    def closeEvent(self, event):
        self.db.close()
        super().closeEvent(event)


def main():
    app = QApplication(sys.argv)
    app.setStyleSheet(STYLE)
    win = MainWindow(Store())
    win.show()
    sys.exit(app.exec())


if __name__ == "__main__":
    main()