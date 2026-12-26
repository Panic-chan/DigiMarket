from tests.sample import Store
from data_validator import manual, validate_json, validate_row


class Manual(Store):
    def test_integer(self):
        self.assertEqual(manual("Игра", "ПК", "42").data["price"], 42)

    def test_comma(self):
        self.assertEqual(manual("Игра", "ПК", "4,20").data["price"], 4.2)

    def test_minimum(self):
        self.assertTrue(manual("Игра", "ПК", "0.01").ok)

    def test_maximum(self):
        self.assertTrue(manual("Игра", "ПК", "9999999999.99").ok)

    def test_errors(self):
        self.assertEqual(len(manual("", "", "0").errors), 3)

    def test_trim(self):
        self.assertEqual(manual(" Игра ", "ПК", "1").checked()["title"], "Игра")

    def test_checked(self):
        with self.assertRaises(ValueError):
            manual("Игра", "", "2").checked()

    def test_zero(self):
        self.assertFalse(manual("Игра", "ПК", '0').ok)

    def test_negative(self):
        self.assertFalse(manual("Игра", "ПК", '-1').ok)

    def test_letters(self):
        self.assertFalse(manual("Игра", "ПК", 'руб').ok)

    def test_precision(self):
        self.assertFalse(manual("Игра", "ПК", '3.111').ok)

    def test_long(self):
        self.assertFalse(manual("Игра", "ПК", '10000000000').ok)

    def test_nan(self):
        self.assertFalse(manual("Игра", "ПК", 'NaN').ok)

    def test_empty(self):
        self.assertFalse(manual("Игра", "ПК", '').ok)


class Rows(Store):
    def row(self, fix=False, **patch):
        data = dict(id="1", title="Игра", description="ПК", price="490", seller_id="2", category_id="1")
        data.update(patch)
        return validate_row(data, "products", self.db, fix)


    def test_valid(self):
        self.assertEqual(self.row().checked()["id"], 1)

    def test_zero(self):
        self.assertFalse(self.row(False, id='0').ok)

    def test_fraction(self):
        self.assertFalse(self.row(False, id='1.2').ok)

    def test_buyer(self):
        self.assertFalse(self.row(False, seller_id='3').ok)

    def test_missing(self):
        self.assertFalse(self.row(False, category_id='44').ok)

    def test_comma(self):
        self.assertFalse(self.row(False, price='1,2').ok)

    def test_spaces(self):
        self.assertFalse(self.row(False, title=' X ').ok)

    def test_blank(self):
        self.assertFalse(self.row(False, description='').ok)

    def test_null(self):
        self.assertFalse(self.row(False, title=None).ok)

    def test_bad_fix(self):
        self.assertFalse(self.row(True, price='1,2,3').ok)

    def test_fix_price(self):
        r = self.row(True, price='490,50')
        self.assertEqual(r.checked()['price'], 490.5)
        self.assertEqual(len(r.changes), 1)

    def test_fix_title(self):
        r = self.row(True, title='  Pixel   Garden ')
        self.assertEqual(r.checked()['title'], 'Pixel Garden')
        self.assertEqual(len(r.changes), 1)

    def test_fix_description(self):
        r = self.row(True, description=' ПК ')
        self.assertEqual(r.checked()['description'], 'ПК')
        self.assertEqual(len(r.changes), 1)

    def test_fix_category_id(self):
        r = self.row(True, category_id=' 1 ')
        self.assertEqual(r.checked()['category_id'], 1)
        self.assertEqual(len(r.changes), 1)


class Structure(Store):
    def setUp(self):
        super().setUp()
        self.obj = dict(source="DigiMarket", version=1, created="2026-04-10", data=self.db)


    def test_valid(self):
        self.assertTrue(validate_json(self.obj).ok)

    def test_version(self):
        self.obj["version"] = 2
        self.assertFalse(validate_json(self.obj).ok)

    def test_source(self):
        self.obj["source"] = "Other"
        self.assertFalse(validate_json(self.obj).ok)

    def test_date(self):
        self.obj["created"] = "2026-02-31"
        self.assertFalse(validate_json(self.obj).ok)

    def test_missing(self):
        del self.db["orders"]
        self.assertFalse(validate_json(self.obj).ok)

    def test_type(self):
        self.db["products"] = {}
        self.assertFalse(validate_json(self.obj).ok)

    def test_admin(self):
        self.db["users"][0]["is_blocked"] = True
        self.assertFalse(validate_json(self.obj).ok)

    def test_duplicate(self):
        self.db["users"].append(self.db["users"][0])
        self.assertFalse(validate_json(self.obj).ok)

    def test_category(self):
        self.item["category_id"] = 9
        self.assertFalse(validate_json(self.obj).ok)

    def test_role(self):
        self.item["seller_id"] = 3
        self.assertFalse(validate_json(self.obj).ok)

    def test_sold(self):
        self.item["keys"][0]["is_sold"] = True
        self.assertFalse(validate_json(self.obj).ok)

    def test_key(self):
        self.item["keys"] *= 2
        self.assertFalse(validate_json(self.obj).ok)
