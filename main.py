import asyncio
import json
import logging
import sys
import time
from datetime import datetime, timezone
from typing import Literal
from uuid import uuid4

from fastapi import FastAPI, HTTPException, Request, Response
from prometheus_client import CONTENT_TYPE_LATEST, Counter, Gauge, Histogram, generate_latest
from pydantic import BaseModel, Field

app = FastAPI(title="Кофейня")
prices = {"espresso": 150, "cappuccino": 220, "tea": 120}
orders = {}


class JsonFormatter(logging.Formatter):
    """Одна запись журнала — одна строка JSON."""

    def format(self, record):
        return json.dumps({
            "timestamp": datetime.fromtimestamp(record.created, timezone.utc).isoformat(),
            "level": record.levelname,
            "event": record.getMessage(),
            "order_id": getattr(record, "order_id", None),
        }, ensure_ascii=False)


handler = logging.StreamHandler(sys.stdout)
handler.setFormatter(JsonFormatter())
log = logging.getLogger("coffee")
log.setLevel(logging.INFO)
log.addHandler(handler)
log.propagate = False

requests = Counter("http_requests_total", "Requests", ["method", "path", "status"])
duration = Histogram("http_request_duration_seconds", "Response time", ["method", "path"],
                     buckets=(0.005, 0.01, 0.05, 0.1, 0.2, 0.21, 0.25, 0.5, 1, 2))
created = Counter("orders_created_total", "Created orders", ["drink"])
active = Gauge("orders_in_progress", "Orders in progress")


@app.middleware("http")
async def measure(request: Request, call_next):
    if request.url.path in ("/metrics", "/health"):
        return await call_next(request)
    start = time.perf_counter()
    status = 500
    try:
        response = await call_next(request)
        status = response.status_code
        return response
    finally:
        route = request.scope.get("route")
        path = route.path if route else "unmatched"
        requests.labels(request.method, path, str(status)).inc()
        duration.labels(request.method, path).observe(time.perf_counter() - start)


class OrderInput(BaseModel):
    drink: Literal["espresso", "cappuccino", "tea"]
    quantity: int = Field(ge=1, le=10, strict=True)


@app.post("/orders", status_code=201)
async def create_order(body: OrderInput):
    order_id = str(uuid4())
    await asyncio.sleep(0.2)
    order = {"id": order_id, "drink": body.drink, "quantity": body.quantity,
             "total": prices[body.drink] * body.quantity, "status": "in_progress"}
    orders[order_id] = order
    created.labels(body.drink).inc()
    active.inc()
    log.info("order_created", extra={"order_id": order_id})
    return order


@app.post("/orders/{order_id}/complete")
async def complete_order(order_id: str):
    if order_id not in orders:
        raise HTTPException(404, "Заказ не найден")
    order = orders[order_id]
    if order["status"] == "completed":
        raise HTTPException(409, "Заказ уже выполнен")
    order["status"] = "completed"
    active.dec()
    log.info("order_completed", extra={"order_id": order_id})
    return order


@app.get("/health")
async def health():
    return {"status": "ok"}


@app.get("/metrics")
async def metrics():
    return Response(generate_latest(), headers={"Content-Type": CONTENT_TYPE_LATEST})
