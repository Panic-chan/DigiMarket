import json
from pathlib import Path
from tempfile import TemporaryDirectory
from tests.sample import Store
import data_io as io


class Files(Store):
    def setUp(self):
        super().setUp()
        temp = TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.folder = Path(temp.name)
        self.file = self.folder / "sample"

    def snapshot(self):
        io.export_json(self.db, self.file)
        return json.loads(self.file.read_text(encoding="utf8"))

    def read(self, kind, body, fix=False):
        self.file.write_text(";".join(io.FIELDS[kind]) + "\n" + body, encoding="utf8")
        return io.import_csv(self.db, kind, self.file, fix)[0]


class Json(Files):
    def test_source(self):
        self.assertEqual(self.snapshot()["source"], "DigiMarket")

    def test_version(self):
        self.assertEqual(self.snapshot()["version"], 1)

    def test_timestamp(self):
        self.assertIn("T", self.snapshot()["created"])

    def test_data_key(self):
        self.assertIn("data", self.snapshot().keys())

    def test_roundtrip(self):
        self.snapshot()
        self.assertEqual(io.import_json(self.file), self.db)

    def test_unicode(self):
        self.snapshot()
        self.assertIn("Игра", self.file.read_text(encoding="utf8"))

    def test_invalid_export(self):
        self.item["price"] = -2
        with self.assertRaises(ValueError):
            self.snapshot()

    def test_broken(self):
        self.file.write_text("{", encoding="utf8")
        with self.assertRaises(ValueError):
            io.import_json(self.file)


class Csv(Files):
    def test_category(self):
        db = self.read("categories", "2;Фото")
        self.assertEqual(len(db["categories"]), 2)

    def test_rename(self):
        db = self.read("categories", "1;Фото")
        self.assertEqual(db["categories"], [dict(id=1, name="Фото")])

    def test_empty(self):
        with self.assertRaises(ValueError):
            self.read("categories", "")

    def test_duplicate(self):
        with self.assertRaises(ValueError):
            self.read("categories", "2;Фото\n2;Книги")

    def test_same_name(self):
        with self.assertRaises(ValueError):
            self.read("categories", "2;игры")

    def test_header(self):
        self.file.write_text("id,name\n1,Photo", encoding="utf8")
        with self.assertRaises(ValueError):
            io.import_csv(self.db, "categories", self.file)

    def test_new(self):
        p = self.read("products", "2;2;1;Фото;5;ПК")["products"][-1]
        self.assertEqual((p["keys"], p["status"]), ([], "moderation"))

    def test_merge(self):
        p = self.read("products", "1;2;1;Игра;42;ПК")["products"][0]
        self.assertEqual((p["price"], p["keys"]), (42, self.item["keys"]))

    def test_owner(self):
        self.db["users"].append(dict(self.db["users"][1], id=4, login="new"))
        with self.assertRaisesRegex(ValueError, "смена владельца"):
            self.read("products", "1;4;1;Игра;42;ПК")

    def test_fix(self):
        p = self.read("products", "1;2;1;Игра;42,50;ПК", True)["products"][0]
        self.assertEqual(p["price"], 42.5)

    def test_no_partial(self):
        with self.assertRaises(ValueError):
            self.read("products", "2;2;1;Фото;42;ПК\n3;2;99;Игра;15;ПК")
        self.assertEqual(len(self.db["products"]), 1)

    def test_reimport(self):
        io.export_csv(self.db, "products", self.file)
        self.assertEqual(io.import_csv(self.db, "products", self.file)[0], self.db)

    def test_orders(self):
        with self.assertRaises(ValueError):
            self.read("orders", "")

    def test_no_codes(self):
        io.export_csv(self.db, "products", self.file)
        self.assertNotIn("K1", self.file.read_text(encoding="utf-8-sig"))


class Reports(Files):
    def report(self):
        io.export_report_txt(self.db, self.file)
        return self.file.read_text(encoding="utf8")

    def test_empty(self):
        self.assertIn("Заказов: 0", self.report())

    def test_stock(self):
        self.assertIn("Игра — 1 шт.", self.report())

    def test_revenue(self):
        self.db["orders"] = [dict(status=s, price=490) for s in ("completed", "refunded")]
        self.assertIn("490.00 руб.", self.report())

    def test_pending(self):
        self.db["orders"] = [dict(status="paid", price=490)]
        self.assertIn("продажи: 0.00 руб.", self.report())

    def test_no_keys(self):
        self.assertNotIn("K1", self.report())

    def test_complete_set(self):
        io.export_all(self.db, self.folder)
        self.assertEqual({p.name for p in self.folder.iterdir()},
                         {"database.json", "products.csv", "categories.csv", "orders.csv", "report.txt"})
