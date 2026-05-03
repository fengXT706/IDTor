import argparse
import subprocess
import sys
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]

EXPERIMENTS = [
    "exp0_tor_discovery_speed.py",
    "exp1_network_scale.py",
    "exp2_security_bound.py",
    "exp3_srelay_behavior.py",
    "exp4_latency.py",
]


def run_experiment(script_name: str, common_args: list[str]):
    script_path = ROOT / "experiments" / script_name
    cmd = [sys.executable, str(script_path)] + common_args
    print("[RUN]", " ".join(cmd))
    subprocess.run(cmd, cwd=ROOT, check=True)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--quick", action="store_true")
    parser.add_argument("--full", action="store_true")
    parser.add_argument("--runs", type=int, default=30)
    parser.add_argument("--seed", type=int, default=42)
    args = parser.parse_args()

    runs = 3 if args.quick else args.runs
    common_args = ["--runs", str(runs), "--seed", str(args.seed)]

    for exp in EXPERIMENTS:
        run_experiment(exp, common_args)

    print("[DONE] All experiments completed.")


if __name__ == "__main__":
    main()
