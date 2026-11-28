import unittest

from phone_assistant.data.preparation.prepare_search_catalog import attributes_of, build


def product(item, title="Item", details=None, features=(), image="https://example.test/a.jpg"):
    return {"parent_asin": item, "title": title, "store": "Acme Inc", "features": list(features), "description": [],
            "details": details or {}, "price": None, "images": [{"variant": "MAIN", "large": image}]}


class AttributeTests(unittest.TestCase):
    def test_fields_that_disagree_are_unknown(self):
        found = attributes_of(product("a", details={"Ram Memory Installed Size": "8 GB", "RAM": "16 GB DDR4",
                                                    "Hard Disk Size": "1 TB", "Hard Drive": "1 TB HDD",
                                                    "Color": "Black Silver", "Brand": "Dell Computers"}), "laptop")
        self.assertNotIn("ram_gb", found)
        self.assertNotIn("color", found)
        self.assertEqual((found["storage_gb"], found["brand"]), (1024, "dell"))

    def test_noise_cancelling_is_only_ever_stated(self):
        def stated(*features):
            return attributes_of(product("a", features=features), "headphones").get("noise_cancelling")

        self.assertTrue(stated("Active Noise Cancelling technology"))
        self.assertIsNone(stated("Noise cancelling microphone for clear calls"))
        self.assertIsNone(stated("This model has no noise cancellation"))
        self.assertIsNone(stated("Great sound"))

    def test_connectivity_keeps_both_ways_of_connecting(self):
        found = attributes_of(product("a", details={"Connectivity Technology": "Wired, Bluetooth 5.0",
                                                    "Form Factor": "In Ear"}), "headphones")
        self.assertEqual((found["connectivity"], found["form_factor"]), (["wireless", "wired"], "in-ear"))


class FamilyTests(unittest.TestCase):
    def test_equal_title_or_image_joins_a_family_transitively(self):
        products = [product("a", "Phone X", image="https://example.test/1.jpg"),
                    product("b", "phone  x", image="https://example.test/2.jpg"),
                    product("c", "Other", image="https://example.test/2.jpg"),
                    product("d", "Else", image="https://example.test/3.jpg"),
                    product("z", "Not in a group", image="https://example.test/1.jpg")]
        records = build(products, {item: "phone" for item in "abcd"})
        family = {record["item_id"]: record["family"] for record in records}
        self.assertEqual((family["a"], family["b"], family["c"], family["d"]), ("a", "a", "a", "d"))
        self.assertNotIn("z", family)


if __name__ == "__main__":
    unittest.main()
