"""Write the Kaggle upload folders for one phase of the product-group study.

Produces a small private code dataset (Python sources, layout files, protocol) and a private GPU notebook that reads
the split from the data dataset and the vectors from the feature notebook's output.  Pushing them is a separate,
manual ``kaggle`` command.  ``--previous`` continues from an earlier notebook's saved runs.
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path
import zipfile

from phone_assistant.common.project_layout import PROJECT_ROOT

OUTPUT = PROJECT_ROOT / ".cache/kaggle/training"
CODE_SLUG = "group-study-code"

SETUP = """import glob, os, shutil, subprocess, sys
def find(pattern):
    found = sorted(glob.glob('/kaggle/input/**/' + pattern, recursive=True))
    assert found, 'Missing input: ' + pattern
    return found[0]
code = find('rag/src/phone_assistant/training/train_group_recsys.py').rsplit('/rag/src/', 1)[0]
config = find('config/experiments/group_study_v1.json').rsplit('/config/', 1)[0]
project = '/kaggle/temp/project'
shutil.copytree(os.path.join(code, 'rag/src'), project + '/rag/src', dirs_exist_ok=True)
shutil.copytree(os.path.join(config, 'config'), project + '/config', dirs_exist_ok=True)
split = os.path.dirname(find('benchmarks/product_groups_v1/manifest.json'))
features = os.path.dirname(find('group_features/manifest.json'))
output = '/kaggle/working/group_study_v1'
previous = sorted(glob.glob('/kaggle/input/**/group_study_v1', recursive=True))
if previous:
    shutil.copytree(previous[0], output, dirs_exist_ok=True)
import torch
assert torch.cuda.is_available(), 'No GPU'
gpus = torch.cuda.device_count()
print('GPUs:', gpus, torch.cuda.get_device_name(0), '| torch', torch.__version__, '| earlier runs:', bool(previous))"""

RUN = """def command(phase, shard):
    return [sys.executable, '-u', 'rag/src/run.py', 'train_group_recsys', '--phase', phase, '--split', split,
            '--features', features, '--output', output, '--device', 'cuda', '--shard', shard,
            '--max-hours', '{max_hours}']

def run(phase, parallel):
    count = gpus if parallel else 1
    processes = [subprocess.Popen(command(phase, f'{{i}}/{{count}}'), cwd=project,
                                  env={{**os.environ, 'CUDA_VISIBLE_DEVICES': str(i)}}) for i in range(count)]
    codes = [process.wait() for process in processes]
    # Reported, not raised: a notebook that ends in an error may lose the runs that did finish.
    print(f'{{phase}} exit codes: {{codes}}', 'OK' if not any(codes) else 'FAILED - read the log above', flush=True)
    assert phase == 'tune' or not any(codes), f'{{phase}} failed'

for phase in {phases}:
    run(phase, parallel=phase in ('tune', 'final'))"""


COLD = """# C3 needs every final run; fit_cold_mapping fails on its own when one is missing.
result = subprocess.run([sys.executable, '-u', 'rag/src/run.py', 'fit_cold_mapping', '--evaluation', output,
                         '--split', split, '--features', features,
                         '--output', '/kaggle/working/group_study_cold_mapping_v1', '--device', 'cuda'], cwd=project)
assert result.returncode == 0, 'cold-start mapping failed'"""


def code_files(project=PROJECT_ROOT):
    paths = sorted((project / "rag/src").rglob("*.py"))
    paths += [project / "config/layout.json", project / "config/python_modules.json",
              project / "config/experiments/group_study_v1.json"]
    return {path.relative_to(project).as_posix(): path for path in paths}


def notebook(phases, max_hours):
    training = [phase for phase in phases if phase != "cold"]
    cells = [SETUP] + ([RUN.format(phases=training, max_hours=max_hours)] if training else [])
    cells += [COLD] if "cold" in phases else []
    return {"nbformat": 4, "nbformat_minor": 5,
            "metadata": {"kernelspec": {"name": "python3", "display_name": "Python 3", "language": "python"}},
            "cells": [{"cell_type": "code", "id": f"cell{number}", "metadata": {}, "execution_count": None,
                       "outputs": [], "source": source} for number, source in enumerate(cells, 1)]}


def kernel_metadata(owner, slug, data_dataset, feature_kernel, previous):
    return {"id": f"{owner}/{slug}", "title": slug, "code_file": "notebook.ipynb", "language": "python",
            "kernel_type": "notebook", "is_private": True, "enable_gpu": True, "enable_tpu": False,
            "enable_internet": False, "dataset_sources": [data_dataset, f"{owner}/{CODE_SLUG}"],
            "kernel_sources": [feature_kernel, *previous], "competition_sources": [], "model_sources": []}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--owner", required=True, help="Kaggle user name")
    parser.add_argument("--data-dataset", required=True, help="owner/slug of the dataset holding the split")
    parser.add_argument("--feature-kernel", required=True, help="owner/slug of the notebook that built the vectors")
    parser.add_argument("--slug", required=True, help="slug of the training notebook")
    parser.add_argument("--phases", nargs="+", choices=("smoke", "tune", "reference", "final", "cold"), required=True,
                        help="cold fits the C3 mapping on the final runs of --previous")
    parser.add_argument("--previous", nargs="*", default=[], help="owner/slug of notebooks with earlier runs")
    parser.add_argument("--max-hours", type=float, default=10.5)
    parser.add_argument("--output", type=Path, default=OUTPUT)
    args = parser.parse_args()
    code = args.output / "code"
    code.mkdir(parents=True, exist_ok=True)
    with zipfile.ZipFile(code / "code.zip", "w", zipfile.ZIP_DEFLATED) as archive:
        for name, path in code_files().items():
            archive.write(path, name)
    (code / "dataset-metadata.json").write_text(json.dumps(
        {"title": CODE_SLUG, "id": f"{args.owner}/{CODE_SLUG}", "licenses": [{"name": "other"}]}, indent=1), encoding="utf-8")
    kernel = args.output / args.slug
    kernel.mkdir(parents=True, exist_ok=True)
    (kernel / "notebook.ipynb").write_text(json.dumps(notebook(args.phases, args.max_hours), indent=1), encoding="utf-8")
    (kernel / "kernel-metadata.json").write_text(json.dumps(kernel_metadata(
        args.owner, args.slug, args.data_dataset, args.feature_kernel, args.previous), indent=1), encoding="utf-8")
    print(json.dumps({"code_dataset": str(code), "kernel": str(kernel)}, indent=2))


if __name__ == "__main__":
    main()
