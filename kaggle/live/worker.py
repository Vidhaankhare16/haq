# Haq worker. Run this one cell and leave the tab open. It loads Patram 1.5, reads new job lists from the private
# dataset OWNER/haq-queue, and saves every raw reply to /kaggle/working and to the private dataset OWNER/haq-out.
import glob, json, os, shutil, subprocess, sys, time
subprocess.run([sys.executable, "-m", "pip", "install", "-q", "transformers==4.57.6", "einops", "accelerate", "bitsandbytes"], check=True)
import kagglehub, torch, transformers
from PIL import Image
from transformers import AutoModelForImageTextToText, AutoProcessor, BitsAndBytesConfig

OUT = "/kaggle/working/replies"
os.makedirs(OUT, exist_ok=True)
START = time.time()
model_dir = "/tmp/patram"


def upload(note):
    try:
        kagglehub.dataset_upload("OWNER/haq-out", OUT, version_notes=note)
        print("uploaded:", note, flush=True)
    except Exception as e:
        print("UPLOAD FAILED, the replies are still in /kaggle/working/replies:", str(e)[:400], flush=True)


# 1. Prove that replies can be sent back before spending time on the model.
open(f"{OUT}/hello.txt", "w").write(time.ctime())
upload("hello")
# 2. Get the weights straight from Hugging Face. Reading them from an attached notebook is very slow.
try:
    from kaggle_secrets import UserSecretsClient
    from huggingface_hub import snapshot_download
    snapshot_download("bharatgenai/Patram1.5-7B", revision="02bef1fe7f87ee19288aacca852a7314567e3d96", local_dir=model_dir,
                      token=UserSecretsClient().get_secret("HF_TOKEN"), ignore_patterns=["assets/*", "examples/*", "vllm_patch/*"])
except Exception as e:
    print("NO HF_TOKEN SECRET? Tick HF_TOKEN under Add-ons > Secrets, then Run All again.", str(e)[:300], flush=True)
    raise
print("weights ready after", round(time.time() - START), "s", flush=True)
processor = AutoProcessor.from_pretrained(model_dir, trust_remote_code=True)
state = {"quant": None, "model": None}


def load(quant):
    if state["quant"] == quant:
        return
    state["model"] = None
    torch.cuda.empty_cache()
    kw = {"torch_dtype": torch.float16, "device_map": "auto", "attn_implementation": "sdpa"}
    if quant == "nf4":
        kw.update(device_map={"": 0}, quantization_config=BitsAndBytesConfig(load_in_4bit=True, bnb_4bit_quant_type="nf4", bnb_4bit_compute_dtype=torch.float16, llm_int8_skip_modules=["vision_tower", "adapter", "lm_head"]))
    state.update(quant=quant, model=AutoModelForImageTextToText.from_pretrained(model_dir, trust_remote_code=True, **kw).eval())
    print("Patram loaded:", quant, "on", [torch.cuda.get_device_name(i) for i in range(torch.cuda.device_count())], flush=True)


@torch.inference_mode()
def ask(prompt, image, n):
    text = processor.tokenizer.apply_chat_template([{"role": "user", "content": [{"type": "image"}, {"type": "text", "text": prompt}]}], tokenize=False, add_generation_prompt=True)
    x = processor(text=text, images=[image], return_tensors="pt").to("cuda:0")
    y = state["model"].generate(**x, max_new_tokens=n, do_sample=False, temperature=None)[:, x["input_ids"].shape[1]:]
    return processor.post_process_image_text_to_text(y)[0].strip(), x["input_ids"].shape[1], y.shape[1]


def newest():
    try:
        return kagglehub.dataset_download("OWNER/haq-queue", force_download=True)
    except Exception as e:
        print("queue check failed:", str(e)[:200], flush=True)
        hits = glob.glob("/kaggle/input/**/jobs-*.json", recursive=True)
        return os.path.dirname(hits[0]) if hits else "/none"


def find(folder, name):
    hits = [p for p in (f"{folder}/images/{name}", f"{folder}/{name}") if os.path.exists(p)] or glob.glob(f"{folder}/**/{name}", recursive=True)
    if not hits:                                        # images arrived still zipped
        for z in glob.glob(f"{folder}/**/images.zip", recursive=True):
            shutil.unpack_archive(z, "/tmp/images")
        hits = glob.glob(f"/tmp/images/**/{name}", recursive=True)
    return hits[0]


finished = set()
while time.time() - START < 8 * 3600:
    folder = newest()
    lists = [p for p in sorted(glob.glob(folder + "/jobs-*.json")) if os.path.basename(p) not in finished]
    for path in lists:
        plan = json.load(open(path, encoding="utf-8"))
        load(plan["quant"])
        for i in range(torch.cuda.device_count()):
            torch.cuda.reset_peak_memory_stats(i)
        began = sent = time.time()
        opened = (None, None)
        with open(f"{OUT}/{plan['name']}.jsonl", "w", encoding="utf-8") as f:
            for k, job in enumerate(plan["jobs"], 1):
                if opened[0] != job["image"]:
                    opened = (job["image"], Image.open(find(folder, job["image"])).convert("RGB"))
                t = time.perf_counter()
                try:
                    text, a, b = ask(job["prompt"], opened[1], job["max_tokens"])
                    row = {"id": job["id"], "text": text, "in": a, "out": b}
                except torch.cuda.OutOfMemoryError as e:
                    torch.cuda.empty_cache()
                    row = {"id": job["id"], "text": "", "error": str(e)[:200]}
                row["seconds"] = round(time.perf_counter() - t, 2)
                f.write(json.dumps(row, ensure_ascii=False) + "\n")
                f.flush()
                if k <= 5 or k % 25 == 0:
                    print(plan["name"], k, "/", len(plan["jobs"]), row["seconds"], "s |", row["text"][:120].replace("\n", " "), flush=True)
                if time.time() - sent > 150:
                    upload(f"{plan['name']} {k}/{len(plan['jobs'])}")
                    sent = time.time()
        json.dump({"name": plan["name"], "quant": plan["quant"], "jobs": len(plan["jobs"]), "total_seconds": round(time.time() - began), "gpus": [torch.cuda.get_device_name(i) for i in range(torch.cuda.device_count())],
                   "peak_gb": [round(torch.cuda.max_memory_allocated(i) / 1e9, 2) for i in range(torch.cuda.device_count())], "torch": torch.__version__, "transformers": transformers.__version__},
                  open(f"{OUT}/{plan['name']}.run.json", "w"), indent=1)
        finished.add(os.path.basename(path))
        upload(plan["name"] + " finished")
        print("DONE", plan["name"], flush=True)
    if not lists:
        print(time.strftime("%H:%M"), "waiting for more work", flush=True)
        time.sleep(45)
