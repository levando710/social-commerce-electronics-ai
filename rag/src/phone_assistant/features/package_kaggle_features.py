"""Bundle code, pinned-encoder manifest and one split for building its features in a Kaggle notebook.

Writes a zip (to upload as a private Kaggle dataset) and a notebook (to import).  Only Python sources, two layout files,
the encoder manifest and the split artifacts listed in its manifest are included; no keys or local settings.
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path
import zipfile

from phone_assistant.common.project_layout import PROJECT_ROOT
from phone_assistant.recommendation.recsys_data import ROOT, sha256

SPLIT = ROOT / "data/external/benchmarks/product_groups_v1"
ENCODERS = ROOT / "artifacts/runtime/catalog/dense_index/manifest.json"
OUTPUT = PROJECT_ROOT / ".cache/kaggle"

SETUP = """import glob, os, shutil
found = glob.glob('/kaggle/input/**/config/layout.json', recursive=True)
assert found, 'Add the uploaded dataset to this notebook (Add Input).'
source = os.path.dirname(os.path.dirname(found[0]))
shutil.copytree(source, '/kaggle/temp/project', dirs_exist_ok=True)
import torch, sentence_transformers
assert torch.cuda.is_available(), 'No GPU: set Accelerator to GPU in the notebook settings, then run again.'
assert int(sentence_transformers.__version__.split('.')[0]) >= 3, 'sentence-transformers is too old: pip install -U it'
print('GPU:', torch.cuda.get_device_name(0), '| sentence-transformers', sentence_transformers.__version__)"""

# subprocess with check=True: a failed build must stop "Run All" (a ``!`` command would not).
BUILD = """import subprocess, sys
subprocess.run([sys.executable, '-u', 'rag/src/run.py', 'build_group_features', '--device', 'cuda', '--allow-download',
                '--split', 'rag/data/external/benchmarks/{split}',
                '--work', '/kaggle/working/work', '--output', '/kaggle/working/group_features'],
               cwd='/kaggle/temp/project', check=True)"""

CHECK = """import hashlib, json, shutil
manifest = json.load(open('/kaggle/working/group_features/manifest.json'))
split = open('/kaggle/temp/project/rag/data/external/benchmarks/{split}/manifest.json', 'rb').read()
assert manifest['split_manifest_sha256'] == hashlib.sha256(split).hexdigest(), 'Features belong to another split.'
print(json.dumps({{k: manifest[k] for k in ('items', 'items_with_images', 'device', 'packages')}}, indent=2))
shutil.rmtree('/kaggle/working/work')"""


def bundle_files(split, encoders=ENCODERS, project=PROJECT_ROOT):
    """archive name -> path"""
    manifest = json.loads((split / "manifest.json").read_text(encoding="utf-8"))
    for name, digest in manifest["artifacts_sha256"].items():
        if sha256(split / name) != digest:
            raise ValueError(f"Split artifact changed: {name}")
    paths = sorted((project / "rag/src").rglob("*.py"))
    paths += [project / "config/layout.json", project / "config/python_modules.json", encoders, split / "manifest.json"]
    paths += [split / name for name in manifest["artifacts_sha256"]]
    return {path.relative_to(project).as_posix(): path for path in paths}


def notebook(split_name):
    cells = [SETUP, BUILD.format(split=split_name), CHECK.format(split=split_name)]
    return {"nbformat": 4, "nbformat_minor": 5,
            "metadata": {"kernelspec": {"name": "python3", "display_name": "Python 3", "language": "python"}},
            "cells": [{"cell_type": "code", "id": f"cell{number}", "metadata": {}, "execution_count": None,
                       "outputs": [], "source": source} for number, source in enumerate(cells, 1)]}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--split", type=Path, default=SPLIT)
    parser.add_argument("--output", type=Path, default=OUTPUT)
    args = parser.parse_args()
    files = bundle_files(args.split.resolve())
    args.output.mkdir(parents=True, exist_ok=True)
    archive = args.output / f"{args.split.name}_bundle.zip"
    with zipfile.ZipFile(archive, "w", zipfile.ZIP_DEFLATED) as target:
        for name, path in files.items():
            target.write(path, name)
    book = args.output / "build_group_features.ipynb"
    book.write_text(json.dumps(notebook(args.split.name), indent=1), encoding="utf-8")
    print(json.dumps({"upload_as_dataset": str(archive), "megabytes": round(archive.stat().st_size / 1e6),
                      "files": len(files), "import_as_notebook": str(book)}, indent=2))


if __name__ == "__main__":
    main()
