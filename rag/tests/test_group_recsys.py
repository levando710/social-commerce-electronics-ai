import json
import sys
import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace

import numpy as np
import torch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from phone_assistant.recommendation import group_ranking as ranking
from phone_assistant.recommendation.modality_gate import make_group_model
from phone_assistant.recommendation.recsys_data import InteractionData, sha256
from phone_assistant.training import train_group_recsys as trainer
from phone_assistant.training.train_recsys import evaluate_vectors


def tiny_split(folder, users=12, items=30):
    rng = np.random.default_rng(0)
    rows = {"train": [], "validation": [], "test": []}
    for user in range(users):
        chosen = rng.permutation(items - 4)[:5]  # the last four items never train: cold
        rows["train"] += [(user, int(i)) for i in chosen[:3]]
        rows["validation"].append((user, int(chosen[3])))
        rows["test"].append((user, int(items - 4 + user % 4)))
    for name, pairs in rows.items():
        (folder / f"{name}.jsonl").write_text(
            "".join(json.dumps({"user_id": f"u{u:02d}", "item_id": f"i{i:02d}"}) + "\n" for u, i in pairs), encoding="utf-8")
    (folder / "id_maps.json").write_text(json.dumps({"users": {f"u{u:02d}": u for u in range(users)},
                                                     "items": {f"i{i:02d}": i for i in range(items)}}), encoding="utf-8")
    names = ["train.jsonl", "validation.jsonl", "test.jsonl", "id_maps.json"]
    (folder / "manifest.json").write_text(
        json.dumps({"artifacts_sha256": {name: sha256(folder / name) for name in names}}), encoding="utf-8")
    return InteractionData(folder)


def tiny_features(data):
    rng = np.random.default_rng(1)
    specs = {item: [f"ram={n % 3}"] for n, item in enumerate(data.item_ids)}
    return {"text": rng.normal(size=(data.n_items, 8)).astype(np.float32),
            "image": rng.normal(size=(data.n_items, 6)).astype(np.float32),
            "image_mask": np.arange(data.n_items) % 5 != 0, "specs": specs}


class GroupRecsysTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.temporary = tempfile.TemporaryDirectory()
        cls.data = tiny_split(Path(cls.temporary.name))
        cls.features = tiny_features(cls.data)

    @classmethod
    def tearDownClass(cls):
        cls.temporary.cleanup()

    def test_batched_ranks_match_the_reference_evaluator_including_ties(self):
        generator = torch.Generator().manual_seed(3)
        users = torch.randint(-2, 3, (self.data.n_users, 3), generator=generator).float()
        items = torch.randint(-2, 3, (self.data.n_items, 3), generator=generator).float()  # small integers: many ties
        bias = torch.zeros(self.data.n_items)
        for split in ("validation", "test"):
            _, details = evaluate_vectors(users.numpy(), items.numpy(), bias.numpy(), self.data, split)
            ranks = ranking.rank_targets(users, items, bias, self.data, split, batch_size=5)
            self.assertEqual(ranks.tolist(), [row["rank"] for row in details])

    def test_negatives_are_trainable_items_the_user_has_not_seen(self):
        sampler = ranking.NegativeSampler(self.data)
        users = np.repeat(np.arange(self.data.n_users), 200)
        drawn = sampler(users, np.random.default_rng(0))
        self.assertTrue(np.all(self.data.item_degree[drawn] > 0))
        self.assertFalse(any(int(item) in self.data.train_seen[int(u)] for u, item in zip(users, drawn)))

    def test_every_method_trains_and_returns_vectors_for_all_items(self):
        setting = {"dim": 4, "layers": 2, "learning_rate": 0.01, "reg": 1e-4, "ssl_weight": 0.05, "batch_size": 16}
        training = {"max_epochs": 2, "eval_every": 1, "patience": 5}
        for method in ("lightgcn", "vbpr", "bm3", "graph_text_only", "graph_multimodal", "graph_multimodal_gcl", "graph_gated"):
            result, vectors = trainer.train(method, setting, 42, self.data, self.features, training, "cpu")
            self.assertEqual((result["epochs_run"], len(vectors[1])), (2, self.data.n_items), method)
            self.assertNotIn("test", result)

    def test_gated_graph_with_unit_gates_equals_the_multimodal_graph(self):
        settings = dict(dim=4, layers=2, reg=1e-4, ssl_weight=0.05)
        groups = {item: "phone" for item in self.data.item_ids[::3]}
        torch.manual_seed(0)
        plain = make_group_model("graph_multimodal", self.data, self.features, groups, **settings)
        torch.manual_seed(0)
        gated = make_group_model("graph_gated", self.data, self.features, groups, **settings)
        for expected, observed in zip(plain.export_vectors(), gated.export_vectors()):
            torch.testing.assert_close(observed, expected)
        with torch.no_grad():
            gated.gate_logits[0, 1] = 3.0
        self.assertFalse(torch.allclose(gated.export_vectors()[1], plain.export_vectors()[1]))

    def test_values_of_a_single_item_leave_the_graph_consistent(self):
        features = {**self.features, "specs": {item: list(tokens) for item, tokens in self.features["specs"].items()}}
        features["specs"][self.data.item_ids[0]].append("model=only-here")
        features["spec_hierarchy"] = {"value_to_attribute": {"ram=0": "ram", "ram=1": "ram", "ram=2": "ram",
                                                             "model=only-here": "model"},
                                      "attribute_to_group": {"ram": "compute", "model": "identity"}}
        pruned = trainer.shared_specs(features, 2)
        self.assertNotIn("model=only-here", pruned["specs"][self.data.item_ids[0]])
        self.assertEqual(pruned["spec_hierarchy"]["attribute_to_group"], {"ram": "compute"})
        make_group_model("graph_multimodal", self.data, pruned, {}, dim=4, layers=2, reg=1e-4, ssl_weight=0)

    def test_protocol_gives_every_method_the_same_number_of_distinct_settings(self):
        protocol = json.loads(trainer.PROTOCOL.read_text(encoding="utf-8"))
        sizes = {len(trainer.grid_for(protocol, method)) for method in protocol["learned_methods"]}
        self.assertEqual(sizes, {len(protocol["grid"])})
        self.assertEqual(len(trainer.planned_runs(protocol, "tune")), len(protocol["grid"]) * len(protocol["learned_methods"]))

    def test_tune_then_final_selects_on_validation_and_resumes(self):
        protocol = {"learned_methods": ["lightgcn"], "tuning_seed": 1, "final_seeds": [1, 2],
                    "base": {"dim": 4, "layers": 1, "learning_rate": 0.01, "reg": 1e-4, "ssl_weight": 0, "batch_size": 16},
                    "grid": [{}, {"dim": 8}], "training": {"max_epochs": 2, "eval_every": 1, "patience": 5},
                    "content_profile_text_weights": [0.0, 1.0]}
        with tempfile.TemporaryDirectory() as temporary:
            output = Path(temporary)
            args = SimpleNamespace(phase="final", output=output, shard="0/1", methods=None, max_hours=0, device="cpu")
            with self.assertRaises(ValueError):
                trainer.execute(args, protocol, self.data, self.features, {"v": 1})
            args.phase = "tune"
            self.assertTrue(trainer.execute(args, protocol, self.data, self.features, {"v": 1}))
            args.phase = "final"
            self.assertTrue(trainer.execute(args, protocol, self.data, self.features, {"v": 1}))
            self.assertTrue(trainer.execute(args, protocol, self.data, self.features, {"v": 1}))
            self.assertEqual(len(list((output / "final/lightgcn").glob("*.ranks.npz"))), 2)
            with self.assertRaises(ValueError):
                trainer.execute(args, protocol, self.data, self.features, {"v": 2})
            trainer.reference_runs(protocol, self.data, self.features, output, {"v": 1}, "cpu")
            reference = json.loads((output / "reference/reference.json").read_text(encoding="utf-8"))
            self.assertEqual(set(reference["metrics"]), {"popularity", "content_profile", "content_profile_cold"})
            self.assertEqual(reference["metrics"]["popularity"]["test"]["hr@5"], 0.0)  # all test targets are cold


if __name__ == "__main__":
    unittest.main()
