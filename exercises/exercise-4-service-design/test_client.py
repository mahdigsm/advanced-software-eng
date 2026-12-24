"""Black-box test client for LibraryCatalogAndReservationService.

Follows Sommerville (9th Ed.), Ch. 19, Section 19.2.3 (pp. 524-525):
- Input partitioning (valid and invalid inputs)
- Verification of expected output messages
- Explicit triggering of service faults / exceptions (errCode checks)
"""

from __future__ import annotations

import os
import sys
import xml.etree.ElementTree as ET
from typing import Any

import requests

BASE_URL = os.getenv("LIBRARY_SERVICE_URL", "http://127.0.0.1:8000").rstrip("/")


def expect_status(name: str, resp: requests.Response, expected_status: int) -> Any:
    if resp.status_code != expected_status:
        raise AssertionError(
            f"[{name}] Expected HTTP {expected_status}, got {resp.status_code}: {resp.text}"
        )
    data = resp.json()
    print(f"PASS {name} -> HTTP {resp.status_code}")
    return data


def expect_fault(name: str, resp: requests.Response, expected_status: int, expected_err_code: int) -> None:
    data = expect_status(name, resp, expected_status)
    err = data.get("error", {})
    if err.get("errCode") != expected_err_code:
        raise AssertionError(
            f"[{name}] Expected errCode={expected_err_code}, got {err}"
        )
    print(f"     fault verified: errCode={err['errCode']} ({err['code']})")


def run_tests() -> None:
    # 1. Discovery & Contract Endpoints
    health = expect_status("GET /health", requests.get(f"{BASE_URL}/health", timeout=5), 200)
    assert health["status"] == "ok"

    info = expect_status("GET /service-info", requests.get(f"{BASE_URL}/service-info", timeout=5), 200)
    assert "businessAndContact" in info and "subscriptionAndUpdates" in info

    wsdl_resp = requests.get(f"{BASE_URL}/wsdl", timeout=5)
    assert wsdl_resp.status_code == 200, f"GET /wsdl failed: {wsdl_resp.status_code}"
    ET.fromstring(wsdl_resp.text)  # Verifies well-formed XML
    print("PASS GET /wsdl -> HTTP 200 (well-formed XML)")

    # 2. SearchBooks (valid + fault)
    found = expect_status(
        "SearchBooks (keyword=Sommerville)",
        requests.get(f"{BASE_URL}/api/v1/books", params={"query": "Sommerville"}, timeout=5),
        200,
    )
    assert found["total"] == 2

    expect_fault(
        "SearchBooks (blank query)",
        requests.get(f"{BASE_URL}/api/v1/books", params={"query": "   "}, timeout=5),
        400,
        1,
    )

    # 3. LookupBook (valid + invalid ISBN + not found)
    book = expect_status(
        "LookupBook (valid ISBN)",
        requests.get(f"{BASE_URL}/api/v1/books/9780137035151", timeout=5),
        200,
    )
    assert book["author"] == "Ian Sommerville"
    before_copies = book["availableCopies"]

    expect_fault(
        "LookupBook (invalid ISBN format)",
        requests.get(f"{BASE_URL}/api/v1/books/ABC123", timeout=5),
        400,
        2,
    )
    expect_fault(
        "LookupBook (unknown ISBN)",
        requests.get(f"{BASE_URL}/api/v1/books/9780000000000", timeout=5),
        404,
        3,
    )

    # 4. CheckAvailability (available + unavailable book)
    avail = expect_status(
        "CheckAvailability (available book)",
        requests.get(f"{BASE_URL}/api/v1/books/9780137035151/availability", timeout=5),
        200,
    )
    assert avail["isAvailable"] is True

    unavail = expect_status(
        "CheckAvailability (0 copies left)",
        requests.get(f"{BASE_URL}/api/v1/books/9780133943030/availability", timeout=5),
        200,
    )
    assert unavail["isAvailable"] is False and unavail["nextAvailableDate"] is not None

    # 5. ReserveBook (faults + success + duplicate fault)
    expect_fault(
        "ReserveBook (invalid studentId)",
        requests.post(
            f"{BASE_URL}/api/v1/reservations",
            json={"studentId": "123", "isbn": "9780137035151", "days": 7},
            timeout=5,
        ),
        400,
        4,
    )
    expect_fault(
        "ReserveBook (days out of range)",
        requests.post(
            f"{BASE_URL}/api/v1/reservations",
            json={"studentId": "405119251", "isbn": "9780137035151", "days": 30},
            timeout=5,
        ),
        400,
        5,
    )
    expect_fault(
        "ReserveBook (no copies available)",
        requests.post(
            f"{BASE_URL}/api/v1/reservations",
            json={"studentId": "405119251", "isbn": "9780133943030", "days": 5},
            timeout=5,
        ),
        409,
        6,
    )

    created = expect_status(
        "ReserveBook (valid)",
        requests.post(
            f"{BASE_URL}/api/v1/reservations",
            json={"studentId": "405119251", "isbn": "9780137035151", "days": 7},
            timeout=5,
        ),
        201,
    )
    res_id = created["reservationId"]
    assert created["status"] == "ACTIVE"
    print(f"     created reservationId={res_id}, dueDate={created['dueDate']}")

    after_reserve = expect_status(
        "LookupBook (verify copies decremented)",
        requests.get(f"{BASE_URL}/api/v1/books/9780137035151", timeout=5),
        200,
    )
    assert after_reserve["availableCopies"] == before_copies - 1

    expect_fault(
        "ReserveBook (duplicate active reservation)",
        requests.post(
            f"{BASE_URL}/api/v1/reservations",
            json={"studentId": "405119251", "isbn": "9780137035151", "days": 3},
            timeout=5,
        ),
        409,
        7,
    )

    # 6. CancelReservation (unauthorized + not found + valid + already cancelled)
    expect_fault(
        "CancelReservation (unknown reservationId)",
        requests.delete(
            f"{BASE_URL}/api/v1/reservations/RES-00000000",
            params={"studentId": "405119251"},
            timeout=5,
        ),
        404,
        8,
    )
    expect_fault(
        "CancelReservation (wrong studentId)",
        requests.delete(
            f"{BASE_URL}/api/v1/reservations/{res_id}",
            params={"studentId": "400000000"},
            timeout=5,
        ),
        403,
        9,
    )
    cancelled = expect_status(
        "CancelReservation (valid)",
        requests.delete(
            f"{BASE_URL}/api/v1/reservations/{res_id}",
            params={"studentId": "405119251"},
            timeout=5,
        ),
        200,
    )
    assert cancelled["status"] == "CANCELLED"

    expect_fault(
        "CancelReservation (already cancelled)",
        requests.delete(
            f"{BASE_URL}/api/v1/reservations/{res_id}",
            params={"studentId": "405119251"},
            timeout=5,
        ),
        409,
        10,
    )

    final_book = expect_status(
        "LookupBook (verify copies restored)",
        requests.get(f"{BASE_URL}/api/v1/books/9780137035151", timeout=5),
        200,
    )
    assert final_book["availableCopies"] == before_copies

    print("\nALL 21 BLACK-BOX SERVICE TESTS PASSED SUCCESSFULLY.")


if __name__ == "__main__":
    try:
        run_tests()
    except Exception as exc:
        print(f"TEST FAILED: {exc}", file=sys.stderr)
        sys.exit(1)
