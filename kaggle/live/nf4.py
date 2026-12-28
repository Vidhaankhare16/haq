# Haq: 4-bit test of Patram 1.5. One copy per GPU. Results are saved every 2 minutes.
import glob, json, os, shutil, subprocess, sys, time
subprocess.run([sys.executable, "-m", "pip", "install", "-q", "transformers==4.57.6", "einops", "accelerate", "bitsandbytes"], check=True)
import kagglehub
T0, M, OUT = time.time(), "/tmp/patram", "/kaggle/working/nf4"
os.makedirs(OUT, exist_ok=True)
Q = kagglehub.dataset_download("OWNER/haq-queue", force_download=True)
for z in glob.glob(Q + "/**/images.zip", recursive=True):
    shutil.unpack_archive(z, "/tmp/images")
plan = json.load(open(glob.glob(Q + "/**/jobs-05-nf4dev.json", recursive=True)[0], encoding="utf-8"))
jobs = [j for j in plan["jobs"] if not j["prompt"].startswith("Extract these fields from the form")]
where = {os.path.basename(p): p for p in glob.glob(Q + "/**/*.jpg", recursive=True) + glob.glob("/tmp/images/**/*.jpg", recursive=True)}
for j in jobs:
    j["path"] = where[j["image"]]
print(len(jobs), "questions ready", flush=True)
from kaggle_secrets import UserSecretsClient
from huggingface_hub import snapshot_download
snapshot_download("bharatgenai/Patram1.5-7B", revision="02bef1fe7f87ee19288aacca852a7314567e3d96", local_dir=M,
                  token=UserSecretsClient().get_secret("HF_TOKEN"), ignore_patterns=["assets/*", "examples/*", "vllm_patch/*"], max_workers=8)
print("weights ready after", round(time.time() - T0), "s", flush=True)
files = list(dict.fromkeys(j["image"].rsplit("-", 1)[0] for j in jobs))
for g in (0, 1):
    json.dump([j for j in jobs if files.index(j["image"].rsplit("-", 1)[0]) % 2 == g], open(f"/tmp/part{g}.json", "w"))
open("/tmp/run.py", "w").write('''
import json, sys, time, torch
from PIL import Image
from transformers import AutoModelForImageTextToText, AutoProcessor, BitsAndBytesConfig
g, M, OUT = sys.argv[1], "/tmp/patram", "/kaggle/working/nf4"
proc = AutoProcessor.from_pretrained(M, trust_remote_code=True)
q = BitsAndBytesConfig(load_in_4bit=True, bnb_4bit_quant_type="nf4", bnb_4bit_compute_dtype=torch.float16, llm_int8_skip_modules=["vision_tower", "adapter", "lm_head"])
model = AutoModelForImageTextToText.from_pretrained(M, trust_remote_code=True, torch_dtype=torch.float16, device_map={"": 0}, attn_implementation="sdpa", quantization_config=q).eval()
print("GPU", g, "loaded", flush=True)
torch.cuda.reset_peak_memory_stats()
jobs = json.load(open(f"/tmp/part{g}.json"))
with open(f"{OUT}/part{g}.jsonl", "w", encoding="utf-8") as f, torch.inference_mode():
    for k, j in enumerate(jobs, 1):
        im = Image.open(j["path"]).convert("RGB")
        t = time.perf_counter()
        text = proc.tokenizer.apply_chat_template([{"role": "user", "content": [{"type": "image"}, {"type": "text", "text": j["prompt"]}]}], tokenize=False, add_generation_prompt=True)
        x = proc(text=text, images=[im], return_tensors="pt").to("cuda:0")
        y = model.generate(**x, max_new_tokens=j["max_tokens"], do_sample=False, temperature=None)[:, x["input_ids"].shape[1]:]
        row = {"id": j["id"], "text": proc.post_process_image_text_to_text(y)[0].strip(), "in": x["input_ids"].shape[1], "out": y.shape[1], "seconds": round(time.perf_counter() - t, 2)}
        f.write(json.dumps(row, ensure_ascii=False) + "\\n"); f.flush()
        json.dump({"done": k, "of": len(jobs), "peak_gb": round(torch.cuda.max_memory_allocated() / 1e9, 2), "gpu": torch.cuda.get_device_name(0)}, open(f"{OUT}/part{g}.run.json", "w"))
        if k <= 3 or k % 10 == 0:
            print("GPU", g, k, "/", len(jobs), row["seconds"], "s |", row["text"][:90].replace("\\n", " "), flush=True)
''')
ps = [subprocess.Popen([sys.executable, "-u", "/tmp/run.py", str(g)], env={**os.environ, "CUDA_VISIBLE_DEVICES": str(g)}, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True) for g in (0, 1)]
import threading
for p in ps:
    threading.Thread(target=lambda p=p: [print(l, end="", flush=True) for l in p.stdout if "GPU" in l or "Error" in l or "error" in l], daemon=True).start()
def send(note):
    try:
        kagglehub.dataset_upload("OWNER/haq-out", OUT, version_notes=note); print("saved:", note, flush=True)
    except Exception as e:
        print("could not save yet:", str(e)[:200], flush=True)
while any(p.poll() is None for p in ps):
    time.sleep(120)
    if glob.glob(OUT + "/part*.jsonl"):
        send("partial")
open(OUT + "/finished.txt", "w").write(str([p.returncode for p in ps]))
send("finished")
print("ALL DONE", [p.returncode for p in ps], flush=True)
