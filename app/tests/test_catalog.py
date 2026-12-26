from tests.base import Shop
from market.catalog import search, prepare_keys, stock


class Catalog(Shop):
    def setUp(self):
        super().setUp()
        self.rows = [self.item, dict(self.item, id=2, title="Orbit", category_id=2, price=350),
                     dict(self.item, id=3, status="moderation")]

    def test_case(self):
        self.assertEqual(search(self.rows, "pIxEL"), [self.item])

    def test_category(self):
        self.assertEqual(search(self.rows, category=2), [self.rows[1]])

    def test_empty(self):
        self.assertEqual(search(self.rows, "none"), [])

    def test_ascending_active(self):
        self.assertEqual(search(self.rows), [self.rows[1], self.item])

    def test_descending(self):
        self.assertEqual(search(self.rows, descending=True), self.rows[:2])

    def test_new_stock(self):
        self.item["keys"].extend(prepare_keys(self.rows, ["K3"]))
        self.assertEqual(stock(self.item), 3)

    def test_duplicate_in_file(self):
        with self.assertRaises(ValueError):
            prepare_keys(self.rows, ["K3", "K3"])

    def test_duplicate_sold(self):
        self.buy()
        with self.assertRaises(ValueError):
            prepare_keys(self.rows, ["K1"])
