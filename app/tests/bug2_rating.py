from demo import demonstrate

if __name__ == "__main__":
    demonstrate("market/orders.py", " or not MIN_RATING <= rating <= MAX_RATING", "",
                {"test_zero_grade", "test_bad_grade"})
