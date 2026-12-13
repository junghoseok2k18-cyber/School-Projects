from PyQt6.QtCore import Qt
from PyQt6.QtWidgets import (
    QDialog,
    QDialogButtonBox,
    QFrame,
    QFormLayout,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QPushButton,
    QTableWidget,
    QTableWidgetItem,
    QVBoxLayout,
    QHeaderView,
    QAbstractItemView,
    QMessageBox,
)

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
#navBtn {{ text-align: left; padding: 11px 14px; border: none; border-radius: 4px;
    font-size: 15px; color: #475569; background: transparent; }}
#navBtn:hover {{ background: #f1f5f9; }}
#navBtn:checked {{ background: {ACCENT}; color: white; }}
#pageTitle {{ font-size: 24px; font-weight: 700; color: #334155; }}
#card, #panel {{ background: white; border: 1px solid #e2e8f0; border-radius: 4px; }}
#cardValue {{ font-size: 32px; font-weight: 700; color: #334155; border: none; }}
#cardLabel {{ font-size: 15px; color: #64748b; border: none; }}
#cardIcon {{ background: {ACCENT}; color: white; border-radius: 4px;
    font-size: 18px; border: none; }}
#panelHeader {{ font-size: 13px; font-weight: 700; padding: 9px 18px;
    background: #f8fafc; border: none; border-bottom: 1px solid #e2e8f0;
    border-top-left-radius: 4px; border-top-right-radius: 4px; }}
QTableWidget {{ border: none; background: white; gridline-color: transparent;
    selection-background-color: #e0f2fe; selection-color: #0f172a; outline: 0; }}
QTableWidget::item {{ padding: 6px 8px; border: none; }}
QHeaderView::section {{ background: white; border: none; color: #64748b;
    font-weight: 400; padding: 8px; text-align: left; }}
QPushButton#primary {{ background: {ACCENT}; color: white; border: none;
    border-radius: 4px; padding: 8px 16px; font-weight: 600; }}
QPushButton#primary:hover {{ background: #2589b6; }}
QPushButton#primary:disabled {{ background: #94c9e0; }}
QPushButton#secondary {{ background: white; color: #475569;
    border: 1px solid #cbd5e1; border-radius: 4px; padding: 8px 16px; }}
QPushButton#secondary:hover {{ background: #f1f5f9; }}
QPushButton#danger {{ background: white; color: #dc2626;
    border: 1px solid #fca5a5; border-radius: 4px; padding: 8px 16px; }}
QPushButton#danger:hover {{ background: #fef2f2; }}
QLineEdit, QComboBox, QDateEdit, QDateTimeEdit, QDoubleSpinBox, QPlainTextEdit {{
    background: white; border: 1px solid #cbd5e1; border-radius: 4px;
    padding: 6px 10px; min-height: 20px; }}
QLineEdit:focus, QComboBox:focus, QDateEdit:focus, QDateTimeEdit:focus,
QDoubleSpinBox:focus, QPlainTextEdit:focus {{ border: 1px solid {ACCENT}; }}
"""


def make_table(headers):
    table = QTableWidget(0, len(headers))
    table.setHorizontalHeaderLabels(headers)
    table.verticalHeader().setVisible(False)
    table.setEditTriggers(QAbstractItemView.EditTrigger.NoEditTriggers)
    table.setSelectionBehavior(QAbstractItemView.SelectionBehavior.SelectRows)
    table.setSelectionMode(QAbstractItemView.SelectionMode.SingleSelection)
    table.setShowGrid(False)
    table.setFocusPolicy(Qt.FocusPolicy.NoFocus)
    table.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeMode.Stretch)
    table.horizontalHeader().setHighlightSections(False)
    table.horizontalHeader().setDefaultAlignment(
        Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignVCenter
    )
    table.verticalHeader().setDefaultSectionSize(38)
    for index, header in enumerate(headers):
        if header in ("ID", "Bill ID", "Time", "Issued", "DOB", "Gender",
                      "Registered", "Status", "Amount"):
            table.horizontalHeader().setSectionResizeMode(
                index, QHeaderView.ResizeMode.ResizeToContents
            )
    return table


def fill_table(table, rows, keys, id_key="id"):
    table.setRowCount(len(rows))
    for row_index, row in enumerate(rows):
        for column_index, key in enumerate(keys):
            value = row.get(key)
            item = QTableWidgetItem("" if value is None else str(value))
            if column_index == 0:
                item.setData(Qt.ItemDataRole.UserRole, row.get(id_key))
            table.setItem(row_index, column_index, item)


def selected_id(table):
    row = table.currentRow()
    if row < 0:
        return None
    return table.item(row, 0).data(Qt.ItemDataRole.UserRole)


def warn(parent, message):
    QMessageBox.warning(parent, "Cannot continue", message)


def button(text, kind="primary"):
    control = QPushButton(text)
    control.setObjectName(kind)
    control.setCursor(Qt.CursorShape.PointingHandCursor)
    return control


class Panel(QFrame):
    def __init__(self, title, headers):
        super().__init__()
        self.setObjectName("panel")
        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(0)
        heading = QLabel(title)
        heading.setObjectName("panelHeader")
        self.table = make_table(headers)
        layout.addWidget(heading)
        layout.addWidget(self.table)


class StatCard(QFrame):
    def __init__(self, label, icon):
        super().__init__()
        self.setObjectName("card")
        self.setMinimumHeight(110)
        self.value = QLabel("0")
        self.value.setObjectName("cardValue")
        text = QLabel(label)
        text.setObjectName("cardLabel")
        icon_label = QLabel(icon)
        icon_label.setObjectName("cardIcon")
        icon_label.setFixedSize(46, 46)
        icon_label.setAlignment(Qt.AlignmentFlag.AlignCenter)

        left = QVBoxLayout()
        left.addStretch()
        left.addWidget(self.value)
        left.addWidget(text)
        left.addStretch()
        layout = QHBoxLayout(self)
        layout.setContentsMargins(22, 12, 22, 12)
        layout.addLayout(left)
        layout.addStretch()
        layout.addWidget(icon_label, alignment=Qt.AlignmentFlag.AlignTop)
        layout.setAlignment(icon_label, Qt.AlignmentFlag.AlignTop)

    def set_value(self, value):
        self.value.setText(str(value))


class BaseDialog(QDialog):
    def __init__(self, parent, title, width=420):
        super().__init__(parent)
        self.setWindowTitle(title)
        self.setMinimumWidth(width)
        self.form = QFormLayout()
        self.form.setVerticalSpacing(12)
        buttons = QDialogButtonBox(
            QDialogButtonBox.StandardButton.Ok | QDialogButtonBox.StandardButton.Cancel
        )
        buttons.accepted.connect(self._try_accept)
        buttons.rejected.connect(self.reject)
        layout = QVBoxLayout(self)
        layout.setContentsMargins(22, 22, 22, 18)
        layout.setSpacing(16)
        layout.addLayout(self.form)
        layout.addWidget(buttons)

    def _try_accept(self):
        try:
            self.validate()
        except ValidationError as error:
            warn(self, str(error))
            return
        self.accept()

    def validate(self):
        raise NotImplementedError


class ValidationError(Exception):
    pass
