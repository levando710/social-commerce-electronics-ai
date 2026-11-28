import json
from pathlib import Path
import tempfile
import unittest

from phone_assistant.data.preparation.translate_search_queries import translate
from phone_assistant.recommendation.recsys_data import read_jsonl


class TranslateTests(unittest.TestCase):
    def test_a_rewrite_that_changes_a_number_is_asked_again(self):
        calls = []

        def ask(prompt):
            calls.append(prompt)
            rows = json.loads(prompt[prompt.index("Queries:\n") + 9:prompt.rindex("]") + 1])
            wrong = len(calls) == 1
            return json.dumps([{"id": row["id"], "query": "laptop RAM 8 GB" if wrong else "laptop RAM 16 GB"}
                               for row in rows])

        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "vi.jsonl"
            translate([{"query_id": "a", "query": "a laptop with 16 GB of RAM"}], ask, path)
            self.assertEqual(read_jsonl(path), [{"query_id": "a", "query": "laptop RAM 16 GB"}])
            self.assertEqual(len(calls), 2)
            translate([{"query_id": "a", "query": "a laptop with 16 GB of RAM"}], ask, path)
            self.assertEqual(len(calls), 2)


if __name__ == "__main__":
    unittest.main()
