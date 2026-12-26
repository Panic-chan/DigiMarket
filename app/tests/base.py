from datetime import datetime, timedelta
from unittest import TestCase
from market import orders


class Shop(TestCase):
    def setUp(self):
        self.now = datetime(2026, 4, 10, 12)
        self.end = self.now + timedelta(days=3)
        self.late = self.end + timedelta(seconds=1)
        self.seller = dict(id=2, balance=0, rating=0)
        self.item = dict(id=1, title="Pixel Garden", seller_id=2, category_id=1,
                         status="active", price=490,
                         keys=[dict(value=x, is_sold=False) for x in ("K1", "K2")])
        self.db = dict(users=[self.seller], orders=[], products=[self.item])

    def buy(self):
        return orders.purchase(self.db, self.item, 3, self.now)

    def dispute(self):
        order = self.buy()
        orders.open_dispute(order, "Не работает", self.now)
        return order
