from datetime import datetime

from PyQt6.QtWidgets import (
    QHBoxLayout,
    QLabel,
    QVBoxLayout,
    QWidget,
    QLineEdit,
    QComboBox,
    QCheckBox,
)

from clinic_dialogs import (
    BookDialog,
    CompleteDialog,
    HistoryDialog,
    PatientDialog,
)
from clinic_ui import (
    Panel,
    StatCard,
    button,
    fill_table,
    selected_id,
    warn,
)

DATETIME_FMT = "%Y-%m-%d %H:%M"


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
        heading = QLabel(self.title)
        heading.setObjectName("pageTitle")
        self.root.addWidget(heading)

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
        self.c_revenue = StatCard("Revenue collected", "₱")
        for card in (self.c_patients, self.c_appts, self.c_unpaid, self.c_revenue):
            grid.addWidget(card)
        self.root.addLayout(grid)

        panels = QHBoxLayout()
        panels.setSpacing(20)
        self.upcoming = Panel(
            "Upcoming appointments", ["Patient", "Time", "Reason", "Status"]
        )
        self.recent = Panel(
            "New registered patients", ["Name", "Gender", "Registered", "Phone"]
        )
        panels.addWidget(self.upcoming)
        panels.addWidget(self.recent)
        self.root.addLayout(panels)
        self.root.addStretch()
        for panel in (self.upcoming, self.recent):
            panel.table.setFixedHeight(34 + 38 * 8)

    def refresh(self):
        patients = self.db.all("patients")
        names = {patient["id"]: patient["full_name"] for patient in patients}
        appointments = self.db.all("appointments")
        bills = self.db.all("bills")

        scheduled = [
            appointment for appointment in appointments
            if appointment["status"] == "Scheduled"
        ]
        self.c_patients.set_value(len(patients))
        self.c_appts.set_value(len(scheduled))
        self.c_unpaid.set_value(sum(1 for bill in bills if not bill["paid"]))
        self.c_revenue.set_value(
            f"{sum(bill['amount'] for bill in bills if bill['paid']):,.2f}"
        )

        scheduled.sort(key=lambda appointment: appointment["appt_datetime"])
        rows = [
            {**appointment, "patient": names.get(appointment["patient_id"], "?")}
            for appointment in scheduled[:8]
        ]
        fill_table(
            self.upcoming.table,
            rows,
            ["patient", "appt_datetime", "reason", "status"],
        )

        newest = sorted(patients, key=lambda patient: patient["id"], reverse=True)[:8]
        rows = [
            {**patient, "created_at": patient["created_at"].split(" ")[0]}
            for patient in newest
        ]
        fill_table(
            self.recent.table,
            rows,
            ["full_name", "gender", "created_at", "phone"],
        )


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
        history = button("View history", "secondary")
        history.clicked.connect(self.view_history)
        bar.addWidget(self.search)
        bar.addStretch()
        bar.addWidget(history)
        bar.addWidget(add)
        self.root.addLayout(bar)

        box = Panel(
            "All patients", ["ID", "Name", "DOB", "Gender", "Phone", "Address"]
        )
        self.table = box.table
        self.table.doubleClicked.connect(self.view_history)
        self.root.addWidget(box, 1)

    def refresh(self):
        term = self.search.text().strip().lower()
        rows = [
            patient for patient in self.db.all("patients")
            if term in patient["full_name"].lower()
            or term in (patient.get("phone") or "").lower()
        ]
        rows.sort(key=lambda patient: patient["full_name"].lower())
        fill_table(
            self.table,
            rows,
            ["id", "full_name", "dob", "gender", "phone", "address"],
        )

    def add_patient(self):
        dialog = PatientDialog(self)
        if dialog.exec():
            self.db.insert("patients", dialog.values())
            self.win.refresh_all()

    def view_history(self):
        patient_id = selected_id(self.table)
        if patient_id is None:
            return warn(self, "Select a patient first.")
        patient = self.db.get("patients", patient_id)
        HistoryDialog(self, self.db, patient).exec()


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

        box = Panel(
            "Appointments", ["ID", "Patient", "Time", "Reason", "Status"]
        )
        self.table = box.table
        self.root.addWidget(box, 1)

    def refresh(self):
        names = {
            patient["id"]: patient["full_name"]
            for patient in self.db.all("patients")
        }
        status = self.filter.currentText()
        rows = [
            {**appointment, "patient": names.get(appointment["patient_id"], "?")}
            for appointment in self.db.all("appointments")
            if status == "All" or appointment["status"] == status
        ]
        rows.sort(key=lambda appointment: appointment["appt_datetime"])
        fill_table(
            self.table,
            rows,
            ["id", "patient", "appt_datetime", "reason", "status"],
        )

    def _selected_scheduled(self):
        appointment_id = selected_id(self.table)
        appointment = (
            self.db.get("appointments", appointment_id)
            if appointment_id is not None else None
        )
        if not appointment or appointment["status"] != "Scheduled":
            warn(self, "Select a scheduled appointment first.")
            return None
        return appointment

    def book(self):
        if not self.db.all("patients"):
            return warn(self, "Register a patient first.")
        dialog = BookDialog(self, self.db)
        if dialog.exec():
            self.db.insert("appointments", dialog.values())
            self.win.refresh_all()

    def cancel(self):
        appointment = self._selected_scheduled()
        if appointment:
            self.db.update(
                "appointments", appointment["id"], status="Cancelled"
            )
            self.win.refresh_all()

    def complete(self):
        appointment = self._selected_scheduled()
        if not appointment:
            return
        dialog = CompleteDialog(self)
        if dialog.exec():
            record, amount = dialog.values()
            self.db.insert(
                "medical_records",
                {"appointment_id": appointment["id"], **record},
            )
            self.db.insert(
                "bills",
                {
                    "appointment_id": appointment["id"],
                    "amount": amount,
                    "paid": False,
                    "issued_at": datetime.now().strftime(DATETIME_FMT),
                },
            )
            self.db.update(
                "appointments", appointment["id"], status="Completed"
            )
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
        appointments = {
            appointment["id"]: appointment
            for appointment in self.db.all("appointments")
        }
        names = {
            patient["id"]: patient["full_name"]
            for patient in self.db.all("patients")
        }
        rows = []
        for bill in self.db.all("bills"):
            if self.only_unpaid.isChecked() and bill["paid"]:
                continue
            appointment = appointments.get(bill["appointment_id"], {})
            rows.append({
                **bill,
                "patient": names.get(appointment.get("patient_id"), "?"),
                "amount": f"{bill['amount']:,.2f}",
                "status": "Paid" if bill["paid"] else "Unpaid",
            })
        fill_table(
            self.table,
            rows,
            ["id", "patient", "amount", "issued_at", "status"],
        )

    def pay(self):
        bill_id = selected_id(self.table)
        bill = self.db.get("bills", bill_id) if bill_id is not None else None
        if not bill or bill["paid"]:
            return warn(self, "Select an unpaid bill first.")
        self.db.update("bills", bill["id"], paid=True)
        self.win.refresh_all()
