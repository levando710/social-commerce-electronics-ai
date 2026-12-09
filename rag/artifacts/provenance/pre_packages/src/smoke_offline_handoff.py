"""Real local HTTP smoke against frozen data; GET only, no human labels written."""
import argparse
from http.server import ThreadingHTTPServer
import json
import platform
from pathlib import Path
import threading
from urllib.request import urlopen

from chat_app import ChatServer
from handset_reviews import ReviewEvidence
from handset_serving import HandsetRuntime
from offline_doctor import audit
from recsys_data import ROOT, read_jsonl, sha256
from review_app import ReviewHandler, ReviewStore, SCHEMAS


def probe(handler, callback):
    server = ThreadingHTTPServer(("127.0.0.1", 0), handler)
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    try:
        return callback(f"http://127.0.0.1:{server.server_port}")
    finally:
        server.shutdown(); server.server_close(); thread.join()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, default=ROOT / 'artifacts/evaluation/results_offline_handoff_v1')
    args = parser.parse_args()
    path = args.output / "audit.json"
    if path.exists():
        raise FileExistsError("Retain previous smoke; use a new output")
    store = ReviewStore()
    before = {kind: store.read(kind)[3] for kind in SCHEMAS}
    handler = type("ReadOnlyReviewSmoke", (ReviewHandler,), {"store": store, "documents": {}, "log_message": lambda *args: None})
    def review_probe(base):
        with urlopen(base, timeout=10) as response:
            assert "Đánh giá" in response.read().decode("utf-8")
        for kind in SCHEMAS:
            with urlopen(base + "/api/task?kind=" + kind + "&index=0", timeout=10) as response:
                assert json.load(response)["kind"] == kind
    probe(handler, review_probe)
    assert before == {kind: store.read(kind)[3] for kind in SCHEMAS}
    reviews = ReviewEvidence()
    runtime = HandsetRuntime()
    by_id = {d["doc_id"]: d for d in read_jsonl(runtime.corpus)}
    handler = type("ReadOnlyChatSmoke", (ChatServer,), {"by_id": by_id, "review_evidence": reviews, "interaction_store": None})
    def chat_probe(base):
        item = next(iter(reviews.documents.values()))["item_id"]
        with urlopen(base + "/api/reviews?item_id=" + item, timeout=10) as response:
            evidence = json.load(response)
        assert evidence["reviews"] and all(r["item_id"] == item and not r["hardware_verified"] for r in evidence["reviews"])
    probe(handler, chat_probe)
    result = audit()
    result.update({"review_ui_http_read_only": True, "human_files_unchanged": True, "chat_review_http": True,
        "host": {"os": platform.platform(), "python": platform.python_version(), "processor": platform.processor()},
        "source_sha256": {name: sha256(ROOT / 'src' / name) for name in
            ("review_app.py", "handset_reviews.py", "chat_app.py", "offline_doctor.py", "benchmark_handset_latency.py", "audit_rule_joint.py", "smoke_offline_handoff.py")}})
    args.output.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(result, indent=2, ensure_ascii=False), encoding="utf-8")
    print(json.dumps({"all_passed": True, "model_runs": result["model_runs_hash_checked"], "real_labels_unchanged": True, "output": str(path)}))


if __name__ == "__main__":
    main()
