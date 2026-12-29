"""Run the same clicking test with another model. The frozen test scripts are not changed.

    python other_model.py <model folder> practice <wording>            39 practice tasks
    python other_model.py <model folder> wordings                      pick a wording, on practice tasks only
    python other_model.py <model folder> test <wording> <answers file> the real test, once
"""
import os, runpy, sys
from pathlib import Path

os.environ["USE_HUB_KERNELS"] = "NO"     # never swap in code from the internet

import clicking_test as t

HERE = Path(__file__).parent


class StraightToCard:
    """Load the model directly onto the graphics card, so a big one does not fill the normal memory."""

    @staticmethod
    def from_pretrained(folder, dtype):
        from transformers import AutoModelForCausalLM
        return AutoModelForCausalLM.from_pretrained(folder, dtype=dtype, device_map={"": 0})


t.MODEL, job = Path(sys.argv[1]), sys.argv[2]
t.AutoModelForCausalLM = StraightToCard
if job == "wordings":
    runpy.run_path(str(HERE / "choose_wording.py"), run_name="__main__")
else:
    t.INSTRUCTIONS, t.ENDING = t.WORDINGS[int(sys.argv[3])]
    if job == "test":
        t.ANSWERS = Path(sys.argv[4])
    sys.argv = ["clicking_test.py"] + (["--practice"] if job == "practice" else [])
    t.main()
