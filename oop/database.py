import sqlite3
from datetime import date

class Database:
    def __init__(self):
        self.conn = sqlite3.connect("attendance.db")
        self.conn.execute("PRAGMA foreign_keys = ON")
        self.create_tables()

    def create_tables(self):
        self.conn.execute("""CREATE TABLE IF NOT EXISTS sections (
            section_id INTEGER PRIMARY KEY AUTOINCREMENT,
            section_name TEXT NOT NULL UNIQUE,
            course TEXT NOT NULL,
            year_level TEXT NOT NULL
        )""")
        self.conn.execute("""CREATE TABLE IF NOT EXISTS students (
            student_id TEXT PRIMARY KEY,
            name TEXT NOT NULL,
            course TEXT NOT NULL,
            year TEXT NOT NULL,
            section_id INTEGER,
            FOREIGN KEY(section_id) REFERENCES sections(section_id)
            ON DELETE SET NULL
        )""")
        # Upgrade an older database that does not yet have the section column.
        columns = [row[1] for row in self.conn.execute("PRAGMA table_info(students)")]
        if "section_id" not in columns:
            self.conn.execute("ALTER TABLE students ADD COLUMN section_id INTEGER")
        self.conn.execute("""CREATE TABLE IF NOT EXISTS attendance (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            student_id TEXT NOT NULL,
            attendance_date TEXT NOT NULL,
            status TEXT NOT NULL,
            FOREIGN KEY(student_id) REFERENCES students(student_id) ON DELETE CASCADE,
            UNIQUE(student_id, attendance_date)
        )""")
        self.conn.execute("""CREATE TABLE IF NOT EXISTS teachers (
            username TEXT PRIMARY KEY,
            password TEXT NOT NULL
        )""")
        self.conn.execute("INSERT OR IGNORE INTO teachers VALUES (?, ?)", ("teacher", "teacher123"))
        self.conn.commit()

    def login(self, username, password):
        return self.conn.execute("SELECT username FROM teachers WHERE username=? AND password=?", (username, password)).fetchone() is not None

    # Section CRUD
    def add_section(self, name, course, year_level):
        self.conn.execute("INSERT INTO sections (section_name, course, year_level) VALUES (?, ?, ?)", (name, course, year_level))
        self.conn.commit()

    def get_sections(self):
        return self.conn.execute("SELECT section_id, section_name, course, year_level FROM sections ORDER BY section_name").fetchall()

    def update_section(self, section_id, name, course, year_level):
        self.conn.execute("UPDATE sections SET section_name=?, course=?, year_level=? WHERE section_id=?", (name, course, year_level, section_id))
        self.conn.commit()

    def delete_section(self, section_id):
        self.conn.execute("DELETE FROM sections WHERE section_id=?", (section_id,))
        self.conn.commit()

    def search_sections(self, keyword):
        p = f"%{keyword}%"
        return self.conn.execute("SELECT section_id, section_name, course, year_level FROM sections WHERE section_name LIKE ? OR course LIKE ? OR year_level LIKE ? ORDER BY section_name", (p, p, p)).fetchall()

    # Student CRUD
    def add_student(self, student):
        self.conn.execute("INSERT INTO students (student_id, name, course, year, section_id) VALUES (?, ?, ?, ?, ?)", (student.student_id, student.name, student.course, student.year, student.section_id))
        self.conn.commit()

    def get_students(self):
        return self.conn.execute("""SELECT s.student_id, s.name, s.course, s.year, COALESCE(sec.section_name, 'Unassigned')
            FROM students s LEFT JOIN sections sec ON s.section_id=sec.section_id ORDER BY s.name""").fetchall()

    def get_students_for_section(self, section_id):
        return self.conn.execute("SELECT student_id, name, course, year FROM students WHERE section_id=? ORDER BY name", (section_id,)).fetchall()

    def update_student(self, student):
        self.conn.execute("UPDATE students SET name=?, course=?, year=?, section_id=? WHERE student_id=?", (student.name, student.course, student.year, student.section_id, student.student_id))
        self.conn.commit()

    def delete_student(self, student_id):
        self.conn.execute("DELETE FROM students WHERE student_id=?", (student_id,))
        self.conn.commit()

    def search_students(self, keyword):
        p = f"%{keyword}%"
        return self.conn.execute("""SELECT s.student_id, s.name, s.course, s.year, COALESCE(sec.section_name, 'Unassigned')
            FROM students s LEFT JOIN sections sec ON s.section_id=sec.section_id
            WHERE s.student_id LIKE ? OR s.name LIKE ? OR s.course LIKE ? OR s.year LIKE ? OR sec.section_name LIKE ? ORDER BY s.name""", (p, p, p, p, p)).fetchall()

    def get_student_section_id(self, student_id):
        row = self.conn.execute("SELECT section_id FROM students WHERE student_id=?", (student_id,)).fetchone()
        return row[0] if row else None

    def save_attendance(self, attendance):
        self.conn.execute("INSERT INTO attendance (student_id, attendance_date, status) VALUES (?, ?, ?)", (attendance.student_id, attendance.attendance_date, attendance.status))
        self.conn.commit()

    def get_attendance(self, section_id=None):
        query = """SELECT a.student_id, s.name, a.attendance_date, a.status, COALESCE(sec.section_name, 'Unassigned')
            FROM attendance a JOIN students s ON a.student_id=s.student_id
            LEFT JOIN sections sec ON s.section_id=sec.section_id"""
        if section_id:
            query += " WHERE s.section_id=?"
            return self.conn.execute(query + " ORDER BY a.attendance_date DESC, s.name", (section_id,)).fetchall()
        return self.conn.execute(query + " ORDER BY a.attendance_date DESC, s.name").fetchall()

    def search_attendance(self, keyword, section_id=None):
        p = f"%{keyword}%"
        query = """SELECT a.student_id, s.name, a.attendance_date, a.status, COALESCE(sec.section_name, 'Unassigned')
            FROM attendance a JOIN students s ON a.student_id=s.student_id
            LEFT JOIN sections sec ON s.section_id=sec.section_id
            WHERE (a.student_id LIKE ? OR s.name LIKE ? OR a.attendance_date LIKE ? OR a.status LIKE ? OR sec.section_name LIKE ?)"""
        args = [p, p, p, p, p]
        if section_id:
            query += " AND s.section_id=?"
            args.append(section_id)
        return self.conn.execute(query + " ORDER BY a.attendance_date DESC, s.name", args).fetchall()

    def dashboard_counts(self):
        total = self.conn.execute("SELECT COUNT(*) FROM students").fetchone()[0]
        today = date.today().isoformat()
        present = self.conn.execute("SELECT COUNT(*) FROM attendance WHERE attendance_date=? AND status='Present'", (today,)).fetchone()[0]
        absent = self.conn.execute("SELECT COUNT(*) FROM attendance WHERE attendance_date=? AND status='Absent'", (today,)).fetchone()[0]
        records = self.conn.execute("SELECT COUNT(*) FROM attendance").fetchone()[0]
        return total, present, absent, records

    def close(self):
        self.conn.close()