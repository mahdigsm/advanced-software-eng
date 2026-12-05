import sqlite3
from fastapi import FastAPI, HTTPException
from pydantic import BaseModel

app = FastAPI(title="Student Service API")


class StudentCreate(BaseModel):
    """Schema for creating a new student."""
    name: str
    major: str
    university: str


class StudentService:
    """Service class that manages student records in SQLite."""

    def __init__(self, db_name: str = "students.db"):
        self.db_name = db_name
        self.create_table()

    def _get_connection(self):
        conn = sqlite3.connect(self.db_name)
        conn.row_factory = sqlite3.Row
        return conn

    def create_table(self):
        with self._get_connection() as conn:
            conn.execute(
                """
                CREATE TABLE IF NOT EXISTS students (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    name TEXT NOT NULL,
                    major TEXT NOT NULL,
                    university TEXT NOT NULL
                )
                """
            )
            conn.commit()

    def add_student(self, student: StudentCreate):
        with self._get_connection() as conn:
            cursor = conn.execute(
                "INSERT INTO students (name, major, university) VALUES (?, ?, ?)",
                (student.name, student.major, student.university),
            )
            conn.commit()
            return {
                "id": cursor.lastrowid,
                "name": student.name,
                "major": student.major,
                "university": student.university,
            }

    def get_all_students(self):
        with self._get_connection() as conn:
            rows = conn.execute("SELECT * FROM students").fetchall()
            return [dict(row) for row in rows]

    def get_student(self, student_id: int):
        with self._get_connection() as conn:
            row = conn.execute(
                "SELECT * FROM students WHERE id = ?",
                (student_id,),
            ).fetchone()
            return dict(row) if row else None

    def delete_student(self, student_id: int):
        with self._get_connection() as conn:
            cursor = conn.execute(
                "DELETE FROM students WHERE id = ?",
                (student_id,),
            )
            conn.commit()
            return cursor.rowcount > 0


student_service = StudentService()


@app.post("/students", status_code=201)
def create_student(student: StudentCreate):
    return student_service.add_student(student)


@app.get("/students")
def get_students():
    return student_service.get_all_students()


@app.get("/students/{student_id}")
def get_student(student_id: int):
    student = student_service.get_student(student_id)
    if not student:
        raise HTTPException(status_code=404, detail="Student not found")
    return student


@app.delete("/students/{student_id}")
def delete_student(student_id: int):
    deleted = student_service.delete_student(student_id)
    if not deleted:
        raise HTTPException(status_code=404, detail="Student not found")
    return {"message": "Student deleted successfully"}
