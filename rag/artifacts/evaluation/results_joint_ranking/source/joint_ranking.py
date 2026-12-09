"""Shared graph ranking objectives with metadata reconstruction supervision.

No conversational labels are invented: this is a catalog-alignment proxy,
not evidence of trained conversational recommendation or LLM fine-tuning.
"""
import torch
from torch import nn
from torch.nn import functional as F

from recsys_models import TypedGraphGCL


class JointGraphRanker(nn.Module):
    def __init__(self, data, features, dim=32, retrieval_weight=.1, alignment_weight=.02):
        super().__init__()
        self.core = TypedGraphGCL(data, features, dim=dim)
        state = torch.get_rng_state()
        self.query_projection = nn.Linear(features['text'].shape[1], dim)
        torch.set_rng_state(state)  # paired graph augmentation seeds across ablations
        self.register_buffer('metadata', torch.tensor(features['text'], dtype=torch.float32))
        self.retrieval_weight, self.alignment_weight = retrieval_weight, alignment_weight

    def loss(self, users, positives, negatives):
        result = self.core.loss(users, positives, negatives)
        user_vectors, items = self.core.forward()
        # Positive catalog metadata is available ONLY for train interactions.
        query = F.normalize(self.query_projection(self.metadata[positives]),dim=-1)
        item_vectors = F.normalize(items,dim=-1)
        retrieval_logits = query @ item_vectors.T / .2
        preference_logits = F.normalize(user_vectors[users],dim=-1) @ item_vectors.T / .2
        retrieval = F.cross_entropy(retrieval_logits,positives)
        p, q = retrieval_logits.softmax(-1), preference_logits.softmax(-1)
        mixture = (p + q) / 2
        alignment = .5 * ((p * (p.clamp_min(1e-12).log()-mixture.clamp_min(1e-12).log())).sum(-1).mean()
                         + (q * (q.clamp_min(1e-12).log()-mixture.clamp_min(1e-12).log())).sum(-1).mean())
        result['metadata_retrieval'] = retrieval
        result['bidirectional_js'] = alignment
        result['total'] = result['total'] + self.retrieval_weight*retrieval + self.alignment_weight*alignment
        return result

    def export_vectors(self):
        return self.core.export_vectors()
