"""Runs a list of Patram jobs on Kaggle (GPU T4 x2) and saves every raw reply with its time.

Input: an attached dataset holding jobs*.json ({"settings": {...}, "jobs": [{"id", "image", "prompt", "max_tokens"}]}) and images.
Output: replies.jsonl and run.json in /kaggle/working. Scoring happens elsewhere, from the saved replies.
"""
import glob
import json
import os
import subprocess
import sys
import time

subprocess.run([sys.executable, "-m", "pip", "install", "-q", "transformers==4.57.6", "einops", "accelerate", "bitsandbytes"], check=True)

import torch
import transformers
from PIL import Image
from transformers import AutoModelForImageTextToText, AutoProcessor, BitsAndBytesConfig

START, OUT = time.time(), "/kaggle/working"
LIMIT = 11 * 3600


def find(name):
    hits = sorted(p for p in glob.glob("/kaggle/input/**/" + name, recursive=True))
    if not hits:
        raise SystemExit(f"{name} not found. Attached: {glob.glob('/kaggle/input/*')}")
    return hits[0]


model_dir = os.path.dirname(find("modeling_patram15.py"))
plan = json.load(open(find("jobs.json"), encoding="utf-8"))
images = os.path.dirname(find("jobs.json"))
settings, jobs = plan["settings"], plan["jobs"]
kwargs = {"torch_dtype": torch.float16, "device_map": "auto", "attn_implementation": "sdpa"}
if settings.get("quant") == "nf4":
    kwargs["quantization_config"] = BitsAndBytesConfig(load_in_4bit=True, bnb_4bit_quant_type="nf4", bnb_4bit_compute_dtype=torch.float16)
    kwargs["device_map"] = {"": 0}
processor = AutoProcessor.from_pretrained(model_dir, trust_remote_code=True)
model = AutoModelForImageTextToText.from_pretrained(model_dir, trust_remote_code=True, **kwargs).eval()
gpus = [torch.cuda.get_device_name(i) for i in range(torch.cuda.device_count())]
print("loaded in", round(time.time() - START), "s on", gpus, flush=True)


@torch.inference_mode()
def ask(prompt, image, max_tokens):
    text = processor.tokenizer.apply_chat_template(
        [{"role": "user", "content": [{"type": "image"}, {"type": "text", "text": prompt}]}], tokenize=False, add_generation_prompt=True)
    inputs = processor(text=text, images=[image], return_tensors="pt").to("cuda:0")
    out = model.generate(**inputs, max_new_tokens=max_tokens, do_sample=False, temperature=None)
    new = out[:, inputs["input_ids"].shape[1]:]
    return processor.post_process_image_text_to_text(new)[0].strip(), inputs["input_ids"].shape[1], new.shape[1]


done, last = 0, (None, None)
with open(f"{OUT}/replies.jsonl", "w", encoding="utf-8") as f:
    for job in jobs:
        if time.time() - START > LIMIT:
            break
        if last[0] != job["image"]:
            last = (job["image"], Image.open(os.path.join(images, job["image"])).convert("RGB"))
        t = time.perf_counter()
        try:
            text, n_in, n_out = ask(job["prompt"], last[1], job["max_tokens"])
            row = {"id": job["id"], "text": text, "in": n_in, "out": n_out}
        except torch.cuda.OutOfMemoryError as e:
            torch.cuda.empty_cache()
            row = {"id": job["id"], "text": "", "error": str(e)[:200]}
        row["seconds"] = round(time.perf_counter() - t, 2)
        f.write(json.dumps(row, ensure_ascii=False) + "\n")
        f.flush()
        done += 1
        if done <= 8 or done % 20 == 0:
            print(done, "/", len(jobs), row["id"], row["seconds"], "s |", row["text"][:300].replace("\n", " "), flush=True)
info = {"settings": settings, "gpus": gpus, "jobs": len(jobs), "done": done, "torch": torch.__version__, "transformers": transformers.__version__,
        "peak_gb": [round(torch.cuda.max_memory_allocated(i) / 1e9, 2) for i in range(len(gpus))], "total_seconds": round(time.time() - START)}
json.dump(info, open(f"{OUT}/run.json", "w"), indent=1)
print("FINISHED", info)
