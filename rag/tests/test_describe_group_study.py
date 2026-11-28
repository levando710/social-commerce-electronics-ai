import unittest

import numpy as np

from phone_assistant.evaluation.analysis.describe_group_study import (
    TARGET_BINS, bins, sensitivity, uncertainty_tables)


class DescribeGroupStudyTests(unittest.TestCase):
    def test_bins_cover_every_value_once(self):
        degree = np.array([0, 1, 2, 4, 5, 900])
        masks = bins(degree, TARGET_BINS)
        self.assertEqual([int(mask.sum()) for _, mask in masks], [1, 1, 2, 2])
        self.assertTrue((sum(mask.astype(int) for _, mask in masks) == 1).all())

    def test_sensitivity_changes_one_parameter_at_a_time(self):
        base = {"dim": 64, "layers": 2}
        runs = [(base, 0.5), ({"dim": 16, "layers": 2}, 0.25), ({"dim": 128, "layers": 3}, 0.9)]
        self.assertEqual(sensitivity(runs, base, "dim", (16, 64, 128)), [0.25, 0.5, None])

    def test_uncertainty_cells(self):
        rows = [{"method": "popularity", "slice": part, "metric": "hr@10", "mean": "0.0055", "sd_over_seeds": "0",
                 "ci95_low": "0.0042", "ci95_high": "0.0069"}
                for part in ("all", "phone", "laptop", "headphones", "warm", "cold")]
        self.assertIn("| Phổ biến | 0,55 ± 0,00 [0,42; 0,69] |", uncertainty_tables(rows, "hr@10"))


if __name__ == "__main__":
    unittest.main()
