"""Order transitions. The caller supplies the data and persists changes."""
from datetime import datetime, timedelta

from .constants import DISPUTE_DAYS, MIN_RATING, MAX_RATING


def expired(order, now=None):
    limit = datetime.fromisoformat(order["date"]) + timedelta(days=DISPUTE_DAYS)
    return (now or datetime.now()) > limit


def purchase(db, product, buyer_id, now=None):
    key = next((k for k in product["keys"] if not k["is_sold"]), None)
    if key is None:
        raise ValueError("Ключи закончились")
    number = max((o["id"] for o in db["orders"]), default=0) + 1
    order = dict(id=number, buyer_id=buyer_id, product_id=product["id"],
                 price=product["price"], key=key["value"], status="paid",
                 date=(now or datetime.now()).isoformat(timespec="seconds"),
                 review=None, dispute=None)
    db["orders"].append(order)
    key["is_sold"] = True
    return order


def seller_for(db, order):
    product = next(p for p in db["products"] if p["id"] == order["product_id"])
    return next(u for u in db["users"] if u["id"] == product["seller_id"])


def _complete(db, order):
    seller_for(db, order)["balance"] += order["price"]
    order["status"] = "completed"


def settle_due(db, now=None):
    now = now or datetime.now()
    for order in db["orders"]:
        if order["status"] == "paid" and expired(order, now):
            _complete(db, order)


def open_dispute(order, reason, now=None):
    if order["status"] != "paid" or expired(order, now):
        raise ValueError("Срок открытия спора истёк или заказ недоступен")
    if not reason.strip():
        raise ValueError("Укажите причину")
    order.update(status="dispute", dispute=dict(reason=reason, answer="", decision=""))


def resolve(db, order, refund):
    if order["status"] != "dispute":
        raise ValueError("Нет открытого спора")
    order["dispute"]["decision"] = "refund" if refund else "rejected"
    if refund:
        order["status"] = "refunded"
    else:
        _complete(db, order)


def review_order(db, order, rating, text):
    if order["review"] or order["status"] not in ("paid", "completed"):
        raise ValueError("Отзыв по этому заказу оставить нельзя")
    if type(rating) is not int or not MIN_RATING <= rating <= MAX_RATING:
        raise ValueError(f"Оценка должна быть от {MIN_RATING} до {MAX_RATING}")
    seller = seller_for(db, order)
    order["review"] = dict(rating=rating, text=text)
    products = {p["id"] for p in db["products"] if p["seller_id"] == seller["id"]}
    marks = [o["review"]["rating"] for o in db["orders"]
             if o["review"] and o["product_id"] in products]
    seller["rating"] = sum(marks) / len(marks)


def withdraw(seller, value):
    try:
        amount = float(value.replace(",", "."))
    except ValueError:
        amount = 0
    if not 0 < amount <= seller["balance"]:
        raise ValueError("Неверная сумма или недостаточно средств")
    seller["balance"] -= amount
