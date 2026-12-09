import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from assistant.llm import LLMFailure
from search.constraints import OUT_OF_SCOPE
from search.llm_understanding import LLMUnderstander, build
from search.needs import criteria_for, expand, need_ids


def pairs(understanding):
    return [(c["name"], c["operator"], c["value"]) for c in understanding.constraints]


class NeedsTableTest(unittest.TestCase):
    def test_every_criterion_names_a_field_the_site_has(self):
        from search.catalog import FIELD_LABELS
        known = {"ramGb", "storageGb", "screenInch", "batteryHealth", "noiseCancelling", "connectivity",
                 "chipTier", *FIELD_LABELS}
        from search.needs import load_needs
        for need in load_needs().values():
            for category, rows in need["criteria"].items():
                self.assertIn(category, {"laptop", "dien-thoai", "tai-nghe", "default"})
                for name, operator, _ in rows:
                    self.assertIn(name, known)
                    self.assertIn(operator, {"eq", "gte", "lte"})

    def test_a_need_means_different_things_for_different_devices(self):
        self.assertEqual(criteria_for("gaming", "laptop")[0], ["ramGb", "gte", 16])
        self.assertEqual(criteria_for("gaming", "dien-thoai")[0], ["ramGb", "gte", 8])
        self.assertEqual(criteria_for("gaming", "tai-nghe"), [])
        self.assertEqual(criteria_for("quiet", None), [])
        self.assertEqual(criteria_for("nonsense", "laptop"), [])

    def test_a_field_the_shopper_named_is_not_overridden(self):
        rows = expand(["gaming"], "laptop", {"ramGb"})
        self.assertEqual([(r["name"], r["need"]) for r in rows], [("chipTier", "gaming"), ("gpuDiscrete", "gaming")])

    def test_a_need_without_a_field_adds_no_constraint(self):
        self.assertIn("quiet", need_ids())
        # noise cancelling means something only for headphones
        self.assertEqual(expand(["quiet"], "dien-thoai", set()), [])
        self.assertEqual(expand(["quiet"], None, set()), [])


class BuildTest(unittest.TestCase):
    def test_a_normal_answer_becomes_constraints(self):
        raw = {"category": "laptop", "brand": "Dell", "priceMax": 12_000_000.0, "ramGbMin": 16,
               "needs": ["gaming"], "searchText": "laptop gaming"}
        result = build(raw, "laptop Dell chơi game dưới 12 triệu ram 16gb")
        self.assertEqual(pairs(result), [("category", "eq", "laptop"), ("brand", "eq", "Dell"),
                                         ("price", "lte", 12_000_000), ("ramGb", "gte", 16),
                                         ("chipTier", "gte", 4), ("gpuDiscrete", "eq", True)])
        self.assertEqual(result.search_text, "laptop gaming Dell RAM 16GB")
        self.assertEqual(result.needs, ["gaming"])

    def test_a_brand_or_colour_the_message_never_names_is_dropped(self):
        raw = {"category": "dien-thoai", "brand": "Apple", "color": "đen", "brandNot": ["Samsung"]}
        self.assertEqual(pairs(build(raw, "điện thoại pin trâu")), [("category", "eq", "dien-thoai")])

    def test_a_product_line_stands_for_its_brand_and_refusals_are_not_equal(self):
        raw = {"brand": "Apple", "brandNot": ["Samsung"], "colorNot": ["đen"]}
        result = build(raw, "iphone 13 không lấy samsung, không màu đen")
        self.assertEqual(pairs(result), [("brand", "eq", "Apple"), ("brand", "ne", "Samsung"), ("color", "ne", "đen")])

    def test_unusable_values_are_dropped(self):
        raw = {"category": "may-giat", "brand": "Zzz", "priceMin": "5tr", "priceMax": -3, "ramGbMin": True,
               "storageGbMin": float("inf"), "batteryHealthMin": 400, "needs": ["bay", "gaming"], "searchText": 5}
        result = build(raw, "máy zzz 5tr")
        self.assertEqual(pairs(result), [("ramGb", "gte", 8), ("chipTier", "gte", 4)])
        self.assertEqual(result.needs, ["gaming"])
        self.assertIsNone(result.search_text)

    def test_a_reversed_price_range_is_dropped(self):
        self.assertEqual(pairs(build({"priceMin": 9_000_000, "priceMax": 5_000_000}, "laptop")), [])

    def test_something_not_sold_here_is_out_of_scope(self):
        result = build({"outOfScope": True, "brand": "Apple"}, "ốp lưng iphone 14")
        self.assertEqual(pairs(result), [("category", "eq", OUT_OF_SCOPE)])

    def test_the_search_text_is_kept_short(self):
        self.assertEqual(len(build({"searchText": "a " * 200}, "x").search_text), 120)

    def test_stated_specs_are_written_back_into_the_search_text(self):
        raw = {"category": "dien-thoai", "color": "tím", "ramGbMin": 12, "storageGbMin": 256,
               "priceMax": 8_000_000, "searchText": "điện thoại chụp ảnh tốt"}
        result = build(raw, "điện thoại màu tím ram 12gb bộ nhớ 256gb dưới 8 triệu chụp ảnh tốt")
        self.assertEqual(result.search_text, "điện thoại chụp ảnh tốt màu tím RAM 12GB bộ nhớ 256GB")

    def test_price_negations_and_needs_are_not_written_back(self):
        raw = {"category": "dien-thoai", "brand": "Apple", "brandNot": ["Samsung"], "priceMax": 8_000_000,
               "needs": ["gaming"], "searchText": "điện thoại"}
        result = build(raw, "điện thoại apple không phải samsung chơi game dưới 8 triệu")
        self.assertEqual(result.search_text, "điện thoại Apple")

    def test_a_word_the_phrase_already_has_is_not_repeated(self):
        result = build({"brand": "Dell", "searchText": "laptop dell mỏng"}, "laptop dell mỏng")
        self.assertEqual(result.search_text, "laptop dell mỏng")

    def test_no_phrase_stays_no_phrase_so_the_whole_message_is_searched(self):
        self.assertIsNone(build({"ramGbMin": 12}, "điện thoại ram 12gb trở lên").search_text)


class FakeStore:
    def __init__(self, allowed=True):
        self.allowed = allowed
        self.reserved = 0

    def reserve_llm_request(self, limit):
        self.reserved += 1
        return self.allowed


def understander(store, answer=None, error=None):
    base = LLMUnderstander(store, "key", "model", __import__("assistant.llm", fromlist=["x"]).LLMSettings(
        base_url="https://example.test/v1", daily_limit=10))
    def ask(message, deadline, previous=()):
        if error:
            raise error
        return answer
    base._ask = ask
    return base


class UnderstandTest(unittest.TestCase):
    def test_failures_return_none_so_the_caller_uses_the_parser(self):
        for error in (LLMFailure("llm_timeout"), ValueError("bad json"), KeyError("choices")):
            self.assertIsNone(understander(FakeStore(), error=error).understand("laptop", [], 1e12))
        self.assertIsNone(understander(FakeStore(), answer=["not", "a", "dict"]).understand("laptop", [], 1e12))

    def test_a_good_answer_is_returned(self):
        result = understander(FakeStore(), answer={"category": "laptop"}).understand("laptop", [], 1e12)
        self.assertEqual(pairs(result), [("category", "eq", "laptop")])

    def test_only_a_configured_model_is_used(self):
        with patch.dict("os.environ", {}, clear=True):
            self.assertIsNone(LLMUnderstander.from_environment(FakeStore()))
        keys = {"AI_LLM_API_KEY": "k", "AI_LLM_MODEL": "m", "AI_LLM_BASE_URL": "https://example.test/v1"}
        with patch.dict("os.environ", keys, clear=True):
            self.assertIsNotNone(LLMUnderstander.from_environment(FakeStore()))
        with patch.dict("os.environ", {**keys, "AI_UNDERSTANDING": "rules"}, clear=True):
            self.assertIsNone(LLMUnderstander.from_environment(FakeStore()))
        with patch.dict("os.environ", {**keys, "AI_LLM_BASE_URL": "http://example.test/v1"}, clear=True):
            self.assertIsNone(LLMUnderstander.from_environment(FakeStore()))

    def test_the_daily_limit_stops_the_call(self):
        store = FakeStore(allowed=False)
        real = LLMUnderstander(store, "key", "model", __import__("assistant.llm", fromlist=["x"]).LLMSettings(
            base_url="https://example.test/v1", daily_limit=1))
        self.assertIsNone(real.understand("laptop", [], 1e12))
        self.assertEqual(store.reserved, 1)


class ChatTest(unittest.TestCase):
    def chat(self, ask, message):
        from fastapi.testclient import TestClient

        import main
        from test_api import HEADERS, POST

        with tempfile.TemporaryDirectory() as folder:
            environment = {"AI_DB_PATH": str(Path(folder) / "db.sqlite3"), "AI_SERVICE_TOKEN": "test-token",
                           "AI_PRICE_MODEL_DIR": folder, "AI_LLM_API_KEY": "k", "AI_LLM_MODEL": "m",
                           "AI_LLM_BASE_URL": "https://example.test/v1", "AI_LLM_DAILY_REQUEST_LIMIT": "100"}
            with patch.dict("os.environ", environment, clear=True), patch.object(LLMUnderstander, "_ask", ask), \
                    patch("assistant.llm.httpx.AsyncClient", side_effect=RuntimeError("no network")), \
                    TestClient(main.create_app()) as client:
                client.put("/v1/posts/1", headers=HEADERS, json=POST)
                response = client.post("/v1/chat", headers=HEADERS,
                                       json={"userId": 1, "sessionId": "s", "message": message})
        events = {}
        for block in response.text.strip().split("\n\n"):
            name, data = block.splitlines()
            events[name.removeprefix("event: ")] = json.loads(data.removeprefix("data: "))
        return events

    def test_the_model_is_read_first_and_the_done_event_says_so(self):
        events = self.chat(lambda self, message, deadline, previous=(): {"category": "laptop", "priceMax": 9_000_000,
                                                            "needs": ["gaming"]}, "máy chơi game dưới 9 triệu")
        got = [(c["name"], c["operator"], c["value"]) for c in events["constraints"]]
        self.assertEqual(got, [("category", "eq", "laptop"), ("price", "lte", 9_000_000), ("ramGb", "gte", 16),
                               ("chipTier", "gte", 4), ("gpuDiscrete", "eq", True)])
        self.assertEqual(events["constraints"][2]["need"], "gaming")
        self.assertEqual(events["done"]["understanding"], "llm")

    def test_a_failed_model_falls_back_to_the_parser(self):
        def ask(self, message, deadline, previous=()):
            raise LLMFailure("llm_timeout")
        events = self.chat(ask, "laptop dưới 9 triệu")
        got = [(c["name"], c["operator"], c["value"]) for c in events["constraints"]]
        self.assertEqual(got, [("category", "eq", "laptop"), ("price", "lte", 9_000_000)])
        self.assertNotIn("understanding", events["done"])


if __name__ == "__main__":
    unittest.main()


class ProviderOptionsTest(unittest.TestCase):
    def test_deepseek_reasoning_is_switched_off_and_other_providers_are_left_alone(self):
        import httpx

        from assistant.llm import provider_options
        self.assertEqual(provider_options(httpx.URL("https://api.deepseek.com/chat/completions")),
                         {"thinking": {"type": "disabled"}})
        self.assertEqual(provider_options(httpx.URL("https://api.openai.com/v1/chat/completions")), {})


class BuildSessionFieldsTest(unittest.TestCase):
    def test_intent_and_what_to_take_back_are_read_and_checked(self):
        raw = {"intent": "guide", "clearPrevious": True, "dropPrevious": ["gaming", "price", "nonsense", 5]}
        result = build(raw, "x")
        self.assertEqual((result.intent, result.clear_all, result.drop), ("guide", True, frozenset({"gaming", "price"})))
        empty = build({"intent": "other", "clearPrevious": "yes", "dropPrevious": "price"}, "x")
        self.assertEqual((empty.intent, empty.clear_all, empty.drop), (None, False, frozenset()))


class SessionStoreTest(unittest.TestCase):
    def test_a_constraint_can_be_taken_back_by_the_need_that_made_it(self):
        from store import Store
        with tempfile.TemporaryDirectory() as folder:
            store = Store(str(Path(folder) / "db.sqlite3"))
            first = [{"name": "category", "operator": "eq", "value": "laptop"},
                     {"name": "price", "operator": "lte", "value": 20_000_000},
                     {"name": "ramGb", "operator": "gte", "value": 16, "need": "gaming"},
                     {"name": "chipTier", "operator": "gte", "value": 4, "need": "gaming"}]
            store.merge_constraints(1, "s", first)
            self.assertEqual(store.session_constraints(1, "s"), first)
            kept = store.merge_constraints(1, "s", [], frozenset({"gaming"}))
            self.assertEqual([item["name"] for item in kept], ["category", "price"])
            self.assertEqual(store.merge_constraints(1, "s", [], frozenset({"*"})), [])
            self.assertEqual(store.session_constraints(2, "other"), [])


class ConversationTest(unittest.TestCase):
    def test_the_model_can_drop_one_condition_or_all_of_them_in_a_later_turn(self):
        from fastapi.testclient import TestClient

        import main
        from test_api import HEADERS, POST

        script = {
            "điện thoại chơi game dưới 15 triệu": {"category": "dien-thoai", "priceMax": 15_000_000,
                                                   "needs": ["gaming"]},
            "bỏ tiêu chí chơi game": {"dropPrevious": ["gaming"]},
            "tôi đổi ý, muốn tìm máy có màn hình đẹp": {"clearPrevious": True, "searchText": "máy màn hình đẹp"},
        }
        seen = []

        def ask(self, message, deadline, previous=()):
            seen.append([item["name"] for item in previous])
            return script[message]

        with tempfile.TemporaryDirectory() as folder:
            environment = {"AI_DB_PATH": str(Path(folder) / "db.sqlite3"), "AI_SERVICE_TOKEN": "test-token",
                           "AI_PRICE_MODEL_DIR": folder, "AI_LLM_API_KEY": "k", "AI_LLM_MODEL": "m",
                           "AI_LLM_BASE_URL": "https://example.test/v1", "AI_LLM_DAILY_REQUEST_LIMIT": "100"}
            with patch.dict("os.environ", environment, clear=True), patch.object(LLMUnderstander, "_ask", ask), \
                    patch("assistant.llm.httpx.AsyncClient", side_effect=RuntimeError("no network")), \
                    TestClient(main.create_app()) as client:
                client.put("/v1/posts/1", headers=HEADERS, json=POST)
                names = []
                for message in script:
                    response = client.post("/v1/chat", headers=HEADERS,
                                           json={"userId": 1, "sessionId": "s", "message": message})
                    first = response.text.strip().split("\n\n")[0]
                    data = json.loads(first.splitlines()[1].removeprefix("data: "))
                    names.append([item["name"] for item in data])
        self.assertEqual(names, [["category", "price", "ramGb", "chipTier"], ["category", "price"], []])
        # the model was shown what the session had so far
        self.assertEqual(seen, [[], ["category", "price", "ramGb", "chipTier"], ["category", "price"]])


class ChangeOfMindRuleTest(unittest.TestCase):
    def test_the_parser_alone_also_takes_back_everything_on_a_change_of_mind(self):
        from search.constraints import removed_constraints
        for message in ("tôi đổi ý rồi, muốn tìm máy có màn hình đẹp", "bỏ hết tiêu chí đi", "I change my mind"):
            self.assertEqual(removed_constraints(message), frozenset({"*"}), message)
        self.assertEqual(removed_constraints("iphone 13 màu tím"), frozenset())
