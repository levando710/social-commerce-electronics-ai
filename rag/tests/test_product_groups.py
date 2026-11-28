import gzip
import json
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from phone_assistant.data.preparation import prepare_product_groups as module


def ratings_file(folder, name, rows):
    path = folder / name
    with gzip.open(path, "wt", encoding="utf-8") as stream:
        stream.write("user_id,parent_asin,rating,timestamp\n")
        stream.writelines(",".join(map(str, row)) + "\n" for row in rows)
    return path


class ProductGroupSplitTest(unittest.TestCase):
    def test_users_are_chosen_by_training_history_never_by_targets(self):
        groups = {"PH": "phone"}
        in_train = {f"i{n}": (n, 5.0) for n in range(4)} | {"PH": (0, 5.0)}
        only_test = {f"i{n}": (n, 5.0) for n in range(4)} | {"PH": (99, 5.0)}
        only_validation = {f"i{n}": (n, 5.0) for n in (0, 1, 2, 50)} | {"PH": (40, 5.0)}
        users, pools = module.sample_users({"a": in_train, "b": only_test, "c": only_validation}, groups, per_group=10)
        self.assertEqual(users, {"a"})
        self.assertEqual(pools["phone"], 1)

    def test_histories_merge_both_files_keep_first_event_and_only_positive(self):
        with tempfile.TemporaryDirectory() as temporary:
            folder = Path(temporary)
            first = ratings_file(folder, "a.gz", [("u", "PH", 5, 10), ("u", "x", 2, 11), ("u", "y", 4, 12), ("v", "y", 5, 1)])
            second = ratings_file(folder, "b.gz", [("u", "z", 5, 13), ("u", "w", 5, 14), ("u", "q", 4, 15), ("u", "PH", 5, 99)])
            histories = module.candidate_histories([first, second], {"PH": "phone"})
        self.assertEqual(set(histories), {"u"})  # v never touched a group
        self.assertEqual(set(histories["u"]), {"PH", "y", "z", "w", "q"})  # the 2-star item is dropped
        self.assertEqual(histories["u"]["PH"][0], 10)

    def test_equal_timestamps_do_not_depend_on_file_order(self):
        with tempfile.TemporaryDirectory() as temporary:
            folder = Path(temporary)
            first = ratings_file(folder, "a.gz", [("u", "PH", 4, 10)] + [("u", f"i{n}", 5, n) for n in range(4)])
            second = ratings_file(folder, "b.gz", [("u", "PH", 5, 10)])
            results = [module.candidate_histories(order, {"PH": "phone"})["u"]["PH"]
                       for order in ([first, second], [second, first])]
        self.assertEqual(results, [(10, 5.0), (10, 5.0)])

    def test_metadata_reader_returns_wanted_records_and_reports_missing(self):
        with tempfile.TemporaryDirectory() as temporary:
            path = Path(temporary) / "meta.jsonl"
            path.write_text(json.dumps({"title": "A1", "parent_asin": "A1"}) + "\n"
                            + json.dumps({"title": "A2", "parent_asin": "A2"}, separators=(",", ":")) + "\n",
                            encoding="utf-8")
            products, missing = module.metadata_for([path], {"A1", "A2", "A3"})
        self.assertEqual((set(products), missing), ({"A1", "A2"}, {"A3"}))

    def test_statistics_count_cold_targets_per_group(self):
        row = lambda item: {"item_id": item}
        split = {"train": [row("a")], "validation": [row("PH")], "test": [row("LP")]}
        result = module.split_statistics(split, {"PH": "phone", "LP": "laptop"})
        self.assertEqual(result["by_group"]["phone"], {"validation": 1, "validation_cold": 1, "test": 0, "test_cold": 0, "items": 1})
        self.assertEqual(result["by_group"]["laptop"]["test_cold"], 1)


if __name__ == "__main__":
    unittest.main()
