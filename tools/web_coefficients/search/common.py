import hashlib
import json
import os
import sys
import tempfile
from pathlib import Path


ROOT = Path(__file__).resolve().parents[3]
WEB = ROOT / "webapp/ai-service"
PROTOCOL_PATH = ROOT / "config/experiments/web_coefficients_v1.json"
BENCHMARKS = ROOT / "rag/data/external/benchmarks"
GROUP_SEARCH = BENCHMARKS / "group_search_v1"
DATA = ROOT / "rag/data/external/web_coefficients_v1"
OUTPUT = ROOT / "rag/artifacts/evaluation/web_coefficients_v1/search"
SEED = 20261211
LANGUAGES = ("vi", "en")
PARTS = ("validation", "test")
EXPECTED_QUERIES = {"validation": 300, "test": 780}
TOP_K = 10
HASH_BLOCK_BYTES = 1024 * 1024

sys.path.insert(0, str(WEB))


def read_json(path):
    return json.loads(path.read_text(encoding="utf-8"))


def read_rows(path):
    with path.open(encoding="utf-8") as stream:
        for line in stream:
            if line.strip():
                yield json.loads(line)


def write_atomic(path, write):
    path.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.NamedTemporaryFile(dir=path.parent, delete=False) as handle:
        temporary = Path(handle.name)
        try:
            write(handle)
        except BaseException:
            handle.close()
            temporary.unlink(missing_ok=True)
            raise
    try:
        os.replace(temporary, path)
    finally:
        temporary.unlink(missing_ok=True)


def write_text(path, value):
    write_atomic(path, lambda handle: handle.write(value.encode("utf-8")))


def write_json(path, value):
    write_text(path, json.dumps(value, ensure_ascii=False, indent=2, allow_nan=False) + "\n")


def write_rows(path, rows):
    def write(handle):
        for row in rows:
            line = json.dumps(row, ensure_ascii=False, allow_nan=False) + "\n"
            handle.write(line.encode("utf-8"))

    write_atomic(path, write)


def digest(path):
    checksum = hashlib.sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(HASH_BLOCK_BYTES), b""):
            checksum.update(chunk)
    return checksum.hexdigest()
