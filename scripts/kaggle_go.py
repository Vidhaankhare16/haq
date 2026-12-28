"""Sends work to Kaggle and brings it back.

    python scripts/kaggle_go.py model                 # create the notebook that stores the weights (then add HF_TOKEN in its editor)
    python scripts/kaggle_go.py send NAME SPLIT...    # build jobs for these splits and run them, e.g. send dev1 dev
    python scripts/kaggle_go.py status NAME
    python scripts/kaggle_go.py fetch NAME            # replies go to results/NAME
"""
import argparse
import hashlib
import json
import shutil
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from haq.reader import RECORD, SIGNATURES, TITLE_BASELINE, TITLE_FIRST, TITLE_SECOND

EXE = Path(sys.executable).with_name("kaggle.exe" if sys.platform == "win32" else "kaggle")


def kaggle(*args: str, check: bool = True) -> str:
    r = subprocess.run([str(EXE), *args], capture_output=True, text=True, encoding="utf-8", errors="replace")
    if check and r.returncode:
        raise SystemExit(f"kaggle {' '.join(args)} failed:\n{r.stdout}{r.stderr}")
    return (r.stdout + r.stderr).strip()


def user() -> str:
    for line in kaggle("config", "view").splitlines():
        if "username" in line:
            return line.split(":", 1)[1].strip()
    raise SystemExit("Log in first: kaggle auth login")


def key(image: str, prompt: str) -> str:
    return f"{image}|{hashlib.sha1(prompt.encode()).hexdigest()[:10]}"


def jobs_for(split: str) -> tuple[list[dict], list[Path]]:
    folder = ROOT / "data" / split
    jobs, images = [], []

    def add(image: Path, prompt: str, n: int) -> None:
        jobs.append({"id": key(image.name, prompt), "image": image.name, "prompt": prompt, "max_tokens": n})

    if split == "torque":
        for t in json.loads((folder / "subset.json").read_text(encoding="utf-8")):
            images.append(folder / t["image"])
            for p in t["prompts"]:
                add(images[-1], p, 80)
        return jobs, images
    for c in json.loads((folder / "cases.json").read_text(encoding="utf-8")):
        title, record = folder / f"{c['id']}-title.jpg", folder / f"{c['id']}-record.jpg"
        if not title.exists():
            print("no photo for", c["id"])
            continue
        images += [title, record]
        add(title, TITLE_BASELINE, 700)
        add(title, TITLE_FIRST, 700)
        for p in TITLE_SECOND.values():
            add(title, p, 160)
        add(title, SIGNATURES, 80)
        add(record, RECORD, 400)
    return jobs, images


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("what", choices=["model", "send", "status", "fetch"])
    ap.add_argument("name", nargs="?")
    ap.add_argument("splits", nargs="*")
    ap.add_argument("--quant", choices=["nf4"])
    a = ap.parse_args()
    me = user()
    work = ROOT / "work" / "kaggle"
    if a.what == "model":
        meta = {"id": f"{me}/haq-model", "title": "haq-model", "code_file": "haq-model.ipynb", "language": "python", "kernel_type": "notebook",
                "is_private": True, "enable_gpu": False, "enable_internet": True}
        shutil.copytree(ROOT / "kaggle" / "model", work / "model", dirs_exist_ok=True)
        (work / "model" / "kernel-metadata.json").write_text(json.dumps(meta))
        print(kaggle("kernels", "push", "-p", str(work / "model"), "--no-run"))
    elif a.what == "send":
        jobs, images = [], []
        for s in a.splits:
            j, i = jobs_for(s)
            jobs, images = jobs + j, images + i
        data, run = work / f"{a.name}-data", work / f"{a.name}-run"
        for d in (data, run):
            shutil.rmtree(d, ignore_errors=True)
            d.mkdir(parents=True)
        for i in images:
            shutil.copy(i, data / i.name)
        (data / "jobs.json").write_text(json.dumps({"settings": {"name": a.name, "splits": a.splits, "quant": a.quant or "fp16"}, "jobs": jobs}, ensure_ascii=False), encoding="utf-8")
        ref = f"{me}/haq-{a.name}-data"
        (data / "dataset-metadata.json").write_text(json.dumps({"title": f"haq-{a.name}-data", "id": ref, "licenses": [{"name": "CC-BY-4.0"}]}))
        print(kaggle("datasets", "create", "-p", str(data)))
        shutil.copy(ROOT / "kaggle" / "run" / "run_jobs.py", run / "run_jobs.py")
        meta = {"id": f"{me}/haq-{a.name}", "title": f"haq-{a.name}", "code_file": "run_jobs.py", "language": "python", "kernel_type": "script", "is_private": True,
                "enable_gpu": True, "enable_internet": True, "machine_shape": "NvidiaTeslaT4", "dataset_sources": [ref], "kernel_sources": [f"{me}/haq-model"]}
        (run / "kernel-metadata.json").write_text(json.dumps(meta))
        print(len(jobs), "jobs,", len(images), "images. When the dataset is ready, run:")
        print(f"  {EXE} kernels push -p \"{run}\"")
    elif a.what == "status":
        print(kaggle("kernels", "status", f"{me}/haq-{a.name}", check=False))
    else:
        out = ROOT / "results" / a.name
        out.mkdir(parents=True, exist_ok=True)
        print(kaggle("kernels", "output", f"{me}/haq-{a.name}", "-p", str(out)))


if __name__ == "__main__":
    main()
