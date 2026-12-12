/**
 * Independent Order Service written in JavaScript (Node.js) - SOA Exercise 3.
 * Communicates with the Python Catalog Service over HTTP/REST (JSON).
 */

const http = require("node:http");

const PORT = Number(process.argv[2] || 8002);
const CATALOG_BASE_URL = process.env.CATALOG_URL || "http://127.0.0.1:8001";

const orders = [];
let nextOrderId = 1;

function sendJson(res, statusCode, payload) {
  const body = JSON.stringify(payload);
  res.writeHead(statusCode, {
    "Content-Type": "application/json; charset=utf-8",
    "Content-Length": Buffer.byteLength(body),
  });
  res.end(body);
}

function readJsonBody(req) {
  return new Promise((resolve, reject) => {
    let data = "";
    req.on("data", (chunk) => {
      data += chunk;
    });
    req.on("end", () => {
      try {
        resolve(data ? JSON.parse(data) : {});
      } catch (err) {
        reject(err);
      }
    });
    req.on("error", reject);
  });
}

const server = http.createServer(async (req, res) => {
  if (req.method === "GET" && req.url === "/health") {
    return sendJson(res, 200, {
      service: "order-service",
      language: "JavaScript (Node.js)",
      status: "ok",
    });
  }

  if (req.method === "GET" && req.url === "/orders") {
    return sendJson(res, 200, orders);
  }

  if (req.method === "POST" && req.url === "/orders") {
    let body;
    try {
      body = await readJsonBody(req);
    } catch {
      return sendJson(res, 400, { error: "Invalid JSON body" });
    }

    const productId = Number(body.productId);
    const quantity = Number(body.quantity);
    if (!Number.isInteger(productId) || !Number.isInteger(quantity) || quantity <= 0) {
      return sendJson(res, 400, {
        error: "productId and positive integer quantity are required",
      });
    }

    try {
      const catalogRes = await fetch(`${CATALOG_BASE_URL}/products/${productId}`);
      if (catalogRes.status === 404) {
        return sendJson(res, 404, { error: "Product not found in Catalog Service" });
      }
      if (!catalogRes.ok) {
        return sendJson(res, 502, { error: "Catalog Service returned an error" });
      }

      const product = await catalogRes.json();
      if (quantity > product.stock) {
        return sendJson(res, 409, {
          error: "Insufficient stock",
          availableStock: product.stock,
        });
      }

      const order = {
        orderId: nextOrderId++,
        productId: product.id,
        productName: product.name,
        unitPrice: product.price,
        quantity,
        totalPrice: product.price * quantity,
        processedBy: "order-service (JavaScript/Node.js)",
        verifiedWith: "catalog-service (Python)",
      };
      orders.push(order);

      return sendJson(res, 201, order);
    } catch (err) {
      return sendJson(res, 503, {
        error: "Unable to reach Catalog Service",
        details: err.message,
      });
    }
  }

  return sendJson(res, 404, { error: "Endpoint not found" });
});

server.listen(PORT, "127.0.0.1", () => {
  console.log(`Order Service (JavaScript/Node.js) running on http://127.0.0.1:${PORT}`);
});
