from tests.base import Shop
from market.orders import open_dispute, resolve, settle_due
from market.catalog import stock


class Dispute(Shop):
    def test_at_deadline(self):
        o = self.buy()
        open_dispute(o, "Ошибка", self.end)
        self.assertEqual(o["status"], "dispute")

    def test_late(self):
        o = self.buy()
        with self.assertRaises(ValueError):
            open_dispute(o, "Ошибка", self.late)
        self.assertIsNone(o["dispute"])

    def test_no_reason(self):
        with self.assertRaises(ValueError):
            open_dispute(self.buy(), " ", self.now)

    def test_already_open(self):
        with self.assertRaises(ValueError):
            open_dispute(self.dispute(), "Повтор", self.now)

    def test_frozen(self):
        o = self.dispute()
        settle_due(self.db, self.late)
        self.assertEqual((o["status"], self.seller["balance"]), ("dispute", 0))

    def test_refund(self):
        o = self.dispute()
        resolve(self.db, o, True)
        self.assertEqual((o["status"], self.seller["balance"], stock(self.item)), ("refunded", 0, 1))

    def test_reject(self):
        o = self.dispute()
        resolve(self.db, o, False)
        self.assertEqual((o["status"], self.seller["balance"]), ("completed", 490))

    def test_repeat_decision(self):
        o = self.dispute()
        resolve(self.db, o, False)
        with self.assertRaises(ValueError):
            resolve(self.db, o, False)
        self.assertEqual(self.seller["balance"], 490)
