## CS 26 - Exam 2 Documentation
# Clinic Management System

## A. Program Overview

The Clinic Management System is a desktop application built with Python and PyQt6. It allows an administrator to register patients, schedule and manage appointments, record completed visits, create bills, and mark bills as paid.

The application stores data in a SQLite database named `clinic.db`. The database is created beside `ClinicManagementSystem.py` unless a different database path is supplied to `Store`.

The source code is organized into one program file:

- `ClinicManagementSystem.py` contains the SQLite data layer, PyQt6 interface, dialogs, page classes, validation, and application entry point.

## B. Problem Description

Clinic records can become difficult to maintain when patient, appointment, visit, and billing information are kept in separate or handwritten records. The application provides a centralized graphical interface for entering and retrieving related information.

**Inputs:** Patient name, date of birth, gender, phone number, address, appointment patient and date/time, appointment reason, visit diagnosis, prescription, notes, and bill amount.

**Processing:** The program validates required and date/time fields, creates and updates SQLite records, associates appointments with patients, associates medical records and bills with appointments, and updates the status of appointments and bills.

**Outputs:** Dashboard totals, patient and appointment tables, a patient history window, a bill list, validation warnings, and persistent SQLite data.

## C. Objectives

1. Display totals for patients, scheduled appointments, unpaid bills, and collected revenue.
2. Register and search for patients by name or phone number.
3. View a patient's appointment history and completed-visit details.
4. Schedule, filter, cancel, and complete appointments.
5. Record diagnosis, prescription, notes, and bill amount for a completed visit.
6. Display unpaid or all bills and mark unpaid bills as paid.
7. Preserve records in a local SQLite database between runs.

## D. Program Requirements and Features

- Dashboard with summary cards and recent records.
- Patient registration and live name/phone search.
- Patient appointment and medical-history view.
- Appointment booking with future date/time validation.
- Appointment status filtering and cancellation.
- Visit completion that records medical details and issues a bill.
- Bill filtering and payment status updates.
- Persistent SQLite storage with foreign-key enforcement.

## E. Program Structure

```text
codes/
└── ClinicManagementSystem.py
    ├── ValidationError
    ├── Store
    ├── UI styles and helper functions
    ├── Dialog classes
    ├── Page classes
    └── MainWindow and main()
```

Run the application from the program directory:

```text
python ClinicManagementSystem.py
```

## F. Data Structures Used

- **SQLite tables:** Patients, appointments, medical records, and bills are stored in separate related database tables.
- **Lists:** Database queries return lists of dictionary-like SQLite rows converted to dictionaries.
- **Dictionaries:** Records and table rows are represented as dictionaries.
- **Sets:** `Store` uses column allowlists to reject invalid table and column names.
- **Tuples:** The `NAV` list pairs navigation labels with page classes.
- **PyQt widgets:** Tables, forms, dialogs, buttons, combo boxes, date/time controls, and cards provide the graphical interface.

## G. Function and Responsibilities

### Data Layer

- `ValidationError` represents user-enterable or workflow validation failures.
- `Store.__init__` opens the SQLite database and creates the required tables.
- `Store._validate_table` and `Store._validate_columns` restrict operations to known tables and columns.
- `Store.all` retrieves ordered rows from a table.
- `Store.get` retrieves one record by ID.
- `Store.insert` inserts a record and returns its generated ID.
- `Store.update` updates selected fields on a record.
- `Store.close` closes the database connection.

### Interface Helpers

- `make_table` creates a configured read-only `QTableWidget`.
- `fill_table` loads dictionary records into a table and stores the record ID in the first item.
- `selected_id` returns the ID of the currently selected table row.
- `warn` displays a warning dialog.
- `button` creates a styled action button.

### Dialogs

- `PatientDialog` collects and validates a patient's personal information.
- `BookDialog` collects a patient, future date/time, and optional reason.
- `CompleteDialog` collects diagnosis, prescription, notes, and bill amount.
- `HistoryDialog` displays a selected patient's appointment history and available visit details.

### Pages

- `DashboardPage` calculates patient, scheduled appointment, unpaid bill, and revenue totals and displays recent records.
- `PatientsPage` provides live filtering and patient registration/history actions.
- `AppointmentsPage` filters appointments by status and provides booking, cancellation, and visit completion actions.
- `BillingPage` lists unpaid or all bills and allows an unpaid bill to be marked paid.

### Main Window

- `MainWindow` builds the top bar, navigation sidebar, and stacked page widgets.
- `MainWindow.go` changes the active page and refreshes it.
- `MainWindow.refresh_all` refreshes every page after a database change.
- `main` creates the QApplication, applies the stylesheet, and starts the Qt event loop.

## H. File Handling and Database Procedures

The `Store` class uses SQLite rather than JSON or text files. By default, it creates `clinic.db` beside the Python source file:

```python
db_path = Path(__file__).with_name("clinic.db")
```

The database contains these tables:

| Table | Key fields |
|---|---|
| `patients` | `id`, `full_name`, `dob`, `gender`, `phone`, `address`, `created_at` |
| `appointments` | `id`, `patient_id`, `appt_datetime`, `reason`, `status` |
| `medical_records` | `id`, `appointment_id`, `diagnosis`, `prescription`, `notes` |
| `bills` | `id`, `appointment_id`, `amount`, `paid`, `issued_at` |

Foreign keys are enabled for the database connection. Appointments reference patients, and medical records and bills reference appointments. Medical records and bills have one record per appointment through unique `appointment_id` constraints.

The application does not create manual backup or export files.

## I. Error Handling

- Empty required patient names and visit diagnoses are rejected.
- A future date of birth is rejected.
- An appointment date/time in the past is rejected.
- Booking without a registered patient is rejected.
- Completing or cancelling an appointment requires it to be currently scheduled.
- Paying a bill requires an existing, unpaid bill to be selected.
- SQLite foreign-key constraints help prevent records from referring to missing patients or appointments.
- All database values are inserted using parameterized SQL to reduce the risk of SQL injection.
- `ValidationError` workflows show a warning message before the dialog or operation is canceled.

## J. Testing, Debugging, and Results

Recommended checks for the complete application:

| Test | Expected Result |
|---|---|
| Start the application | The dashboard window opens successfully. |
| Register a patient | The patient appears in the Patients page and dashboard. |
| Search with a name or phone | Matching patients remain in the table. |
| View patient history | The history dialog shows that patient's appointments. |
| Book a future appointment | A scheduled appointment is added. |
| Cancel a scheduled appointment | Its status changes to `Cancelled`. |
| Complete a scheduled visit | A medical record and bill are created and the appointment becomes `Completed`. |
| Mark an unpaid bill paid | The bill status changes to `Paid` and collected revenue increases. |
| Enter an invalid date or empty required field | A validation warning appears and no invalid record is created. |

Expected integration behavior: opening, changing, closing, and reopening the application should preserve SQLite records.

## K. Conclusion

The Clinic Management System demonstrates a small PyQt6 desktop application using SQLite, foreign-key relationships, object-oriented page and dialog classes, input validation, tables, forms, and data refresh workflows. It provides core patient, appointment, medical-record, and billing features for a basic clinic administration environment.

It does not currently implement authentication, roles and permissions, doctor schedules, inventory, notifications, reporting exports, or a backup/restore interface.

## L. References

- [ClinicManagementSystem.py] — complete application source.
- [W3Schools](https://www.w3schools.com/)
- [GeeksforGeeks](https://www.geeksforgeeks.org/)
- [Github Copilot](https://github.com/features/copilot)
- [PyQt6 documentation](https://doc.qt.io/qtforpython-6/)
- [Python SQLite documentation](https://docs.python.org/3/library/sqlite3.html)
- [Python `pathlib` documentation](https://docs.python.org/3/library/pathlib.html)

# Submission checklist
- [ ] My report is saved as a `.md` file.
- [ ] All required sections are present.
- [ ] I explained actual uses of lists, tuples, dictionaries, and functions.
- [ ] I described modules, file handling, and error handling accurately.
- [ ] My test table contains at least five cases and genuine actual results.
- [ ] I explained debugging or verification without inventing evidence.
- [ ] Python snippets and Markdown tables display correctly.
- [ ] I checked spelling, sources, and academic integrity.
