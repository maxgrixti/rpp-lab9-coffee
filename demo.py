"""Один запуск: пять покупок, затем завершение первых трёх."""
import json
from urllib.request import Request, urlopen


def post(path, body=None):
    data = json.dumps(body).encode() if body is not None else b""
    request = Request("http://127.0.0.1:8000" + path, data=data,
                      headers={"Content-Type": "application/json"}, method="POST")
    with urlopen(request, timeout=5) as response:
        result = json.load(response)
        print(response.status, path, json.dumps(result, ensure_ascii=False))
        return result


if __name__ == "__main__":
    ids = []
    for drink, quantity in [("espresso", 2), ("cappuccino", 1), ("tea", 3),
                            ("espresso", 1), ("tea", 2)]:
        order = post("/orders", {"drink": drink, "quantity": quantity})
        ids.append(order["id"])
    for order_id in ids[:3]:
        post(f"/orders/{order_id}/complete")
