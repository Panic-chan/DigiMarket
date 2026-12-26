from tests.sample import Store


class Manager(Store):
    def test_find(self):
        self.assertIs(self.m.find("products", 1), self.item)

    def test_unknown(self):
        with self.assertRaises(StopIteration):
            self.m.find("users", 42)

    def test_first_id(self):
        self.assertEqual(self.m.add("orders")["id"], 1)

    def test_gap(self):
        self.db["categories"].append(dict(id=9, name="А"))
        self.assertEqual(self.m.category("Б")["id"], 10)

    def test_trim(self):
        self.assertEqual(self.m.category("  Книги ")["name"], "Книги")

    def test_blank(self):
        with self.assertRaises(ValueError):
            self.m.category(" ")

    def test_duplicate(self):
        with self.assertRaises(ValueError):
            self.m.category("игРЫ")

    def test_rename(self):
        self.m.category("ИГРЫ", 1)
        self.assertEqual(self.db["categories"], [dict(id=1, name="ИГРЫ")])

    def test_conflict(self):
        c = self.m.category("Книги")
        with self.assertRaises(ValueError):
            self.m.category("игры", c["id"])
        self.assertEqual(c["name"], "Книги")

    def test_used(self):
        with self.assertRaises(ValueError):
            self.m.remove_category(1)

    def test_unused(self):
        self.m.remove_category(self.m.category("Фото")["id"])
        self.assertEqual(len(self.db["categories"]), 1)

    def test_self(self):
        with self.assertRaises(ValueError):
            self.m.toggle_block(1, 1)

    def test_block(self):
        self.m.toggle_block(1, 3)
        self.assertTrue(self.m.find("users", 3)["is_blocked"])

    def test_reject(self):
        self.m.moderate(1, "Ошибка")
        self.assertEqual((self.item["status"], self.item["reject_reason"]), ("rejected", "Ошибка"))

    def test_approve(self):
        self.item.update(status="moderation", reject_reason="Ошибка")
        self.m.moderate(1)
        self.assertEqual((self.item["status"], self.item["reject_reason"]), ("active", ""))

    def test_no_reason(self):
        with self.assertRaises(ValueError):
            self.m.moderate(1, " ")
