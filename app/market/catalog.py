"""Operations on catalogue records without a GUI."""

def stock(product):
    return sum(not key["is_sold"] for key in product["keys"])


def search(products, query="", category=None, descending=False):
    matches = (p for p in products if p["status"] == "active"
               and query.lower() in p["title"].lower()
               and category in (None, p["category_id"]))
    return sorted(matches, key=lambda p: p["price"], reverse=descending)


def prepare_keys(products, codes):
    existing = {k["value"] for p in products for k in p["keys"]}
    if existing.intersection(codes) or len(set(codes)) != len(codes):
        raise ValueError("В файле есть повторные или ранее загруженные ключи")
    return [{"value": code, "is_sold": False} for code in codes]
