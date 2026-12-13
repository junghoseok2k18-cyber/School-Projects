from datetime import datetime

from PyQt6.QtCore import QDate, QDateTime
from PyQt6.QtWidgets import (
    QComboBox,
    QDateEdit,
    QDateTimeEdit,
    QDialog,
    QDoubleSpinBox,
    QLineEdit,
    QPlainTextEdit,
    QVBoxLayout,
)

from clinic_ui import BaseDialog, ValidationError, fill_table, make_table

DATE_FMT = "%Y-%m-%d"
DATETIME_FMT = "%Y-%m-%d %H:%M"


class PatientDialog(BaseDialog):
    def __init__(self, parent):
        super().__init__(parent, "Register patient")
        self.name = QLineEdit()
        self.dob = QDateEdit(QDate(1990, 1, 1))
        self.dob.setCalendarPopup(True)
        self.dob.setDisplayFormat(DATE_FMT.replace("%Y", "yyyy").replace("%m", "MM").replace("%d", "dd"))
        self.dob.setMaximumDate(QDate.currentDate())
        self.gender = QComboBox()
        self.gender.addItems(["Male", "Female", "Other"])
        self.phone = QLineEdit()
        self.address = QLineEdit()
        for label, widget in [
            ("Full name *", self.name),
            ("Date of birth *", self.dob),
            ("Gender *", self.gender),
            ("Phone", self.phone),
            ("Address", self.address),
        ]:
            self.form.addRow(label, widget)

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
        for patient in db.all("patients"):
            self.patient.addItem(
                f"{patient['full_name']}  (ID {patient['id']})",
                patient["id"],
            )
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
        self.amount.setPrefix("₱ ")
        self.form.addRow("Diagnosis *", self.diagnosis)
        self.form.addRow("Prescription", self.prescription)
        self.form.addRow("Notes", self.notes)
        self.form.addRow("Bill amount *", self.amount)

    def validate(self):
        if not self.diagnosis.text().strip():
            raise ValidationError("Diagnosis is required.")

    def values(self):
        return (
            {
                "diagnosis": self.diagnosis.text().strip(),
                "prescription": self.prescription.text().strip() or None,
                "notes": self.notes.toPlainText().strip() or None,
            },
            round(self.amount.value(), 2),
        )


class HistoryDialog(QDialog):
    def __init__(self, parent, db, patient):
        super().__init__(parent)
        self.setWindowTitle(f"History - {patient['full_name']}")
        self.resize(720, 420)
        records = {row["appointment_id"]: row for row in db.all("medical_records")}
        rows = []
        for appointment in db.all("appointments"):
            if appointment["patient_id"] == patient["id"]:
                record = records.get(appointment["id"], {})
                rows.append({
                    **appointment,
                    "diagnosis": record.get("diagnosis"),
                    "prescription": record.get("prescription"),
                })
        rows.sort(key=lambda row: row["appt_datetime"], reverse=True)
        table = make_table(["Time", "Status", "Diagnosis", "Prescription"])
        fill_table(table, rows, ["appt_datetime", "status", "diagnosis", "prescription"])
        layout = QVBoxLayout(self)
        layout.addWidget(table)
