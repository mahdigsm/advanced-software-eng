"""Independent Catalog Service written in Python (SOA Exercise 3)."""

import json
from http.server import BaseHTTPRequestHandler, HTTPServer
import sys

PORT = 8001

PRODUCTS = {
    1: {"id": 1, "name": "Clean Architecture Book", "price": 450000, "stock": 12},
    2: {"id": 2, "name": "Mechanical Keyboard", "price": 3200000, "stock": 5},
    3: {"id": 3, "name": "USB-C Hub", "price": 850000, "stock": 20},
}


class CatalogHandler(BaseHTTPRequestHandler):
    def _send_json(self, status_code: int, payload: object) -> None:
        body = json.dumps(payload, ensure_ascii=False).encode("utf-8")
        self.send_response(status_code)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def do_GET(self) -> None:
        if self.path == "/health":
            self._send_json(
                200,
                {"service": "catalog-service", "language": "Python", "status": "ok"},
            )
            return

        if self.path == "/products":
            self._send_json(200, list(PRODUCTS.values()))
            return

        if self.path.startswith("/products/"):
            raw_id = self.path.removeprefix("/products/").strip("/")
            if not raw_id.isdigit():
                self._send_json(400, {"error": "Invalid product id"})
                return
            product = PRODUCTS.get(int(raw_id))
            if product is None:
                self._send_json(404, {"error": "Product not found"})
                return
            self._send_json(200, product)
            return

        self._send_json(404, {"error": "Endpoint not found"})

    def log_message(self, format: str, *args: object) -> None:
        print(f"[CatalogService-Python] {self.address_string()} - {format % args}", flush=True)


def main() -> None:
    port = int(sys.argv[1]) if len(sys.argv) > 1 else PORT
    server = HTTPServer(("127.0.0.1", port), CatalogHandler)
    print(f"Catalog Service (Python) running on http://127.0.0.1:{port}", flush=True)
    server.serve_forever()


if __name__ == "__main__":
    main()
