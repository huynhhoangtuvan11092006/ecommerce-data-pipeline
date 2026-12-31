from unittest import TestCase

import pandas as pd

from src.profiling.temporal_analysis import FIELDS, check_sequence, order_counts, parse_dates


class TemporalTests(TestCase):
    def test_blank_and_malformed_are_distinct(self):
        values = ["2020-01-31 23:59:59", " ", "2020-02-31 00:00:00"]
        orders = pd.DataFrame({column: values for column in FIELDS.values()})
        dates, report = parse_dates(orders)
        self.assertTrue((report[["valid", "missing", "invalid"]] == 1).all().all())
        self.assertEqual(order_counts(dates.purchase, "D").orders.sum(), 1)

    def test_calendar_gaps_and_leap_day(self):
        dates = pd.Series(pd.to_datetime(["2020-01-31", "2020-03-01", "2020-03-01"]))
        self.assertEqual(order_counts(dates, "M").orders.tolist(), [1, 0, 2])
        daily = order_counts(dates, "D")
        self.assertEqual(len(daily), 31)
        self.assertEqual(daily.orders.sum(), 3)

    def test_equal_allowed_missing_excluded_and_reversed_flagged(self):
        dates = pd.DataFrame({key: pd.to_datetime(["2020-01-02"] * 3) for key in FIELDS})
        dates["delivery"] = pd.to_datetime(["2020-01-01", None, "2020-01-02"])
        checks = check_sequence(dates).set_index("rule")
        self.assertEqual(checks.loc["delivery_before_purchase"].tolist(), [2, 1, 1])
        self.assertEqual(checks.loc["any_sequence_violation", "flagged"], 1)

    def test_no_usable_purchase_time(self):
        with self.assertRaises(ValueError):
            order_counts(pd.Series([pd.NaT]), "D")
