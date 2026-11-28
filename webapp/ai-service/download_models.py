import json
from pathlib import Path

from huggingface_hub import snapshot_download


# Keep safetensors and tokenizer files; skip other runtimes and the duplicate .bin weights. Loading must pass the same
# list, otherwise the offline cache counts as incomplete.
IGNORE_PATTERNS = ["onnx/*", "openvino/*", "*pytorch_model.bin", "*.h5", "*.ot", "*.msgpack", "*.md"]


def main():
    path = Path(__file__).parent / "config" / "encoders.json"
    for model in json.loads(path.read_text(encoding="utf-8"))["models"].values():
        snapshot_download(model["name"], revision=model["revision"], ignore_patterns=IGNORE_PATTERNS)


if __name__ == "__main__":
    main()
