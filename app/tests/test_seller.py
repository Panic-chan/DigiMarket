from tests.base import Shop
from market.orders import review_order, withdraw


class Seller(Shop):
    def test_average(self):
        for grade in (4, 5):
            review_order(self.db, self.buy(), grade, "")
        self.assertEqual(self.seller["rating"], 4.5)

    def test_repeat_review(self):
        o = self.buy()
        review_order(self.db, o, 5, "Хорошо")
        with self.assertRaises(ValueError):
            review_order(self.db, o, 1, "")
        self.assertEqual(self.seller["rating"], 5)

    def test_bad_grade(self):
        with self.assertRaises(ValueError):
            review_order(self.db, self.buy(), 6, "")

    def test_no_disputed_review(self):
        with self.assertRaises(ValueError):
            review_order(self.db, self.dispute(), 3, "")

    def test_comma(self):
        self.seller["balance"] = 490
        withdraw(self.seller, "90,50")
        self.assertEqual(self.seller["balance"], 399.5)

    def test_full_withdrawal(self):
        self.seller["balance"] = 490
        withdraw(self.seller, "490")
        self.assertEqual(self.seller["balance"], 0)

    def test_overdraft(self):
        with self.assertRaises(ValueError):
            withdraw(self.seller, "1")
        self.assertEqual(self.seller["balance"], 0)

    def test_negative(self):
        with self.assertRaises(ValueError):
            withdraw(self.seller, "-5")

    def test_zero_grade(self):
        with self.assertRaises(ValueError):
            review_order(self.db, self.buy(), 0, "")
