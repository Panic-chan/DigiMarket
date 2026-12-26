"""Business rules for the administration panel. No GUI or file access."""

class DataManager:
    def __init__(self, db):
        self.db = db

    def find(self, table, number):
        """Find a record in the current data set."""
        return next(x for x in self.db[table] if x["id"] == number)

    def add(self, table, **fields):
        """Assign an identifier greater than the largest current one."""
        rows = self.db[table]
        fields["id"] = max((x["id"] for x in rows), default=0) + 1
        rows.append(fields)
        return fields

    def category(self, name, number=None):
        """Use the same uniqueness rule for adding and renaming."""
        name = name.strip()
        if not name:
            raise ValueError("Укажите название категории")
        if any(c["id"] != number and c["name"].casefold() == name.casefold()
               for c in self.db["categories"]):
            raise ValueError("Категория уже существует")
        if number is None:
            return self.add("categories", name=name)
        row = self.find("categories", number)
        row["name"] = name
        return row

    def remove_category(self, number):
        """Do not leave products without a category."""
        if any(p["category_id"] == number for p in self.db["products"]):
            raise ValueError("В категории есть товары")
        self.db["categories"].remove(self.find("categories", number))

    def toggle_block(self, actor_id, number):
        """Change access for another account."""
        if number == actor_id:
            raise ValueError("Нельзя заблокировать себя")
        user = self.find("users", number)
        user["is_blocked"] = not user["is_blocked"]

    def moderate(self, number, reason=None):
        """Approve a product or reject it with a reason."""
        product = self.find("products", number)
        if reason is None:
            product.update(status="active", reject_reason="")
        elif reason.strip():
            product.update(status="rejected", reject_reason=reason.strip())
        else:
            raise ValueError("Укажите причину отказа")
