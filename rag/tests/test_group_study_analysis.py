import json
import sys
import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace

import numpy as np
import torch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
sys.path.insert(0, str(Path(__file__).resolve().parent))
from phone_assistant.evaluation.analysis import analyze_group_study as analysis
from phone_assistant.training import fit_cold_mapping as mapping
from phone_assistant.training import train_group_recsys as trainer
from test_group_recsys import tiny_features, tiny_split


class ColdMappingTest(unittest.TestCase):
    def test_ridge_recovers_a_linear_relation_and_leaves_warm_items_untouched(self):
        rng = np.random.default_rng(0)
        content = torch.tensor(np.column_stack([rng.normal(size=(40, 3)), np.ones(40)]), dtype=torch.float32)
        truth = torch.tensor(rng.normal(size=(4, 2)), dtype=torch.float32)
        np.testing.assert_allclose(mapping.ridge(content, content @ truth, 1e-8).numpy(), truth.numpy(), atol=1e-4)
        items, bias = (content @ truth).clone(), torch.zeros(40)
        warm = torch.arange(40) < 30
        items[~warm] = 99.0  # whatever the untrained rows hold must not matter
        new_items, new_bias = mapping.mapped_items(items, bias, content, warm, 1e-6, 1.0)
        torch.testing.assert_close(new_items[warm], items[warm])
        self.assertTrue(torch.all(new_items[~warm] != 99.0))
        ratio = new_items[~warm].norm(dim=1).mean() / items[warm].norm(dim=1).mean()
        self.assertAlmostEqual(float(ratio), 1.0, places=4)

    def test_choice_respects_the_warm_item_limit(self):
        rows = [{"cold_hr@10": 0.9, "warm_ndcg@10": 0.5}, {"cold_hr@10": 0.3, "warm_ndcg@10": 0.97}]
        self.assertEqual(mapping.choose(rows, base_warm=1.0), rows[1])
        self.assertIsNone(mapping.choose(rows[:1], base_warm=1.0))


class StatisticsTest(unittest.TestCase):
    def test_per_user_values_average_over_seeds(self):
        ranks = np.array([[1, 11], [3, 2]])
        np.testing.assert_allclose(analysis.per_user(ranks, "hr@10"), [1.0, 0.5])
        np.testing.assert_allclose(analysis.per_user(ranks, "ndcg@10"), [(1 + 0.5) / 2, (0 + 1 / np.log2(3)) / 2])

    def test_paired_interval_excludes_zero_only_for_a_real_difference(self):
        rng = np.random.default_rng(1)
        base = rng.random(500)
        better = analysis.paired_comparison(base + 0.2, base, resamples=2000)
        self.assertGreater(better["ci95"][0], 0)
        self.assertLess(better["p_permutation"], 0.01)
        noise = analysis.paired_comparison(base + rng.normal(0, 0.5, 500), base, resamples=2000)
        self.assertLess(noise["ci95"][0], 0)
        self.assertGreater(noise["ci95"][1], 0)

    def test_sparse_differences_get_the_exact_permutation_p_value(self):
        # six users improve, 120 tie: the two-sided sign-flip probability is 2 / 2**6
        difference = np.r_[np.ones(6), np.zeros(120)]
        self.assertAlmostEqual(analysis.sign_flip_p(difference), 2 / 64, delta=0.003)
        self.assertEqual(analysis.sign_flip_p(np.zeros(5)), 1.0)

    def test_non_inferiority_needs_the_bound_above_zero(self):
        base = np.random.default_rng(2).random(400)
        self.assertTrue(analysis.non_inferiority(base, base)["non_inferior"])
        self.assertFalse(analysis.non_inferiority(base * 0.9, base)["non_inferior"])

    def test_holm_adjustment(self):
        np.testing.assert_allclose(analysis.holm([0.01, 0.04, 0.03]), [0.03, 0.06, 0.06])


class EndToEndTest(unittest.TestCase):
    def test_tune_final_mapping_and_analysis_connect(self):
        protocol = json.loads(trainer.PROTOCOL.read_text(encoding="utf-8"))
        protocol.update(learned_methods=["graph_multimodal", "graph_text_only", "graph_gated"], tuning_seed=1,
                        final_seeds=[1, 2], grid=[{}], grid_without_layers={}, training={"max_epochs": 2, "eval_every": 1, "patience": 5})
        protocol["base"] = {**protocol["base"], "dim": 4, "batch_size": 16}
        protocol["primary_comparisons"]["C3_cold_start"].update(ridge_lambdas=[1.0], scales=[1.0])
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            (root / "split").mkdir()
            data = tiny_split(root / "split")
            features = tiny_features(data)
            evaluation = root / "evaluation"
            evaluation.mkdir()
            args = SimpleNamespace(phase="tune", output=evaluation, shard="0/1", methods=None, max_hours=0, device="cpu")
            trainer.execute(args, protocol, data, features, {"v": 1})
            args.phase = "final"
            trainer.execute(args, protocol, data, features, {"v": 1})
            trainer.reference_runs(protocol, data, features, evaluation, {"v": 1}, "cpu")
            base, files, contract = mapping.base_runs(protocol, evaluation)
            self.assertIn(base, protocol["learned_methods"])
            self.assertEqual((len(files), contract), (len(protocol["final_seeds"]), {"v": 1}))
            # a tolerance of 100% accepts every setting, so the test part of the mapping is exercised
            original = mapping.choose
            mapping.choose = lambda rows, base: original(rows, base, tolerance=1.0)
            try:
                mapping.run(data, features, files, protocol, root / "mapping", "cpu")
                (root / "mapping/contract.json").write_text(
                    json.dumps({"base_method": base, "base_contract": contract}), encoding="utf-8")
            finally:
                mapping.choose = original
            groups = {item: ("phone", "laptop", "headphones")[n % 3] for n, item in enumerate(data.item_ids)}
            table, primary = analysis.analyze(data, groups, protocol, evaluation, root / "mapping", root / "analysis")
            self.assertEqual(len(primary), 2 + 3 * 2)
            self.assertTrue(all(row["p_holm"] >= row["p_permutation"] for row in primary))
            extra = json.loads((root / "analysis/supplementary.json").read_text(encoding="utf-8"))
            self.assertEqual(extra["base_method"], base)
            self.assertIn("group_gates_vs_shared_gate", extra)
            self.assertIn("cold_mapping_image_only", {row["method"] for row in table})


if __name__ == "__main__":
    unittest.main()
