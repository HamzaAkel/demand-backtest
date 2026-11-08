import tempfile
from pathlib import Path
import unittest

import numpy as np

from forecast import DAY, TEST, features, load, metrics, ridge, run


class ForecastTests(unittest.TestCase):
    def test_entire_target_day_and_future_invisible(self):
        target = TEST.replace(hour=17)
        history = {target - 7 * DAY: (10, 1), target - DAY: (20, 1)}
        expected = features(target, 1, history)
        history.update({TEST: (10000, 1), target: (500, 1), target + DAY: (777, 0)})
        self.assertEqual(features(target, 1, history), expected)

    def test_missing_last_week_uses_older_same_hour(self):
        data = {TEST - 14 * DAY: (16, 0), TEST - 21 * DAY: (12, 0)}
        self.assertEqual(features(TEST, 0, data)[0], 14)
        self.assertIsNone(features(TEST, 0, {}))

    def test_constant_columns(self):
        pred = ridge(np.ones((4, 3)), np.array([1, 2, 3, 4]), np.ones((1, 3)), 10)
        np.testing.assert_allclose(pred, [2.5])

    def test_bias_direction(self):
        m = metrics(np.array([1, 10]), np.array([2, 5]))
        self.assertEqual((m["mae"], m["bias"]), (3, -2))

    def test_duplicate_slot_rejected(self):
        with tempfile.TemporaryDirectory() as d:
            p = Path(d) / "in.csv"
            p.write_text("slot,cnt,workingday\n" + "2012-01-01T10:00,1,1\n" * 2)
            with self.assertRaises(ValueError):
                load(p)

    def test_holdout_cannot_select_regularization(self):
        series = {TEST + DAY * i: (i % 7 + 3, 1) for i in range(-150, 7)}
        result, rows = run(series)
        series[TEST] = (99999, 1)
        changed, changed_rows = run(series)
        self.assertEqual(result["validation_mae"], changed["validation_mae"])
        self.assertEqual(rows[0][3], changed_rows[0][3])

    def test_partial_input_fails(self):
        with self.assertRaises(ValueError):
            run({TEST: (5, 1), TEST - 7 * DAY: (3, 1)})
