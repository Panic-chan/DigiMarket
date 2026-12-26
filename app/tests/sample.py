"""Small, deterministic database for a single test."""
from unittest import TestCase
from market.manager import DataManager


class Store(TestCase):
    def setUp(self):
        users = [dict(id=i, login=role, role=role, salt="0"*32, password_hash="0"*64,
                      is_blocked=False, balance=0, rating=0)
                 for i, role in enumerate(("admin", "seller", "buyer"), 1)]
        self.item = dict(id=1, title="Игра", seller_id=2, category_id=1,
                         description="ПК", price=490, status="active", reject_reason="",
                         keys=[dict(value="K1", is_sold=False)])
        self.db = dict(users=users, products=[self.item], orders=[],
                       categories=[dict(id=1, name="Игры")])
        self.m = DataManager(self.db)
