import unittest

import torch

from phone_assistant.features.export_web_graph_mapping import mapping_weights


class ExportWebGraphMappingTests(unittest.TestCase):
    def test_only_items_with_training_interactions_are_fitted(self):
        # content column 0 and the intercept; item vectors are twice column 0 for the warm rows only
        content = torch.tensor([[1.0, 1.0], [2.0, 1.0], [3.0, 1.0], [5.0, 1.0]])
        items = torch.tensor([[2.0], [4.0], [6.0], [-100.0]])
        warm = torch.tensor([True, True, True, False])
        weights = mapping_weights(content, items, warm, 1e-8)
        self.assertEqual(tuple(weights.shape), (2, 1))
        self.assertTrue(torch.allclose(content[3] @ weights, torch.tensor([10.0]), atol=1e-3))


if __name__ == "__main__":
    unittest.main()
