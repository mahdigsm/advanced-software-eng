"""University Library Catalog & Reservation Service (RESTful SOA Demo).

Designed and documented according to Ian Sommerville, Software Engineering (9th Ed.),
Chapter 19 (Service-oriented Architecture - Section 19.2 Service Engineering).

Operations:
- SearchBooks       (GET    /api/v1/books)
- LookupBook        (GET    /api/v1/books/{isbn})
- CheckAvailability (GET    /api/v1/books/{isbn}/availability)
- ReserveBook       (POST   /api/v1/reservations)
- CancelReservation (DELETE /api/v1/reservations/{reservation_id}?studentId=...)

Discovery & Contract Endpoints:
- GET /health
- GET /service-info   (Sommerville Ch.19 Slide 39 service description)
- GET /wsdl           (WSDL 2.0 XML contract matching Sommerville Ch.19 Slides 15-19)
- GET /docs           (Swagger UI)
- GET /redoc          (ReDoc)
- GET /openapi.json   (OpenAPI 3.x specification)
"""

from __future__ import annotations

import os
import re
import sqlite3
import uuid
from contextlib import asynccontextmanager
from datetime import date, datetime, timedelta, timezone
from pathlib import Path
from typing import Any, Optional

from fastapi import FastAPI, Query, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse, Response
from pydantic import BaseModel, Field

BASE_DIR = Path(__file__).resolve().parent
WSDL_PATH = BASE_DIR / "service.wsdl"
SERVICE_VERSION = "1.0.0"

ISBN_PATTERN = re.compile(r"^\d{10}(\d{3})?$")
STUDENT_ID_PATTERN = re.compile(r"^\d{9}$")

SEED_BOOKS = [
    (
        "9780137035151",
        "Software Engineering (9th Edition)",
        "Ian Sommerville",
        "Software Engineering",
        2010,
        3,
        3,
    ),
    (
        "9780132350884",
        "Clean Code",
        "Robert C. Martin",
        "Software Engineering",
        2008,
        2,
        2,
    ),
    (
        "9780201633610",
        "Design Patterns",
        "Erich Gamma et al.",
        "Architecture",
        1994,
        1,
        1,
    ),
    (
        "9780133943030",
        "Software Engineering (10th Edition)",
        "Ian Sommerville",
        "Software Engineering",
        2015,
        1,
        0,
    ),
    (
        "9780134757599",
        "Refactoring (2nd Edition)",
        "Martin Fowler",
        "Software Engineering",
        2018,
        2,
        2,
    ),
]


# ---------------------------------------------------------------------------
# Error Handling (matches Sommerville Figure 19.10 *Fault + errCode convention)
# ---------------------------------------------------------------------------


class ServiceFault(Exception):
    """Domain fault reported to service consumers without imposing handling logic."""

    def __init__(
        self,
        status_code: int,
        err_code: int,
        code: str,
        message: str,
        details: Optional[str] = None,
    ) -> None:
        super().__init__(message)
        self.status_code = status_code
        self.err_code = err_code
        self.code = code
        self.message = message
        self.details = details


def fault_response(
    status_code: int,
    err_code: int,
    code: str,
    message: str,
    details: Optional[str] = None,
) -> JSONResponse:
    return JSONResponse(
        status_code=status_code,
        content={
            "error": {
                "errCode": err_code,
                "code": code,
                "message": message,
                "details": details,
            }
        },
    )


# ---------------------------------------------------------------------------
# Input / Output / Fault Schemas (Message Design)
# ---------------------------------------------------------------------------


class FaultDetail(BaseModel):
    errCode: int = Field(..., examples=[3])
    code: str = Field(..., examples=["BOOK_NOT_FOUND"])
    message: str = Field(..., examples=["No book found with the provided ISBN."])
    details: Optional[str] = Field(default=None, examples=["isbn=9780000000000"])


class FaultEnvelope(BaseModel):
    error: FaultDetail


class BookItem(BaseModel):
    isbn: str
    title: str
    author: str
    category: str
    publishedYear: int
    totalCopies: int
    availableCopies: int


class SearchBooksOut(BaseModel):
    total: int
    items: list[BookItem]


class AvailabilityOut(BaseModel):
    isbn: str
    title: str
    totalCopies: int
    availableCopies: int
    isAvailable: bool
    nextAvailableDate: Optional[str] = Field(
        default=None,
        description="ISO date (YYYY-MM-DD) of earliest expected return if unavailable.",
    )


class ReserveBookIn(BaseModel):
    studentId: str = Field(
        ...,
        description="9-digit university student ID.",
        examples=["405119251"],
    )
    isbn: str = Field(
        ...,
        description="10- or 13-digit ISBN (hyphens allowed).",
        examples=["9780137035151"],
    )
    days: int = Field(
        ...,
        description="Reservation duration in days (1 to 14).",
        examples=[7],
    )


class ReserveBookOut(BaseModel):
    reservationId: str
    studentId: str
    isbn: str
    title: str
    reservedAt: str
    dueDate: str
    status: str


class CancelReservationOut(BaseModel):
    reservationId: str
    isbn: str
    status: str
    cancelledAt: str


# ---------------------------------------------------------------------------
# Service Core (Encapsulated Business Logic + SQLite Persistence)
# ---------------------------------------------------------------------------


def normalize_isbn(raw_isbn: str) -> str:
    cleaned = raw_isbn.replace("-", "").replace(" ", "").strip()
    if not ISBN_PATTERN.match(cleaned):
        raise ServiceFault(
            status_code=400,
            err_code=2,
            code="INVALID_ISBN",
            message="ISBN must contain exactly 10 or 13 digits.",
            details=f"isbn={raw_isbn}",
        )
    return cleaned


def validate_student_id(student_id: str) -> str:
    cleaned = student_id.strip()
    if not STUDENT_ID_PATTERN.match(cleaned):
        raise ServiceFault(
            status_code=400,
            err_code=4,
            code="INVALID_STUDENT_ID",
            message="studentId must be exactly 9 numeric digits.",
            details=f"studentId={student_id}",
        )
    return cleaned


class LibraryService:
    """Stateless-interface library business service backed by SQLite."""

    def __init__(self, db_path: Optional[Path] = None) -> None:
        env_path = os.getenv("LIBRARY_DB_PATH")
        self.db_path = Path(env_path) if env_path else (db_path or BASE_DIR / "library.db")
        self.init_db()

    def _connect(self) -> sqlite3.Connection:
        conn = sqlite3.connect(self.db_path)
        conn.row_factory = sqlite3.Row
        conn.execute("PRAGMA foreign_keys = ON;")
        return conn

    def init_db(self) -> None:
        self.db_path.parent.mkdir(parents=True, exist_ok=True)
        with self._connect() as conn:
            conn.execute(
                """
                CREATE TABLE IF NOT EXISTS books (
                    isbn TEXT PRIMARY KEY,
                    title TEXT NOT NULL,
                    author TEXT NOT NULL,
                    category TEXT NOT NULL,
                    published_year INTEGER NOT NULL,
                    total_copies INTEGER NOT NULL CHECK (total_copies >= 0),
                    available_copies INTEGER NOT NULL CHECK (available_copies >= 0)
                )
                """
            )
            conn.execute(
                """
                CREATE TABLE IF NOT EXISTS reservations (
                    reservation_id TEXT PRIMARY KEY,
                    student_id TEXT NOT NULL,
                    isbn TEXT NOT NULL,
                    reserved_at TEXT NOT NULL,
                    due_date TEXT NOT NULL,
                    status TEXT NOT NULL CHECK (status IN ('ACTIVE', 'CANCELLED')),
                    cancelled_at TEXT,
                    FOREIGN KEY (isbn) REFERENCES books(isbn)
                )
                """
            )
            existing = conn.execute("SELECT COUNT(*) FROM books").fetchone()[0]
            if existing == 0:
                conn.executemany(
                    """
                    INSERT INTO books (
                        isbn, title, author, category, published_year,
                        total_copies, available_copies
                    ) VALUES (?, ?, ?, ?, ?, ?, ?)
                    """,
                    SEED_BOOKS,
                )
            conn.commit()

    @staticmethod
    def _row_to_book(row: sqlite3.Row) -> dict[str, Any]:
        return {
            "isbn": row["isbn"],
            "title": row["title"],
            "author": row["author"],
            "category": row["category"],
            "publishedYear": row["published_year"],
            "totalCopies": row["total_copies"],
            "availableCopies": row["available_copies"],
        }

    def health_check(self) -> dict[str, Any]:
        with self._connect() as conn:
            book_count = conn.execute("SELECT COUNT(*) FROM books").fetchone()[0]
            active_res = conn.execute(
                "SELECT COUNT(*) FROM reservations WHERE status = 'ACTIVE'"
            ).fetchone()[0]
        return {
            "status": "ok",
            "service": "LibraryCatalogAndReservationService",
            "version": SERVICE_VERSION,
            "booksCount": book_count,
            "activeReservations": active_res,
            "timestamp": datetime.now(timezone.utc).isoformat(),
        }

    def search_books(
        self, query: Optional[str] = None, category: Optional[str] = None
    ) -> dict[str, Any]:
        clauses: list[str] = []
        params: list[Any] = []

        if query is not None:
            q = query.strip()
            if not q or len(q) > 100:
                raise ServiceFault(
                    status_code=400,
                    err_code=1,
                    code="INVALID_QUERY",
                    message="Search query must be between 1 and 100 non-whitespace characters.",
                    details=f"query_length={len(q)}",
                )
            pattern = f"%{q}%"
            clauses.append("(title LIKE ? OR author LIKE ? OR isbn LIKE ?)")
            params.extend([pattern, pattern, pattern])

        if category is not None:
            cat = category.strip()
            if not cat or len(cat) > 60:
                raise ServiceFault(
                    status_code=400,
                    err_code=1,
                    code="INVALID_QUERY",
                    message="Category filter must be between 1 and 60 characters.",
                    details=f"category_length={len(cat)}",
                )
            clauses.append("LOWER(category) = LOWER(?)")
            params.append(cat)

        sql = "SELECT * FROM books"
        if clauses:
            sql += " WHERE " + " AND ".join(clauses)
        sql += " ORDER BY title ASC"

        with self._connect() as conn:
            rows = conn.execute(sql, params).fetchall()
        items = [self._row_to_book(r) for r in rows]
        return {"total": len(items), "items": items}

    def lookup_book(self, raw_isbn: str) -> dict[str, Any]:
        isbn = normalize_isbn(raw_isbn)
        with self._connect() as conn:
            row = conn.execute("SELECT * FROM books WHERE isbn = ?", (isbn,)).fetchone()
        if row is None:
            raise ServiceFault(
                status_code=404,
                err_code=3,
                code="BOOK_NOT_FOUND",
                message="No book found with the provided ISBN.",
                details=f"isbn={isbn}",
            )
        return self._row_to_book(row)

    def check_availability(self, raw_isbn: str) -> dict[str, Any]:
        isbn = normalize_isbn(raw_isbn)
        with self._connect() as conn:
            row = conn.execute("SELECT * FROM books WHERE isbn = ?", (isbn,)).fetchone()
            if row is None:
                raise ServiceFault(
                    status_code=404,
                    err_code=3,
                    code="BOOK_NOT_FOUND",
                    message="No book found with the provided ISBN.",
                    details=f"isbn={isbn}",
                )
            available = row["available_copies"]
            next_date: Optional[str] = None
            if available == 0:
                due_row = conn.execute(
                    """
                    SELECT MIN(due_date) AS earliest_due
                    FROM reservations
                    WHERE isbn = ? AND status = 'ACTIVE'
                    """,
                    (isbn,),
                ).fetchone()
                if due_row and due_row["earliest_due"]:
                    next_date = due_row["earliest_due"]
                else:
                    next_date = (date.today() + timedelta(days=7)).isoformat()

        return {
            "isbn": row["isbn"],
            "title": row["title"],
            "totalCopies": row["total_copies"],
            "availableCopies": available,
            "isAvailable": available > 0,
            "nextAvailableDate": next_date,
        }

    def reserve_book(self, payload: ReserveBookIn) -> dict[str, Any]:
        student_id = validate_student_id(payload.studentId)
        isbn = normalize_isbn(payload.isbn)
        if not (1 <= payload.days <= 14):
            raise ServiceFault(
                status_code=400,
                err_code=5,
                code="INVALID_DAYS",
                message="Reservation duration must be between 1 and 14 days.",
                details=f"days={payload.days}",
            )

        with self._connect() as conn:
            book = conn.execute("SELECT * FROM books WHERE isbn = ?", (isbn,)).fetchone()
            if book is None:
                raise ServiceFault(
                    status_code=404,
                    err_code=3,
                    code="BOOK_NOT_FOUND",
                    message="No book found with the provided ISBN.",
                    details=f"isbn={isbn}",
                )

            dup = conn.execute(
                """
                SELECT reservation_id FROM reservations
                WHERE student_id = ? AND isbn = ? AND status = 'ACTIVE'
                """,
                (student_id, isbn),
            ).fetchone()
            if dup is not None:
                raise ServiceFault(
                    status_code=409,
                    err_code=7,
                    code="DUPLICATE_ACTIVE_RESERVATION",
                    message="Student already has an active reservation for this book.",
                    details=f"existingReservationId={dup['reservation_id']}",
                )

            if book["available_copies"] <= 0:
                raise ServiceFault(
                    status_code=409,
                    err_code=6,
                    code="NO_COPIES_AVAILABLE",
                    message="No available copies left for this book.",
                    details=f"isbn={isbn}",
                )

            now = datetime.now(timezone.utc)
            due_date = (date.today() + timedelta(days=payload.days)).isoformat()
            reservation_id = f"RES-{uuid.uuid4().hex[:8].upper()}"

            conn.execute(
                """
                INSERT INTO reservations (
                    reservation_id, student_id, isbn, reserved_at, due_date, status
                ) VALUES (?, ?, ?, ?, ?, 'ACTIVE')
                """,
                (reservation_id, student_id, isbn, now.isoformat(), due_date),
            )
            conn.execute(
                """
                UPDATE books
                SET available_copies = available_copies - 1
                WHERE isbn = ?
                """,
                (isbn,),
            )
            conn.commit()

        return {
            "reservationId": reservation_id,
            "studentId": student_id,
            "isbn": isbn,
            "title": book["title"],
            "reservedAt": now.isoformat(),
            "dueDate": due_date,
            "status": "ACTIVE",
        }

    def cancel_reservation(self, reservation_id: str, raw_student_id: str) -> dict[str, Any]:
        student_id = validate_student_id(raw_student_id)
        res_id = reservation_id.strip()

        with self._connect() as conn:
            res = conn.execute(
                "SELECT * FROM reservations WHERE reservation_id = ?",
                (res_id,),
            ).fetchone()
            if res is None:
                raise ServiceFault(
                    status_code=404,
                    err_code=8,
                    code="RESERVATION_NOT_FOUND",
                    message="No reservation found with the provided reservationId.",
                    details=f"reservationId={res_id}",
                )

            if res["student_id"] != student_id:
                raise ServiceFault(
                    status_code=403,
                    err_code=9,
                    code="UNAUTHORIZED_STUDENT",
                    message="This reservation belongs to a different studentId.",
                    details=f"reservationId={res_id}",
                )

            if res["status"] == "CANCELLED":
                raise ServiceFault(
                    status_code=409,
                    err_code=10,
                    code="ALREADY_CANCELLED",
                    message="This reservation has already been cancelled.",
                    details=f"reservationId={res_id}",
                )

            cancelled_at = datetime.now(timezone.utc).isoformat()
            conn.execute(
                """
                UPDATE reservations
                SET status = 'CANCELLED', cancelled_at = ?
                WHERE reservation_id = ?
                """,
                (cancelled_at, res_id),
            )
            conn.execute(
                """
                UPDATE books
                SET available_copies = MIN(total_copies, available_copies + 1)
                WHERE isbn = ?
                """,
                (res["isbn"],),
            )
            conn.commit()

        return {
            "reservationId": res_id,
            "isbn": res["isbn"],
            "status": "CANCELLED",
            "cancelledAt": cancelled_at,
        }


# ---------------------------------------------------------------------------
# FastAPI Application & Exception Handlers
# ---------------------------------------------------------------------------


def create_app(db_path: Optional[Path] = None) -> FastAPI:
    service = LibraryService(db_path=db_path)

    @asynccontextmanager
    async def lifespan(_: FastAPI):
        service.init_db()
        yield

    application = FastAPI(
        title="University Library Catalog & Reservation Service",
        version=SERVICE_VERSION,
        description=(
            "A reusable Business Service designed and documented according to "
            "Sommerville's Software Engineering (9th Ed.), Chapter 19 (Section 19.2)."
        ),
        contact={
            "name": "Mohammad Mahdi Ghasemi (Student ID: 405119251)",
            "url": "https://github.com/mahdigsm/advanced-software-eng/tree/exercise-4",
        },
        lifespan=lifespan,
    )
    application.state.library_service = service

    @application.exception_handler(ServiceFault)
    async def handle_service_fault(_: Request, exc: ServiceFault) -> JSONResponse:
        return fault_response(
            status_code=exc.status_code,
            err_code=exc.err_code,
            code=exc.code,
            message=exc.message,
            details=exc.details,
        )

    @application.exception_handler(RequestValidationError)
    async def handle_validation_error(_: Request, exc: RequestValidationError) -> JSONResponse:
        return fault_response(
            status_code=400,
            err_code=11,
            code="VALIDATION_ERROR",
            message="Request payload or query parameters do not match the service contract.",
            details=str(exc.errors()),
        )

    @application.get("/health", tags=["Discovery"])
    def health() -> dict[str, Any]:
        return service.health_check()

    @application.get("/service-info", tags=["Discovery"])
    def service_info() -> dict[str, Any]:
        """Structured Service Description matching Sommerville Ch.19 Slide 39."""
        return {
            "businessAndContact": {
                "serviceName": "LibraryCatalogAndReservationService",
                "provider": "Islamic Azad University - Advanced Software Engineering Course",
                "author": "Mohammad Mahdi Ghasemi",
                "studentId": "405119251",
                "classDay": "Wednesday",
                "repository": "https://github.com/mahdigsm/advanced-software-eng/tree/exercise-4",
                "supportNote": "Academic sample service; contact via course submission channel.",
            },
            "informalDescription": (
                "Provides catalog search, book metadata lookup, copy availability checks, "
                "temporary book reservation (1-14 days), and reservation cancellation "
                "for student portals and library client applications."
            ),
            "interfaceAndSemantics": {
                "classification": "Business Service (Entity- & Task-oriented)",
                "version": SERVICE_VERSION,
                "protocol": "HTTP/1.1 + REST (JSON)",
                "openApiUrl": "/openapi.json",
                "swaggerUiUrl": "/docs",
                "redocUrl": "/redoc",
                "wsdlUrl": "/wsdl",
                "errorEnvelope": {"error": {"errCode": "int", "code": "string", "message": "string", "details": "string|null"}},
            },
            "subscriptionAndUpdates": {
                "changeChannel": "GitHub branch releases (exercise-4) and API version prefix /api/v1",
                "versioningPolicy": "Semantic Versioning (vMAJOR.MINOR.PATCH); breaking changes use /api/v2",
                "deprecationNotice": "Minimum 30 days notice before removing any published operation.",
            },
        }

    @application.get("/wsdl", tags=["Discovery"], response_class=Response)
    def get_wsdl() -> Response:
        if not WSDL_PATH.exists():
            raise ServiceFault(
                status_code=404,
                err_code=12,
                code="WSDL_NOT_FOUND",
                message="service.wsdl file is missing from the deployment directory.",
            )
        return Response(
            content=WSDL_PATH.read_text(encoding="utf-8"),
            media_type="application/xml",
        )

    @application.get(
        "/api/v1/books",
        operation_id="SearchBooks",
        response_model=SearchBooksOut,
        responses={400: {"model": FaultEnvelope}},
        tags=["Catalog"],
    )
    def search_books(
        query: Optional[str] = Query(default=None, description="Keyword for title, author, or ISBN."),
        category: Optional[str] = Query(default=None, description="Exact category name (case-insensitive)."),
    ) -> dict[str, Any]:
        return service.search_books(query=query, category=category)

    @application.get(
        "/api/v1/books/{isbn}",
        operation_id="LookupBook",
        response_model=BookItem,
        responses={400: {"model": FaultEnvelope}, 404: {"model": FaultEnvelope}},
        tags=["Catalog"],
    )
    def lookup_book(isbn: str) -> dict[str, Any]:
        return service.lookup_book(isbn)

    @application.get(
        "/api/v1/books/{isbn}/availability",
        operation_id="CheckAvailability",
        response_model=AvailabilityOut,
        responses={400: {"model": FaultEnvelope}, 404: {"model": FaultEnvelope}},
        tags=["Catalog"],
    )
    def check_availability(isbn: str) -> dict[str, Any]:
        return service.check_availability(isbn)

    @application.post(
        "/api/v1/reservations",
        operation_id="ReserveBook",
        response_model=ReserveBookOut,
        status_code=201,
        responses={
            400: {"model": FaultEnvelope},
            404: {"model": FaultEnvelope},
            409: {"model": FaultEnvelope},
        },
        tags=["Reservations"],
    )
    def reserve_book(payload: ReserveBookIn) -> dict[str, Any]:
        return service.reserve_book(payload)

    @application.delete(
        "/api/v1/reservations/{reservation_id}",
        operation_id="CancelReservation",
        response_model=CancelReservationOut,
        responses={
            400: {"model": FaultEnvelope},
            403: {"model": FaultEnvelope},
            404: {"model": FaultEnvelope},
            409: {"model": FaultEnvelope},
        },
        tags=["Reservations"],
    )
    def cancel_reservation(
        reservation_id: str,
        studentId: str = Query(..., description="9-digit student ID owning the reservation."),
    ) -> dict[str, Any]:
        return service.cancel_reservation(reservation_id, studentId)

    return application


app = create_app()
