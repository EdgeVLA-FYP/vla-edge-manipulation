"""Time a LeRobot policy on random observations; with --power, also sample Jetson board power.

Usage: python scripts/bench_policy_latency.py CHECKPOINT [--device cuda] [--amp {fp32,fp16,bf16}]
       [--runs 20] [--power] [--out result.json]

Latency does not depend on observation values, so no robot or simulator is needed.
"""

import argparse
import json
import re
import resource
import statistics
import subprocess
import tempfile
import time
from pathlib import Path

import torch
from lerobot.policies.factory import get_policy_class, make_pre_post_processors

AMP_DTYPES = {"fp32": None, "fp16": torch.float16, "bf16": torch.bfloat16}
TASK = "Pick up the blue cube and place it in the green box."
WARMUP_RUNS = 3
IDLE_SECONDS = 20
TEGRASTATS_LINE = re.compile(
    r"(\d\d-\d\d-\d{4} \d\d:\d\d:\d\d) .*GR3D_FREQ (\d+)%.*tj@([\d.]+)C.*VDD_IN (\d+)mW"
)


def make_observation(policy_type, input_features):
    generator = torch.Generator().manual_seed(0)
    obs = {
        name: torch.rand(feature.shape, generator=generator)
        if feature.type.name == "VISUAL"
        else torch.randn(feature.shape, generator=generator) * 5
        for name, feature in input_features.items()
    }
    if policy_type == "smolvla":
        obs["task"] = TASK
    return obs


def time_chunk(policy, pre, post, obs, device, amp):
    """Return (end-to-end ms, model-only ms) for one action chunk."""

    def sync():
        if device.startswith("cuda"):
            torch.cuda.synchronize()

    sync()
    start = time.perf_counter()
    batch = pre(dict(obs))
    model_start = time.perf_counter()
    with (
        torch.inference_mode(),
        torch.autocast(device.split(":")[0], dtype=amp, enabled=amp is not None),
    ):
        chunk = policy.predict_action_chunk(batch)
    sync()
    model_end = time.perf_counter()
    post(chunk)
    sync()
    return (time.perf_counter() - start) * 1e3, (model_end - model_start) * 1e3


def latency_stats(ms):
    ms = sorted(ms)
    return {
        "mean": round(statistics.mean(ms), 1),
        "p50": round(ms[len(ms) // 2], 1),
        "p95": round(ms[int(0.95 * len(ms)) - 1], 1),
    }


def power_stats(tegrastats_log, idle_end, run_start, run_end):
    """Board power (VDD_IN) while idle and during the timed runs, from tegrastats lines."""
    samples = []
    for line in tegrastats_log.splitlines():
        if match := TEGRASTATS_LINE.match(line):
            stamp = time.mktime(time.strptime(match[1], "%m-%d-%Y %H:%M:%S"))
            samples.append((stamp, int(match[4]) / 1000, int(match[2]), float(match[3])))
    idle = [watts for stamp, watts, _, _ in samples if stamp <= idle_end]
    run = [s for s in samples if run_start - 0.5 <= s[0] <= run_end + 0.5]
    return {
        "idle_W": round(statistics.mean(idle), 1),
        "run_W_mean": round(statistics.mean(s[1] for s in run), 1),
        "run_W_max": max(s[1] for s in run),
        "gpu_busy_pct_mean": round(statistics.mean(s[2] for s in run)),
        "max_junction_C": max(s[3] for s in run),
        "samples": len(run),
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("checkpoint", type=Path)
    parser.add_argument("--device", default="cuda")
    parser.add_argument("--amp", choices=AMP_DTYPES, default="fp32")
    parser.add_argument("--runs", type=int, default=20)
    parser.add_argument("--power", action="store_true", help="sample tegrastats (Jetson only)")
    parser.add_argument("--out", type=Path)
    args = parser.parse_args()
    amp = AMP_DTYPES[args.amp]

    with tempfile.TemporaryFile("w+") as tegrastats_log:
        meter = None
        if args.power:
            meter = subprocess.Popen(["tegrastats", "--interval", "250"], stdout=tegrastats_log)
            time.sleep(IDLE_SECONDS)
        idle_end = time.time()

        policy_type = json.loads((args.checkpoint / "config.json").read_text())["type"]
        load_start = time.perf_counter()
        policy = get_policy_class(policy_type).from_pretrained(args.checkpoint)
        policy = policy.to(args.device).eval()
        pre, post = make_pre_post_processors(
            policy.config,
            pretrained_path=str(args.checkpoint),
            preprocessor_overrides={"device_processor": {"device": args.device}},
        )
        load_s = time.perf_counter() - load_start

        obs = make_observation(policy_type, policy.config.input_features)
        if args.device.startswith("cuda"):
            torch.cuda.reset_peak_memory_stats()
        for _ in range(WARMUP_RUNS):
            time_chunk(policy, pre, post, obs, args.device, amp)
        run_start = time.time()
        timings = [time_chunk(policy, pre, post, obs, args.device, amp) for _ in range(args.runs)]
        run_end = time.time()

        if meter:
            meter.terminate()
            meter.wait()
            tegrastats_log.seek(0)
            power = power_stats(tegrastats_log.read(), idle_end, run_start, run_end)

    result = {
        "policy": policy_type,
        "checkpoint": args.checkpoint.name,
        "device": args.device,
        "amp": args.amp,
        "torch": torch.__version__,
        "cuda": torch.version.cuda,
        "gpu": torch.cuda.get_device_name(0) if args.device.startswith("cuda") else None,
        "params_M": round(sum(p.numel() for p in policy.parameters()) / 1e6, 1),
        "load_s": round(load_s, 1),
        "runs": args.runs,
        "chunk_steps": policy.config.chunk_size,
        "e2e_ms": latency_stats([e2e for e2e, _ in timings]),
        "model_ms": latency_stats([model for _, model in timings]),
        "peak_gpu_MB": round(torch.cuda.max_memory_allocated() / 1e6)
        if args.device.startswith("cuda")
        else None,
        "peak_rss_MB": round(resource.getrusage(resource.RUSAGE_SELF).ru_maxrss / 1024),
    }
    if args.power:
        result["power"] = power
    print(json.dumps(result, indent=2))
    if args.out:
        args.out.write_text(json.dumps(result, indent=2) + "\n")


if __name__ == "__main__":
    main()
