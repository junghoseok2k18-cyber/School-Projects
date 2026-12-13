import sqlite3
from pathlib import Path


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
        return [self._as_dict(row, table) for row in rows]

    def get(self, table, record_id):
        self._validate_table(table)
        row = self.connection.execute(
            f"SELECT * FROM {table} WHERE id = ?", (record_id,)
        ).fetchone()
        return self._as_dict(row, table) if row is not None else None

    def insert(self, table, values):
        self._validate_columns(table, values)
        if not values:
            raise ValueError("At least one value is required.")
        columns = list(values)
        placeholders = ", ".join("?" for _ in columns)
        sql = f"INSERT INTO {table} ({', '.join(columns)}) VALUES ({placeholders})"
        with self.connection:
            cursor = self.connection.execute(sql, [values[column] for column in columns])
        return cursor.lastrowid

    def update(self, table, record_id, **values):
        self._validate_columns(table, values)
        if not values:
            raise ValueError("At least one value is required.")
        assignments = ", ".join(f"{column} = ?" for column in values)
        sql = f"UPDATE {table} SET {assignments} WHERE id = ?"
        with self.connection:
            self.connection.execute(sql, [*values.values(), record_id])

    def close(self):
        self.connection.close()
