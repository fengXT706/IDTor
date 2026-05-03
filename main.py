import argparse
import os
import subprocess
import sys
import time
from pathlib import Path


ROOT = Path(__file__).resolve().parent
EXPERIMENTS_DIR = ROOT / "experiments"


# 这里按照你现在的真实实验目录来写。
# 如果某个实验目录里不是 main.py，而是其他入口文件，就改 entry。
EXPERIMENTS = [
    {
        "id": "exp0",
        "name": "Experiment 0: compare with Tor discovery speed",
        "dir": "exp0_compare2tor_discovery_speed",
        "entry": "main.py",
    },
    {
        "id": "exp1",
        "name": "Experiment 1: discovery ratio vs network scale",
        "dir": "exp1_network_scale",
        "entry": "main.py",
    },
    {
        "id": "exp2",
        "name": "Experiment 2: security bound",
        "dir": "exp2_security_bound",
        "entry": "main.py",
    },
    {
        "id": "exp3",
        "name": "Experiment 3: S-relay behavior comparison",
        "dir": "exp3_srelay_behavior_comparison",
        "entry": "main.py",
    },
    {
        "id": "exp4",
        "name": "Experiment 4: latency comparison",
        "dir": "exp4_latency_comparison",
        "entry": "main.py",
    },
]


def build_pythonpath() -> str:
    """
    让每个子实验都能 import 根目录和 src 目录里的模块。
    同时保留系统原有 PYTHONPATH。
    """
    paths = [
        str(ROOT),
        str(ROOT / "src"),
        str(EXPERIMENTS_DIR),
    ]

    old_pythonpath = os.environ.get("PYTHONPATH", "")
    if old_pythonpath:
        paths.append(old_pythonpath)

    return os.pathsep.join(paths)


def list_experiments():
    print("Available experiments:")
    for exp in EXPERIMENTS:
        exp_dir = EXPERIMENTS_DIR / exp["dir"]
        entry_path = exp_dir / exp["entry"]
        status = "OK" if entry_path.exists() else "MISSING"
        print(f"  {exp['id']:>4} | {status:7} | {exp['dir']} | {exp['entry']}")


def run_one_experiment(exp: dict, continue_on_error: bool = False):
    exp_dir = EXPERIMENTS_DIR / exp["dir"]
    entry_path = exp_dir / exp["entry"]

    if not exp_dir.exists():
        msg = f"[ERROR] Experiment directory not found: {exp_dir}"
        if continue_on_error:
            print(msg)
            return False
        raise FileNotFoundError(msg)

    if not entry_path.exists():
        msg = f"[ERROR] Entry script not found: {entry_path}"
        if continue_on_error:
            print(msg)
            return False
        raise FileNotFoundError(msg)

    env = os.environ.copy()
    env["PYTHONPATH"] = build_pythonpath()
    env["IDTOR_ARTIFACT_ROOT"] = str(ROOT)

    cmd = [sys.executable, str(entry_path)]

    print("\n" + "=" * 90)
    print(f"[RUN] {exp['id']} | {exp['name']}")
    print(f"[DIR] {exp_dir}")
    print(f"[CMD] {' '.join(cmd)}")
    print("=" * 90)

    start = time.time()

    try:
        subprocess.run(
            cmd,
            cwd=exp_dir,          # 关键：在实验自己的目录里运行，避免相对路径失效
            env=env,
            check=True,
        )
    except subprocess.CalledProcessError as e:
        elapsed = time.time() - start
        print(f"[FAILED] {exp['id']} after {elapsed:.2f}s, return code={e.returncode}")

        if continue_on_error:
            return False
        raise

    elapsed = time.time() - start
    print(f"[DONE] {exp['id']} finished in {elapsed:.2f}s")
    return True


def main():
    parser = argparse.ArgumentParser(
        description="One-click runner for all IDTor simulation experiments."
    )

    parser.add_argument(
        "--only",
        nargs="*",
        default=None,
        help=(
            "Run only selected experiments. "
            "Example: python main.py --only exp0 exp2 exp4"
        ),
    )

    parser.add_argument(
        "--skip",
        nargs="*",
        default=[],
        help=(
            "Skip selected experiments. "
            "Example: python main.py --skip exp4"
        ),
    )

    parser.add_argument(
        "--continue-on-error",
        action="store_true",
        help="Continue running remaining experiments even if one experiment fails.",
    )

    parser.add_argument(
        "--list",
        action="store_true",
        help="List configured experiments and exit.",
    )

    args = parser.parse_args()

    if args.list:
        list_experiments()
        return

    selected = EXPERIMENTS

    if args.only:
        only_set = set(args.only)
        selected = [exp for exp in selected if exp["id"] in only_set]

    if args.skip:
        skip_set = set(args.skip)
        selected = [exp for exp in selected if exp["id"] not in skip_set]

    if not selected:
        print("[ERROR] No experiment selected.")
        list_experiments()
        sys.exit(1)

    print("[IDTor Artifact Runner]")
    print(f"[ROOT] {ROOT}")
    print(f"[EXPERIMENTS_DIR] {EXPERIMENTS_DIR}")
    print(f"[PYTHON] {sys.executable}")

    success = []
    failed = []

    total_start = time.time()

    for exp in selected:
        ok = run_one_experiment(
            exp,
            continue_on_error=args.continue_on_error,
        )

        if ok:
            success.append(exp["id"])
        else:
            failed.append(exp["id"])

    total_elapsed = time.time() - total_start

    print("\n" + "=" * 90)
    print("[SUMMARY]")
    print(f"Total time: {total_elapsed:.2f}s")
    print(f"Success: {success if success else 'None'}")
    print(f"Failed: {failed if failed else 'None'}")
    print("=" * 90)

    if failed:
        sys.exit(1)


if __name__ == "__main__":
    main()