"""Run the clicking test on a rented graphics card at Modal.

    modal run modal_run.py::check       tiny check: the small model, 39 practice tasks, a cheap card
    modal run modal_run.py::fetch_big   download Qwen3 32B to Modal's storage (no graphics card)
    modal run modal_run.py::wordings    pick a wording for the big model, on practice tasks only
    modal run modal_run.py::real_test --wording N     the real test, once
    modal run modal_run.py::short_map   the short list test, once (step 1 of ai_only_map_plan.md)
    modal run modal_run.py::short_full  the short list with whole screens, once (way 6)
    modal run --detach modal_run.py::practice_write     the big model writes practice tasks (step 3, part 1)
    modal run --detach modal_run.py::practice_answers   it does them with the full map, we save its scores (part 2)
    modal run --detach modal_run.py::train              train the AI-only map, with the safety stop (step 4)
    modal run modal_run.py::final_practice              the final test's program on 20 practice tasks
    modal run --detach modal_run.py::final              the final test on the 200, once (step 5)
    modal run --detach modal_run.py::search_choose      which kind of search is the best rival, on held-back practice tasks
    modal run --detach modal_run.py::search_final --kind K --setting S     the AI-only map against search, once
"""
import subprocess, sys
from pathlib import Path

import modal

# Only these files leave the laptop. raw_pages.jsonl (rough notes) is not one of them.
FILES = """other_model.py short_map_test.py short_full_test.py make_practice.py save_answers.py train_map.py try_map.py train_big.py final_test.py search_test.py clicking_test.py choose_wording.py settings_copy.py step3_test.py review_questions.py
settings_map.txt questions.jsonl questions_lock.json practice_tasks.jsonl search_candidates.jsonl crossed_out.jsonl""".split()
SMALL = ("Qwen/Qwen3-1.7B", "70d244cc86ccca08cf5af4e1e306ecf908b1ad5e")
BIG = ("Qwen/Qwen3-32B", "9216db5781bf21249d130ec9da846c4624c16137")
HERE = Path(__file__).parent

app = modal.App("app-map-clicking")
models = modal.Volume.from_name("app-map-models", create_if_missing=True)
image = modal.Image.debian_slim(python_version="3.11").pip_install(
    "torch==2.16.0", "transformers==5.27.1", "accelerate==1.16.0").env({"HF_HUB_DISABLE_PROGRESS_BARS": "1"})
for name in FILES:
    image = image.add_local_file(HERE / name, f"/work/{name}")

# One machine at a time, no retries, and it switches off right after the work.
ONCE = dict(image=image, volumes={"/models": models}, max_containers=1, retries=0, scaledown_window=2)


def folder(model):
    return f"/models/{model[0].split('/')[1]}"


def run(*args):
    subprocess.run([sys.executable, "/work/other_model.py", *args], cwd="/work", check=True)


@app.function(timeout=3600, cpu=4, memory=8192, **ONCE)
def fetch(model):
    from huggingface_hub import snapshot_download
    snapshot_download(model[0], revision=model[1], local_dir=folder(model),
                      allow_patterns=["*.json", "*.txt", "*.safetensors", "LICENSE"])
    models.commit()
    size = sum(f.stat().st_size for f in Path(folder(model)).glob("*.safetensors"))
    print(f"{model[0]} is in Modal's storage, {size / 1e9:.1f} GB")


@app.function(gpu="A10", timeout=600, **ONCE)
def small_practice():
    run(folder(SMALL), "practice", "1")


@app.function(gpu="A100-80GB", timeout=3600, **ONCE)
def big_wordings():
    run(folder(BIG), "wordings")


@app.function(gpu="A100-80GB", timeout=5400, **ONCE)
def big_test(wording):
    run(folder(BIG), "test", str(wording), "/tmp/answers.jsonl")
    return Path("/tmp/answers.jsonl").read_bytes()


@app.function(gpu="A100-80GB", timeout=2400, **ONCE)
def big_short(script):
    subprocess.run([sys.executable, f"/work/{script}", folder(BIG), "test", "/tmp/short.jsonl"],
                   cwd="/work", check=True)
    return Path("/tmp/short.jsonl").read_bytes()


# Step 3 of ai_only_map_plan.md. Everything is also kept in Modal's storage, in case the laptop loses the connection.
STEP3, PARTS = Path("/models/step3"), 3


@app.function(gpu="A100-80GB", timeout=900, **ONCE)
def write_practice():
    STEP3.mkdir(exist_ok=True)
    subprocess.run([sys.executable, "/work/make_practice.py", "write", folder(BIG), str(STEP3 / "written.jsonl")], cwd="/work", check=True)
    models.commit()
    return (STEP3 / "written.jsonl").read_bytes()


@app.function(gpu="A100-80GB", timeout=1200, **(ONCE | {"max_containers": PARTS}))
def answer_practice(part, tasks, n_train, n_held):
    Path("/tmp/tasks.jsonl").write_bytes(tasks)
    STEP3.mkdir(exist_ok=True)
    try:
        subprocess.run([sys.executable, "/work/save_answers.py", folder(BIG), "/tmp/tasks.jsonl", str(STEP3),
                        str(n_train), str(n_held), str(part), str(PARTS)], cwd="/work", check=True)
    finally:
        models.commit()
    return (STEP3 / f"steps_{part}.jsonl").read_bytes()


@app.function(gpu="H200", timeout=3600, **ONCE)
def train_notes(tasks, prints):
    """Step 4. One hour at the very most, and the script itself stops earlier."""
    import hashlib
    (STEP3 / "tasks.jsonl").write_bytes(tasks)
    here = {f.name: hashlib.sha256(f.read_bytes()).hexdigest() for f in STEP3.glob("steps_*.jsonl")}
    assert here == prints, "the saved answers are not the same as on the laptop"
    try:
        subprocess.run([sys.executable, "/work/train_big.py", folder(BIG), str(STEP3), "/models/step4"], cwd="/work", check=True)
    finally:
        models.commit()


@app.local_entrypoint()
def train():
    import hashlib
    big = HERE / "big"
    if (big / "step4").exists():
        raise SystemExit("step 4 was already run")
    prints = {f.name: hashlib.sha256(f.read_bytes()).hexdigest() for f in big.glob("steps_*.jsonl")}
    train_notes.remote((big / "tasks.jsonl").read_bytes(), prints)


@app.function(gpu="A100-80GB", timeout=1800, **ONCE)
def final_run(job, last):
    """Step 5, on the same kind of card as the earlier tests."""
    kept = Path("/models/step5/final_answers_32b.jsonl")
    kept.parent.mkdir(exist_ok=True)
    try:
        subprocess.run([sys.executable, "/work/final_test.py", folder(BIG), "/models/step4/ai_map_short.safetensors", job,
                        str(kept) if job == "test" else last], cwd="/work", check=True)
    finally:
        models.commit()
    return kept.read_bytes() if job == "test" else None


@app.local_entrypoint()
def final_practice():
    final_run.remote("practice", "20")


@app.local_entrypoint()
def final():
    out = HERE / "final_answers_32b.jsonl"
    if out.exists():
        raise SystemExit(f"{out.name} already exists. The real test runs once.")
    out.write_bytes(final_run.remote("test", ""))
    print("saved", out.name)


# search_test_plan.md
@app.function(gpu="A100-80GB", timeout=1800, **ONCE)
def search_run(job, kind="", setting=""):
    kept = Path("/models/search") / ("choose.json" if job == "choose" else "search_answers_32b.jsonl")
    kept.parent.mkdir(exist_ok=True)
    more = [str(STEP3 / "tasks.jsonl"), str(kept)] if job == "choose" else [str(kept), kind, setting]
    try:
        subprocess.run([sys.executable, "/work/search_test.py", folder(BIG), "/models/step4/ai_map_short.safetensors", job, *more], cwd="/work", check=True)
    finally:
        models.commit()
    return kept.read_bytes()


@app.local_entrypoint()
def search_choose():
    (HERE / "big" / "search_choose.json").write_bytes(search_run.remote("choose"))


@app.local_entrypoint()
def search_final(kind: str, setting: str):
    out = HERE / "search_answers_32b.jsonl"
    if out.exists():
        raise SystemExit(f"{out.name} already exists. The real test runs once.")
    out.write_bytes(search_run.remote("test", kind, setting))
    print("saved", out.name)


@app.local_entrypoint()
def practice_write():
    out = HERE / "big" / "written.jsonl"
    if out.exists():
        raise SystemExit(f"{out.name} already exists.")
    out.parent.mkdir(exist_ok=True)
    out.write_bytes(write_practice.remote())
    print("saved", out.name)


@app.local_entrypoint()
def practice_answers(n_train: int = 100000, n_held: int = 100):
    big = HERE / "big"
    if list(big.glob("steps_*.jsonl")):
        raise SystemExit("the answers are already saved")
    tasks = (big / "tasks.jsonl").read_bytes()
    jobs = [answer_practice.spawn(part, tasks, n_train, n_held) for part in range(PARTS)]
    for part, job in enumerate(jobs):
        (big / f"steps_{part}.jsonl").write_bytes(job.get())
        print("saved part", part)


@app.local_entrypoint()
def short_map():
    out = HERE / "short_map_answers_32b.jsonl"
    if out.exists():
        raise SystemExit(f"{out.name} already exists. The real test runs once.")
    out.write_bytes(big_short.remote("short_map_test.py"))
    print("saved", out.name)


@app.local_entrypoint()
def short_full():
    out = HERE / "short_full_answers_32b.jsonl"
    if out.exists():
        raise SystemExit(f"{out.name} already exists. The real test runs once.")
    out.write_bytes(big_short.remote("short_full_test.py"))
    print("saved", out.name)


@app.local_entrypoint()
def check():
    fetch.remote(SMALL)
    small_practice.remote()


@app.local_entrypoint()
def fetch_big():
    fetch.remote(BIG)


@app.local_entrypoint()
def wordings():
    big_wordings.remote()


@app.local_entrypoint()
def real_test(wording: int):
    out = HERE / "clicking_answers_32b.jsonl"
    if out.exists():
        raise SystemExit(f"{out.name} already exists. The real test runs once.")
    out.write_bytes(big_test.remote(wording))
    print("saved", out.name)
