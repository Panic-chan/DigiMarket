from demo import demonstrate

if __name__ == "__main__":
    demonstrate("market/orders.py", '["balance"] += order["price"]',
                '["balance"] -= order["price"]',
                {"test_reject", "test_repeat_decision", "test_no_double_payment", "test_price_snapshot"})
