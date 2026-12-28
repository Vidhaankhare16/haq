"""Builds the Kaggle worker notebook and the job queue it reads.

    python scripts/make_live.py notebook
    python scripts/make_live.py queue NAME=SPLIT[+SPLIT][:nf4] ...     # e.g. dev2=dev+realdev
The worker checks the private queue dataset, runs new job lists in order and uploads replies to a private output dataset.
"""
import json
import shutil
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path[:0] = [str(ROOT), str(ROOT / "scripts")]
from kaggle_go import jobs_for, kaggle, user

ME = user()
WORK = ROOT / "work" / "kaggle"
CELL = (ROOT / "kaggle" / "live" / "worker.py").read_text(encoding="utf-8").replace("OWNER", ME)


def notebook() -> None:
    out = WORK / "live"
    nb = {"cells": [{"cell_type": "code", "execution_count": None, "metadata": {}, "outputs": [], "source": CELL.splitlines(True)}],
          "metadata": {"kernelspec": {"display_name": "Python 3", "language": "python", "name": "python3"}, "language_info": {"name": "python"}}, "nbformat": 4, "nbformat_minor": 5}
    (out / "haq-live.ipynb").write_text(json.dumps(nb), encoding="utf-8")
    meta = {"id": f"{ME}/haq-live2", "title": "haq-live2", "code_file": "haq-live.ipynb", "language": "python", "kernel_type": "notebook", "is_private": True, "enable_gpu": True,
            "enable_internet": True, "machine_shape": "NvidiaTeslaT4", "dataset_sources": [f"{ME}/haq-queue"]}
    (out / "kernel-metadata.json").write_text(json.dumps(meta))
    print(kaggle("kernels", "push", "-p", str(out), "--no-run"))


def queue(specs: list[str]) -> None:
    out = WORK / "queue"
    (out / "dataset-metadata.json").write_text(json.dumps({"title": "haq-queue", "id": f"{ME}/haq-queue", "licenses": [{"name": "CC-BY-4.0"}]}))
    for spec in specs:
        name, rest = spec.split("=")
        splits, _, quant = rest.partition(":")
        jobs = []
        for s in splits.split("+"):
            j, images = jobs_for(s)
            jobs += j
            for i in images:
                shutil.copy(i, out / "images" / i.name)
        n = len(list(out.glob("jobs-*.json")))
        (out / f"jobs-{n:02d}-{name}.json").write_text(json.dumps({"name": name, "quant": quant or "fp16", "jobs": jobs}, ensure_ascii=False), encoding="utf-8")
        print(name, len(jobs), "jobs")
    exists = subprocess.run([str(ROOT / ".venv/Scripts/kaggle.exe"), "datasets", "status", f"{ME}/haq-queue"], capture_output=True, text=True).stdout
    print(kaggle("datasets", "version", "-r", "zip", "-p", str(out), "-m", " ".join(specs)) if "ready" in exists.lower() else kaggle("datasets", "create", "-r", "zip", "-p", str(out)))


if __name__ == "__main__":
    notebook() if sys.argv[1] == "notebook" else queue(sys.argv[2:])
