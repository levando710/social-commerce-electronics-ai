"""Proposal C5: learn, per product group, how much the text node and the image node feed each item.

The gates multiply the projected content vectors before graph propagation.  A gate of 1 reproduces
``graph_multimodal``, so the learned values show directly in which group a modality was turned up or down.
"""
from __future__ import annotations

import numpy as np
import torch
from torch import nn

from phone_assistant.recommendation.recsys_models import TypedGraphGCL, make_model, propagate

GATE_GROUPS = ("phone", "laptop", "headphones", "other")
GATED_METHOD = "graph_gated"
# Control: one text gate and one image gate shared by all items, on the same graph.
SHARED_METHOD = "graph_shared_gate"


class GatedTypedGraph(TypedGraphGCL):
    def __init__(self, data, features, item_groups, *, gate_groups=GATE_GROUPS, **kwargs):
        super().__init__(data, features, **kwargs)
        codes = torch.tensor([gate_groups.index(item_groups.get(item, "other")) if len(gate_groups) > 1 else 0
                              for item in data.item_ids])
        self.register_buffer("item_group", codes)
        self.register_buffer("image_group", codes[torch.as_tensor(np.flatnonzero(features["image_mask"]))])
        self.gate_logits = nn.Parameter(torch.zeros(len(gate_groups), 2))  # columns: text, image

    def gates(self):
        return 2 * torch.sigmoid(self.gate_logits)  # in (0, 2), starting at 1

    def forward(self, augment=False):
        if augment or self.attribute_embedding is None and "spec_attribute" in self.schema["nodes"]:
            raise ValueError("The gated graph is trained without contrastive views")
        gates = self.gates()
        states = [self.user_embedding.weight, self.item_embedding.weight,
                  self.text_projection(self.text) * gates[self.item_group, 0:1],
                  self.image_projection(self.image) * gates[self.image_group, 1:2],
                  self.spec_embedding.weight]
        if self.attribute_embedding is not None:
            states.extend((self.attribute_embedding.weight, self.group_embedding.weight))
        result = propagate(torch.cat(states), self.adjacency, self.layers)
        return result[:self.n_users], result[self.n_users:self.n_users + self.n_items]


def make_group_model(method, data, features, item_groups, *, dim, layers, reg, ssl_weight):
    if method in (GATED_METHOD, SHARED_METHOD):
        return GatedTypedGraph(data, features, item_groups, dim=dim, layers=layers, reg=reg, ssl_weight=0.0,
                               gate_groups=GATE_GROUPS if method == GATED_METHOD else ("all",))
    return make_model(method, data, features, dim=dim, layers=layers, reg=reg, ssl_weight=ssl_weight)
