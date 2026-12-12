from collections import Counter

from listing.listing_warnings import listing_warnings
from search.constraints import SATISFIED, STATE_ORDER, check_constraint
from search.retrieval import Retriever, VectorRetriever
from settings import RankingConfig
from store import newest_first


def rank_posts(
    posts: dict[int, dict],
    retriever: Retriever,
    query: str,
    constraints: list[dict],
    limit: int,
    config: RankingConfig,
    vector_channels: dict[str, VectorRetriever] | None = None,
) -> list[dict]:
    channels = {"bm25": retriever, **(vector_channels or {})}
    # "photo" is the picture the shopper sent: it is its own channel, next to the words-to-image one ("image").
    ranks = {name: {} for name in ("bm25", "text", "image", *(("photo",) if "photo" in channels else ()))}
    active_channels = {name: channel for name, channel in channels.items() if config.weights[name] > 0}
    rrf = Counter()
    for name, channel in active_channels.items():
        for rank, (post_id, _) in enumerate(channel.search(query, config.channel_depth), start=1):
            ranks[name][post_id] = rank
            rrf[post_id] += config.weights[name] / (config.k0 + rank)
    # Normalize by the score of a post ranked first in every active channel, as in both retrieval studies.
    top = sum(config.weights[name] for name in active_channels) / (config.k0 + 1)
    # The photo that matched the shopper's picture is the one worth showing; otherwise the one that matched the words.
    image_channels = [active_channels[name] for name in ("photo", "image") if name in active_channels]
    results = []
    for post_id in newest_first(posts):
        checks = [check_constraint(posts[post_id], constraint) for constraint in constraints]
        # The category says what is being shopped for, so it is a hard condition; every other constraint is soft.
        if any(check["name"] == "category" and check["state"] != SATISFIED for check in checks):
            continue
        counts = Counter(check["state"] for check in checks)
        satisfied, unknown, violated = (counts[state] for state in STATE_ORDER)
        relevance = rrf.get(post_id, 0.0) / top if top else 0.0
        score = relevance + config.a * satisfied - config.b * unknown - config.c * violated
        # With nothing to check, no state is claimed: "satisfied" would read as verified when nothing was asked.
        state = max((check["state"] for check in checks), key=STATE_ORDER.index, default=None)
        results.append({"postId": post_id, "score": score, "state": state, "checks": checks})
    results.sort(key=lambda result: result["score"], reverse=True)
    results = results[:limit]
    for result in results:
        post_id = result["postId"]
        source = next((channel.best_sources[post_id] for channel in image_channels
                       if post_id in channel.best_sources), None)
        result["channels"] = {name: channel_ranks.get(post_id) for name, channel_ranks in ranks.items()}
        result["citedImage"] = {"url": source} if source else None
        result["warnings"] = listing_warnings(posts[post_id])
    return results
