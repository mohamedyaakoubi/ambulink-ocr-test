"""E12: does PaddleOCR-VL 1.6 fit and run on this laptop's 4 GB GPU, and in which precision?

The GPU is a GTX 1650 Max-Q (Turing, compute capability 7.5, 4,095 MiB). PaddleX loads PaddleOCR-VL in
bfloat16 when Paddle reports bf16 support and in float32 otherwise (paddlex 3.7.2,
inference/models/doc_vlm/predictor.py): it has no float16 path. Turing has no bf16: Paddle 3.2.2 reports
is_bfloat16_supported() False and is_float16_supported() True. So the stock path ("auto") puts 3,657 MiB
of float32 weights on a card where Windows already holds about 400 MiB. "float16" sets the predictor's
dtype before the model is built, so the weights load in half precision (the model keeps its vision
encoder and projector in float32: 2,767 MiB of weights).

Per image: seconds and fields right against the labels, through the same pipeline and scoring as
eval.run. The first image is read once before the loop, timed apart (model load + one page). At the end:
Paddle's allocator peak, and the most dedicated and shared GPU memory the process used, from the Windows
counters "GPU Process Memory" sampled about once a second. Shared memory well above zero means the
driver spilled into system RAM (CUDA sysmem fallback): the run goes on, but slowly.

    python experiments/e12_vl_on_gpu.py --dtype auto|float16 [--images ID ...] [--stop-on-spill MIB]

The CUDA 12.8 bin folder must be on PATH for the GPU build of PaddlePaddle.
"""
import argparse
import json
import os
import subprocess
import sys
import threading
import time
from collections import defaultdict

sys.path.insert(0, ".")
DEFAULT = ["fr_003_clean", "fr_007_photo", "fr_009_scan", "ar_001_clean", "ar_005_photo", "ar_008_scan"]  # E09's six
POWERSHELL = r"C:\Windows\System32\WindowsPowerShell\v1.0\powershell.exe"
COUNTERS = r"""
$paths = '\GPU Process Memory(pid_PID_*)\Dedicated Usage', '\GPU Process Memory(pid_PID_*)\Shared Usage'
while ($true) {
  try {
    foreach ($s in (Get-Counter $paths -ErrorAction Stop).CounterSamples) {
      [Console]::Out.WriteLine($s.InstanceName + '|' + $s.Path.Split('\')[-1] + '|' + $s.CookedValue)
    }
    [Console]::Out.Flush()
  } catch { }
  Start-Sleep -Milliseconds 500
}
"""


class GpuMemorySampler(threading.Thread):
    """Peak GPU memory of this process (MiB) per adapter instance and counter, from Windows counters.

    Prints a line each time a peak grows by 256 MiB, so the log keeps the evidence even if the run is
    stopped. With stop_on_spill, ends the process once shared (spilled) memory passes that many MiB: the
    first float16 run spilled 6,830 MiB and made the whole laptop swap.
    """

    def __init__(self, pid: int, stop_on_spill: float | None = None):
        super().__init__(daemon=True)
        self.peaks: dict[tuple[str, str], float] = defaultdict(float)
        self.stop_on_spill = stop_on_spill
        self._printed: dict[tuple[str, str], float] = defaultdict(float)
        self.proc = subprocess.Popen([POWERSHELL, "-NoProfile", "-Command", COUNTERS.replace("PID", str(pid))],
                                     stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, text=True)

    def run(self) -> None:
        for line in self.proc.stdout:
            try:
                instance, counter, value = line.strip().split("|")
                mib = float(value) / 2**20
            except ValueError:
                continue
            key = (instance.split("_luid_")[-1], counter)  # the adapter, not the process id
            self.peaks[key] = max(self.peaks[key], mib)
            if mib - self._printed[key] >= 256:
                self._printed[key] = mib
                print(f"  memory so far, adapter {key[0]}, {counter}: {mib:.0f} MiB", flush=True)
            if self.stop_on_spill is not None and counter.lower() == "shared usage" and mib > self.stop_on_spill:
                print(f"STOPPED: {mib:.0f} MiB spilled into system RAM (limit {self.stop_on_spill:.0f} MiB)",
                      flush=True)
                self.proc.kill()
                os._exit(3)

    def stop(self) -> None:
        self.proc.kill()


def load_half_precision() -> None:
    """Make PaddleX build PaddleOCR-VL in float16: it only knows bfloat16 (absent on Turing) or float32."""
    from paddlex.inference.models.doc_vlm import predictor

    build = predictor.DocVLMLocalPredictor._build

    def build_half(self, **kwargs):
        self.dtype = "float16"
        return build(self, **kwargs)

    predictor.DocVLMLocalPredictor._build = build_half


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--dtype", choices=["auto", "float16"], default="auto")
    ap.add_argument("--images", nargs="*", default=DEFAULT)
    ap.add_argument("--stop-on-spill", type=float, default=1024, metavar="MIB",
                    help="end the run once this much GPU memory has spilled into system RAM")
    args = ap.parse_args()
    sys.stdout.reconfigure(encoding="utf-8")
    os.environ["AMBULINK_DEVICE"] = "gpu"

    import paddle
    if args.dtype == "float16":
        load_half_precision()
    from ambulink_ocr.engines import get_engine
    from ambulink_ocr.pipeline import run
    from eval.score import FIELDS, score_row

    print("paddle", paddle.__version__, "| bf16", paddle.amp.is_bfloat16_supported(),
          "| fp16", paddle.amp.is_float16_supported(), "| dtype asked:", args.dtype)
    labels = {json.loads(l)["id"]: json.loads(l) for l in open("data/labels.jsonl", encoding="utf-8")}
    sampler = GpuMemorySampler(os.getpid(), args.stop_on_spill)
    sampler.start()
    try:
        engine = get_engine("paddle-vl")
        t = time.perf_counter()
        run(labels[args.images[0]]["image"], engine)
        print(f"first call (model load + one page): {time.perf_counter() - t:.1f}s")

        right, seconds = defaultdict(int), []
        for sid in args.images:
            lab = labels[sid]
            t = time.perf_counter()
            pred = run(lab["image"], engine)
            dt = time.perf_counter() - t
            seconds.append(dt)
            sc = score_row(pred, lab)
            for f in FIELDS:
                right[f] += sc[f]["correct"]
            marks = "".join("+" if sc[f]["correct"] else "-" for f in FIELDS)
            print(f"{sid:14} {marks} {dt:6.1f}s  lines {len(pred.get('ocr_lines', [])):3}  "
                  + " | ".join(str(pred["result"].get(f)) for f in FIELDS), flush=True)
        print("fields right:", dict(right), f"= {sum(right.values())}/{3 * len(args.images)}")
        print("seconds per page:", [round(s, 1) for s in seconds])
    finally:  # the memory evidence matters most when the run fails (out of memory)
        print(f"paddle allocator peak: allocated {paddle.device.cuda.max_memory_allocated() / 2**20:.0f} MiB, "
              f"reserved {paddle.device.cuda.max_memory_reserved() / 2**20:.0f} MiB")
        time.sleep(2)  # one more counter sample
        sampler.stop()
        for (adapter, counter), mib in sorted(sampler.peaks.items()):
            print(f"windows peak, adapter {adapter}, {counter}: {mib:.0f} MiB")


if __name__ == "__main__":
    main()
