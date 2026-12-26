from tests.base import Shop
from market.catalog import stock
from market.orders import settle_due, expired


class Purchase(Shop):
    def test_first_key(self):
        self.assertEqual(self.buy()["key"], "K1")
        self.assertEqual(stock(self.item), 1)

    def test_second_key(self):
        self.assertEqual([self.buy()["key"], self.buy()["key"]], ["K1", "K2"])

    def test_no_stock(self):
        self.buy()
        self.buy()
        with self.assertRaises(ValueError):
            self.buy()
        self.assertEqual(len(self.db["orders"]), 2)

    def test_price_snapshot(self):
        order = self.buy()
        self.item["price"] = 700
        settle_due(self.db, self.late)
        self.assertEqual((order["price"], self.seller["balance"]), (490, 490))

    def test_exactly_72_hours(self):
        order = self.buy()
        self.assertFalse(expired(order, self.end))
        settle_due(self.db, self.end)
        self.assertEqual(order["status"], "paid")

    def test_one_second_later(self):
        order = self.buy()
        self.assertTrue(expired(order, self.late))
        settle_due(self.db, self.late)
        self.assertEqual(order["status"], "completed")

    def test_no_double_payment(self):
        self.buy()
        for _ in range(2):
            settle_due(self.db, self.late)
        self.assertEqual(self.seller["balance"], 490)

    def test_ids(self):
        self.assertEqual([self.buy()["id"], self.buy()["id"]], [1, 2])
