# -*- coding: utf-8 -*-
"""
Experiment 1: Discovery time under IDTor partial-view directory model
Outputs:
  - Fig1_main_with_S.png: time vs network size for overall discovery and S discovery (30/50/80%)
  - Fig1A_load_skew_with_S.png: sensitivity to directory load skew (Dirichlet alpha), 50% target
  - Fig1B_num_ds_with_S.png: sensitivity to directory server count, 50% target

Key fixes:
  - Time t uses normalized probing-work units, not queueing delay, avoiding divergence.
  - Adds S-discovery curves: discovered S nodes / total S nodes.

Time definition:
  t = probes * per_probe_time / malicious_probers
where probes is the number of probing circuits required to reach a target discovery fraction.
"""
from typing import Optional

import numpy as np
import matplotlib.pyplot as plt

import os
import csv

# -------------------------
# Configuration
# -------------------------
NETWORK_SIZES = [500, 1000, 2000, 4000]

# Keep your original overall targets
TARGETS_OVERALL = (0.3, 0.5, 0.8)
# TARGETS_OVERALL = (0.3, 0.5, 0.95)

# Add the matching S targets
TARGETS_S = (0.3, 0.5, 0.8)
# TARGETS_S = (0.3, 0.5, 0.95)

FRAC_ENTRY = 0.10
FRAC_S = 0.10   # S节点的比例，重要参数

NUM_DS_BASE = 20
DIRICHLET_ALPHA_BASE = 10.0

MALICIOUS_PROBERS = 10

WEIGHT_S_AS_MIDDLE = 0.7

# Normalized probing time: one probing circuit costs 1 unit time for one prober
PER_PROBE_TIME = 1.0

# Monte-Carlo repetitions
NUM_RUNS_MAIN = 150
NUM_RUNS_SUPPORT = 150

RANDOM_SEED = 77

OUT_FIG1 = "Fig1_main_with_S.png"
OUT_FIG1A = "Fig1A_load_skew_with_S.png"
OUT_FIG1B = "Fig1B_num_ds_with_S.png"

OUT_CSV_DIR = "csv"

# -------------------------
# Topology and directory views
# -------------------------
def dirichlet_weights(num_ds: int, alpha: float, rng: np.random.Generator) -> np.ndarray:
    return rng.dirichlet(np.full(num_ds, alpha, dtype=float))

def build_directory_views(N: int,
                          num_ds: int,
                          frac_entry: float,
                          frac_s: float,
                          dirichlet_alpha: float,
                          rng: np.random.Generator):
    """
    Entry nodes are globally visible.
    Non-entry nodes register to exactly one DS with load skew controlled by Dirichlet alpha.
    DS local_all: candidates for middle hop (includes S and regular).
    DS local_exit: candidates for exit hop (excludes S to keep S low-visibility).
    """
    n_entry = int(round(N * frac_entry))
    n_s = int(round(N * frac_s))

    n_entry = min(max(n_entry, 1), N - 2)
    n_s = min(max(n_s, 0), N - n_entry - 1)

    entry_ids = np.arange(0, n_entry, dtype=int)
    s_ids = np.arange(n_entry, n_entry + n_s, dtype=int)
    relay_ids = np.arange(n_entry + n_s, N, dtype=int)

    weights = dirichlet_weights(num_ds, dirichlet_alpha, rng)

    non_entry_ids = np.concatenate([s_ids, relay_ids])
    assigned_ds = rng.choice(num_ds, size=non_entry_ids.size, p=weights)

    local_all = [[] for _ in range(num_ds)]
    local_exit = [[] for _ in range(num_ds)]

    is_s = np.zeros(N, dtype=bool)
    is_s[s_ids] = True

    for node_id, d in zip(non_entry_ids, assigned_ds):
        local_all[d].append(int(node_id))
        if not is_s[node_id]:
            local_exit[d].append(int(node_id))

    local_all = [np.array(lst, dtype=int) if lst else np.array([], dtype=int) for lst in local_all]
    local_exit = [np.array(lst, dtype=int) if lst else np.array([], dtype=int) for lst in local_exit]

    return {
        "n_entry": n_entry,
        "entry_ids": entry_ids,
        "s_ids": s_ids,
        "relay_ids": relay_ids,
        "local_all": local_all,
        "local_exit": local_exit,
        "is_s": is_s,
        "n_s": int(s_ids.size),
    }

# -------------------------
# One run simulation
# -------------------------
def simulate_one_run(N: int,
                     num_ds: int,
                     frac_entry: float,
                     frac_s: float,
                     dirichlet_alpha: float,
                     malicious_probers: int,
                     targets_overall=(0.3, 0.5, 0.8),
                     targets_s=(0.3, 0.5, 0.8),
                     weight_s_as_middle: float = 0.7,
                     per_probe_time: float = 1.0,
                     rng: Optional[np.random.Generator] = None):
    """
    Returns:
      times_overall: time to discover target fractions of all honest nodes
      times_s:       time to discover target fractions of S nodes
    Discovery rule:
      A node is discovered only if it appears on an active probing circuit.
    """
    rng = rng or np.random.default_rng()
    views = build_directory_views(N, num_ds, frac_entry, frac_s, dirichlet_alpha, rng)

    local_all = views["local_all"]
    local_exit = views["local_exit"]
    entry_ids = views["entry_ids"]
    n_entry = views["n_entry"]
    is_s = views["is_s"]
    s_ids = views["s_ids"]
    n_s_total = views["n_s"]

    # Conservative: exclude a small set of compromised nodes from the discovery target
    non_entry = np.concatenate([views["s_ids"], views["relay_ids"]])
    m_ctrl = min(malicious_probers, max(0, non_entry.size // 20))
    ctrl_set = set(rng.choice(non_entry, size=m_ctrl, replace=False).tolist()) if m_ctrl > 0 else set()

    honest_total = N - m_ctrl

    thr_overall = [int(np.ceil(t * honest_total)) for t in sorted(targets_overall)]
    # S threshold counts only honest S nodes
    honest_s_ids = [sid for sid in s_ids.tolist() if sid not in ctrl_set]
    honest_s_total = len(honest_s_ids)
    thr_s = [int(np.ceil(t * honest_s_total)) for t in sorted(targets_s)]

    discovered = np.zeros(N, dtype=bool)
    discovered_s = np.zeros(N, dtype=bool)

    discovered_count = 0
    discovered_s_count = 0

    reached_overall = [False] * len(thr_overall)
    reached_s = [False] * len(thr_s)

    probes_at_overall = [None] * len(thr_overall)
    probes_at_s = [None] * len(thr_s)

    probes = 0
    max_probes_guard = 3000000

    while probes < max_probes_guard and (not all(reached_overall) or not all(reached_s)):
        probes += 1
        d = int(rng.integers(0, num_ds))
        if local_all[d].size == 0 or local_exit[d].size == 0:
            continue

        entry = int(entry_ids[int(rng.integers(0, n_entry))])

        # middle hop
        while True:
            mid = int(local_all[d][int(rng.integers(0, local_all[d].size))])
            if is_s[mid] and rng.random() > weight_s_as_middle:
                continue
            break

        # exit hop
        for _ in range(5):
            ex = int(local_exit[d][int(rng.integers(0, local_exit[d].size))])
            if ex != mid and ex != entry:
                break
        else:
            continue

        # Mark discoveries only when a node participates in a probing circuit
        for node in (entry, mid, ex):
            if node in ctrl_set:
                continue

            if not discovered[node]:
                discovered[node] = True
                discovered_count += 1

            if is_s[node] and (not discovered_s[node]):
                discovered_s[node] = True
                discovered_s_count += 1

        # Overall thresholds
        for i, thr in enumerate(thr_overall):
            if (not reached_overall[i]) and (discovered_count >= thr):
                reached_overall[i] = True
                probes_at_overall[i] = probes

        # S thresholds
        for i, thr in enumerate(thr_s):
            if (not reached_s[i]) and (discovered_s_count >= thr):
                reached_s[i] = True
                probes_at_s[i] = probes

    def probes_to_time(p):
        return np.inf if p is None else (p * per_probe_time) / max(malicious_probers, 1)

    times_overall = np.array([probes_to_time(p) for p in probes_at_overall], dtype=float)
    times_s = np.array([probes_to_time(p) for p in probes_at_s], dtype=float)
    return times_overall, times_s

# -------------------------
# Batch experiments and plotting
# -------------------------
def summarize_interval(samples: np.ndarray):
    s = samples[np.isfinite(samples)]
    if s.size == 0:
        return np.nan, np.nan, np.nan
    med = float(np.median(s))
    lo = float(np.percentile(s, 2.5))
    hi = float(np.percentile(s, 97.5))
    return med, lo, hi
# -------------------------
# 绘表格
# -------------------------
def _csv_path_from_fig(out_fig: str, out_dir: str = "csv") -> str:
    os.makedirs(out_dir, exist_ok=True)
    base = os.path.splitext(os.path.basename(out_fig))[0]
    return os.path.join(out_dir, f"{base}.csv")

def _write_rows_csv(rows: list[dict], path: str, fieldnames: list[str]):
    if not rows:
        return
    with open(path, "w", newline="", encoding="utf-8-sig") as f:
        w = csv.DictWriter(f, fieldnames=fieldnames)
        w.writeheader()
        w.writerows(rows)

def export_fig1_main_csv(network_sizes, results_overall, results_s, out_fig: str, out_dir: str = "csv"):
    """
    Export the exact summary numbers used in Fig1 errorbars:
    median + 95% interval (2.5%/97.5%) for each curve and each N.
    """
    rows = []
    # Overall panel
    for t in sorted(results_overall.keys()):
        for N, arr in zip(network_sizes, results_overall[t]):
            med, lo, hi = summarize_interval(arr)
            rows.append({
                "panel": "overall",
                "target": float(t),
                "target_pct": int(round(float(t) * 100)),
                "N": int(N),
                "median": med,
                "lo_2p5": lo,
                "hi_97p5": hi,
            })
    # S panel
    for t in sorted(results_s.keys()):
        for N, arr in zip(network_sizes, results_s[t]):
            med, lo, hi = summarize_interval(arr)
            rows.append({
                "panel": "S",
                "target": float(t),
                "target_pct": int(round(float(t) * 100)),
                "N": int(N),
                "median": med,
                "lo_2p5": lo,
                "hi_97p5": hi,
            })

    path = _csv_path_from_fig(out_fig, out_dir)
    _write_rows_csv(
        rows,
        path,
        fieldnames=["panel", "target", "target_pct", "N", "median", "lo_2p5", "hi_97p5"],
    )
    print("Saved CSV:", path)

def export_fig1_support_csv(network_sizes, series_overall, series_s, out_fig: str, out_dir: str = "csv"):
    """
    For Fig1A / Fig1B: keys are setting labels, each value is a list (aligned with network_sizes)
    of per-run samples.
    """
    rows = []
    for label, samples_list in series_overall.items():
        for N, arr in zip(network_sizes, samples_list):
            med, lo, hi = summarize_interval(arr)
            rows.append({
                "panel": "overall",
                "setting": str(label),
                "N": int(N),
                "median": med,
                "lo_2p5": lo,
                "hi_97p5": hi,
            })

    for label, samples_list in series_s.items():
        for N, arr in zip(network_sizes, samples_list):
            med, lo, hi = summarize_interval(arr)
            rows.append({
                "panel": "S",
                "setting": str(label),
                "N": int(N),
                "median": med,
                "lo_2p5": lo,
                "hi_97p5": hi,
            })

    path = _csv_path_from_fig(out_fig, out_dir)
    _write_rows_csv(
        rows,
        path,
        fieldnames=["panel", "setting", "N", "median", "lo_2p5", "hi_97p5"],
    )
    print("Saved CSV:", path)


def run_experiment(network_sizes,
                   targets_overall,
                   targets_s,
                   num_runs,
                   seed,
                   num_ds,
                   frac_entry,
                   frac_s,
                   dirichlet_alpha,
                   malicious_probers,
                   weight_s_as_middle,
                   per_probe_time):
    rng = np.random.default_rng(seed)

    results_overall = {t: [] for t in targets_overall}
    results_s = {t: [] for t in targets_s}

    for N in network_sizes:
        runs_overall = []
        runs_s = []
        for _ in range(num_runs):
            run_rng = np.random.default_rng(rng.integers(0, 2**32 - 1))
            t_overall, t_s = simulate_one_run(
                N=N,
                num_ds=num_ds,
                frac_entry=frac_entry,
                frac_s=frac_s,
                dirichlet_alpha=dirichlet_alpha,
                malicious_probers=malicious_probers,
                targets_overall=targets_overall,
                targets_s=targets_s,
                weight_s_as_middle=weight_s_as_middle,
                per_probe_time=per_probe_time,
                rng=run_rng,
            )
            runs_overall.append(t_overall)
            runs_s.append(t_s)

        runs_overall = np.vstack(runs_overall)
        runs_s = np.vstack(runs_s)

        for j, t in enumerate(targets_overall):
            results_overall[t].append(runs_overall[:, j])
        for j, t in enumerate(targets_s):
            results_s[t].append(runs_s[:, j])

    return results_overall, results_s

def plot_two_panel(network_sizes, results_overall, results_s, title, outpath):
    fig, axes = plt.subplots(2, 1, figsize=(7.4, 7.2), sharex=True)

    ax = axes[0]
    for t in sorted(results_overall.keys()):
        meds, low_err, high_err = [], [], []
        for i in range(len(network_sizes)):
            med, lo, hi = summarize_interval(results_overall[t][i])
            meds.append(med)
            low_err.append(max(med - lo, 0.0))
            high_err.append(max(hi - med, 0.0))
        yerr = np.vstack([low_err, high_err])
        ax.errorbar(network_sizes, meds, yerr=yerr, marker="o", capsize=3,
                    label=f"{int(t*100)}% discovered (95% interval)")
    ax.set_ylabel("Time to Discover Nodes (t)")
    ax.set_title("Overall Relay Discovery")
    ax.grid(True, linestyle="--", linewidth=0.5)
    ax.legend()

    ax = axes[1]
    for t in sorted(results_s.keys()):
        meds, low_err, high_err = [], [], []
        for i in range(len(network_sizes)):
            med, lo, hi = summarize_interval(results_s[t][i])
            meds.append(med)
            low_err.append(max(med - lo, 0.0))
            high_err.append(max(hi - med, 0.0))
        yerr = np.vstack([low_err, high_err])
        ax.errorbar(network_sizes, meds, yerr=yerr, marker="o", capsize=3,
                    label=f"{int(t*100)}% S discovered (95% interval)")
    ax.set_xlabel("Network Size")
    ax.set_ylabel("Time to Discover Nodes (t)")
    ax.set_title("S Relay Discovery")
    ax.grid(True, linestyle="--", linewidth=0.5)
    ax.legend()

    fig.suptitle(title)
    plt.tight_layout()
    plt.savefig(outpath, dpi=220)
    plt.close()

# -------------------------
# Main entry
# -------------------------
def main():
    # Fig 1: main curves (30/50/80 overall and 30/50/80 S)
    res_overall, res_s = run_experiment(
        network_sizes=NETWORK_SIZES,
        targets_overall=TARGETS_OVERALL,
        targets_s=TARGETS_S,
        num_runs=NUM_RUNS_MAIN,
        seed=RANDOM_SEED,
        num_ds=NUM_DS_BASE,
        frac_entry=FRAC_ENTRY,
        frac_s=FRAC_S,
        dirichlet_alpha=DIRICHLET_ALPHA_BASE,
        malicious_probers=MALICIOUS_PROBERS,
        weight_s_as_middle=WEIGHT_S_AS_MIDDLE,
        per_probe_time=PER_PROBE_TIME,
    )
    plot_two_panel(
        NETWORK_SIZES,
        res_overall,
        res_s,
        title="Time to Discover Target Fractions vs Network Size (IDTor Partial-View DS Model)",
        outpath=OUT_FIG1,
    )

    export_fig1_main_csv(NETWORK_SIZES, res_overall, res_s, OUT_FIG1, OUT_CSV_DIR)

    # Fig 1A: sensitivity to directory load skew (50% targets)
    alpha_settings = [
        ("Balanced load", 50.0),
        ("Mild skew", 10.0),
        ("Heavy skew", 1.0),
    ]
    series_overall = {}
    series_s = {}
    for label, alpha in alpha_settings:
        ro, rs = run_experiment(
            network_sizes=NETWORK_SIZES,
            targets_overall=(0.5,),
            targets_s=(0.5,),
            num_runs=NUM_RUNS_SUPPORT,
            seed=RANDOM_SEED + 1,
            num_ds=NUM_DS_BASE,
            frac_entry=FRAC_ENTRY,
            frac_s=FRAC_S,
            dirichlet_alpha=alpha,
            malicious_probers=MALICIOUS_PROBERS,
            weight_s_as_middle=WEIGHT_S_AS_MIDDLE,
            per_probe_time=PER_PROBE_TIME,
        )
        series_overall[label] = ro[0.5]
        series_s[label] = rs[0.5]

    # Wrap series dict into the expected plotting structure
    resA_overall = {0.5: [np.array(x) for x in series_overall[next(iter(series_overall))]]}
    resA_s = {0.5: [np.array(x) for x in series_s[next(iter(series_s))]]}

    # Plot each setting as separate lines: reuse plot_two_panel by expanding keys
    resA_overall = {label: series_overall[label] for label in series_overall}
    resA_s = {label: series_s[label] for label in series_s}

    def plot_support_two_panel(network_sizes, series_overall, series_s, title, outpath):
        fig, axes = plt.subplots(2, 1, figsize=(7.4, 7.2), sharex=True)

        ax = axes[0]
        for label, samples_list in series_overall.items():
            meds, low_err, high_err = [], [], []
            for samples in samples_list:
                med, lo, hi = summarize_interval(samples)
                meds.append(med)
                low_err.append(max(med - lo, 0.0))
                high_err.append(max(hi - med, 0.0))
            yerr = np.vstack([low_err, high_err])
            ax.errorbar(network_sizes, meds, yerr=yerr, marker="o", capsize=3,
                        label=f"{label} (95% interval)")
        ax.set_ylabel("Time to Discover Nodes (t)")
        ax.set_title("Overall Relay Discovery (50% Target)")
        ax.grid(True, linestyle="--", linewidth=0.5)
        ax.legend()

        ax = axes[1]
        for label, samples_list in series_s.items():
            meds, low_err, high_err = [], [], []
            for samples in samples_list:
                med, lo, hi = summarize_interval(samples)
                meds.append(med)
                low_err.append(max(med - lo, 0.0))
                high_err.append(max(hi - med, 0.0))
            yerr = np.vstack([low_err, high_err])
            ax.errorbar(network_sizes, meds, yerr=yerr, marker="o", capsize=3,
                        label=f"{label} (95% interval)")
        ax.set_xlabel("Network Size")
        ax.set_ylabel("Time to Discover Nodes (t)")
        ax.set_title("S Relay Discovery (50% Target)")
        ax.grid(True, linestyle="--", linewidth=0.5)
        ax.legend()

        fig.suptitle(title)
        plt.tight_layout()
        plt.savefig(outpath, dpi=220)
        plt.close()

    plot_support_two_panel(
        NETWORK_SIZES,
        series_overall,
        series_s,
        title="Effect of Directory Load Skew on Discovery Time (50% Target)",
        outpath=OUT_FIG1A,
    )

    export_fig1_support_csv(NETWORK_SIZES, series_overall, series_s, OUT_FIG1A, OUT_CSV_DIR)

    # Fig 1B: sensitivity to number of directory servers (50% targets)
    ds_settings = [
        ("10 directory servers", 10),
        ("20 directory servers", 20),
        ("30 directory servers", 30),
    ]
    series_overall = {}
    series_s = {}
    for label, ds in ds_settings:
        ro, rs = run_experiment(
            network_sizes=NETWORK_SIZES,
            targets_overall=(0.5,),
            targets_s=(0.5,),
            num_runs=NUM_RUNS_SUPPORT,
            seed=RANDOM_SEED + 2,
            num_ds=ds,
            frac_entry=FRAC_ENTRY,
            frac_s=FRAC_S,
            dirichlet_alpha=DIRICHLET_ALPHA_BASE,
            malicious_probers=MALICIOUS_PROBERS,
            weight_s_as_middle=WEIGHT_S_AS_MIDDLE,
            per_probe_time=PER_PROBE_TIME,
        )
        series_overall[label] = ro[0.5]
        series_s[label] = rs[0.5]

    plot_support_two_panel(
        NETWORK_SIZES,
        series_overall,
        series_s,
        title="Effect of Directory Server Count on Discovery Time (50% Target)",
        outpath=OUT_FIG1B,
    )
    export_fig1_support_csv(NETWORK_SIZES, series_overall, series_s, OUT_FIG1B, OUT_CSV_DIR)

    print("Saved:", OUT_FIG1)
    print("Saved:", OUT_FIG1A)
    print("Saved:", OUT_FIG1B)

if __name__ == "__main__":
    main()
