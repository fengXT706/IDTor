# -*- coding: utf-8 -*-
"""
Experiment 3 (Improved): S-node safety lower bound analysis

Key improvements:
1. Split into two separate subplots (Fig 3a and 3b)
2. Compare multiple re-registration strategies (not just persistent vs re-register)
3. Add theoretical "birthday paradox" lower bound as baseline
4. Focus on "safety window" - tasks before first repeat
5. More meaningful visualization of safety trade-offs
"""

import numpy as np
import matplotlib.pyplot as plt
import os
import csv

# -------------------------
# Configuration
# -------------------------
NETWORK_SIZES = [500, 1000, 2000, 4000]

FRAC_ENTRY = 0.10
FRAC_S = 0.10

NUM_DS = 20
DIRICHLET_ALPHA = 10.0

# Different re-registration strategies
STRATEGIES = {
    "persistent": {"re_register_interval": None, "label": "Persistent (never)", "marker": "o", "linestyle": "-"},
    "moderate": {"re_register_interval": 50, "label": "Moderate (every 50 tasks)", "marker": "^", "linestyle": "--"},
    "cautious": {"re_register_interval": 10, "label": "Cautious (every 10 tasks)", "marker": "s", "linestyle": "-."},
    "paranoid": {"re_register_interval": 1, "label": "Paranoid (every task)", "marker": "d", "linestyle": ":"},
}

NUM_RUNS = 300
RANDOM_SEED = 2027
MAX_TASKS = 200000

OUT_FIG3A = "Fig3a_safety_window.png"
OUT_FIG3B = "Fig3b_safety_lower_bound.png"

OUT_CSV_DIR = "csv"

# -------------------------
# Theoretical birthday paradox bound
# -------------------------
def birthday_bound_tasks(N: int, probability: float = 0.5) -> float:
    """
    Estimate number of tasks before collision probability reaches threshold.

    For selecting from N items uniformly, expected tasks for 50% collision:
    ~ sqrt(pi * N / 2) ≈ 1.25 * sqrt(N)

    This assumes uniform random selection of peers (optimistic upper bound).
    """
    return np.sqrt(np.pi * N / 2)


# -------------------------
# Directory view construction (same as before)
# -------------------------
def dirichlet_weights(num_ds: int, alpha: float, rng: np.random.Generator) -> np.ndarray:
    return rng.dirichlet(np.full(num_ds, alpha, dtype=float))


def build_directory_views(N: int,
                          num_ds: int,
                          frac_entry: float,
                          frac_s: float,
                          dirichlet_alpha: float,
                          rng: np.random.Generator):
    n_entry = int(round(N * frac_entry))
    n_s = int(round(N * frac_s))

    n_entry = min(max(n_entry, 1), N - 2)
    n_s = min(max(n_s, 0), N - n_entry - 1)

    entry_ids = np.arange(0, n_entry, dtype=int)
    s_ids = np.arange(n_entry, n_entry + n_s, dtype=int)
    reg_ids = np.arange(n_entry + n_s, N, dtype=int)

    is_s = np.zeros(N, dtype=bool)
    is_s[s_ids] = True

    weights = dirichlet_weights(num_ds, dirichlet_alpha, rng)
    non_entry = np.concatenate([s_ids, reg_ids])
    assigned_ds = rng.choice(num_ds, size=non_entry.size, p=weights)

    local_exit = [[] for _ in range(num_ds)]
    node_to_ds = {}

    for node_id, d in zip(non_entry, assigned_ds):
        node_id = int(node_id)
        d = int(d)
        node_to_ds[node_id] = d
        if not is_s[node_id]:
            local_exit[d].append(node_id)

    local_exit = [np.array(lst, dtype=int) if lst else np.array([], dtype=int) for lst in local_exit]

    return {
        "entry_ids": entry_ids,
        "s_ids": s_ids,
        "reg_ids": reg_ids,
        "is_s": is_s,
        "local_exit": local_exit,
        "node_to_ds": node_to_ds,
    }


# -------------------------
# Improved simulation with flexible re-registration
# -------------------------
def simulate_s_exposure_flexible(N: int,
                                 re_register_interval: int,
                                 num_ds: int,
                                 frac_entry: float,
                                 frac_s: float,
                                 dirichlet_alpha: float,
                                 rng: np.random.Generator):
    """
    Simulate S* with flexible re-registration strategy.

    Parameters:
    -----------
    re_register_interval : int or None
        If None: persistent (never re-register)
        If int: re-register every k tasks

    Returns:
    --------
    tasks_before_repeat : int
        Number of tasks completed before first peer repeat
    unique_peers_fraction : float
        Fraction of network contacted before repeat
    ds_diversity : int
        Number of unique directory servers used
    """
    views = build_directory_views(N, num_ds, frac_entry, frac_s, dirichlet_alpha, rng)

    entry_ids = views["entry_ids"]
    s_ids = views["s_ids"]
    local_exit = views["local_exit"]
    node_to_ds = views["node_to_ds"]

    if s_ids.size == 0:
        return np.nan, np.nan, np.nan

    # Choose an S* with usable exit pool
    usable_s = []
    for sid in s_ids.tolist():
        d0 = node_to_ds[int(sid)]
        if local_exit[d0].size > 0:
            usable_s.append(int(sid))
    if not usable_s:
        return np.nan, np.nan, np.nan

    s_star = int(rng.choice(usable_s))
    ds_fixed = int(node_to_ds[s_star])

    contacted_peers = set()
    contacted_ds = set()
    current_ds = ds_fixed
    contacted_ds.add(current_ds)

    tasks = 0
    while tasks < MAX_TASKS:
        tasks += 1

        # Re-registration logic
        if re_register_interval is not None and tasks > 1 and (tasks - 1) % re_register_interval == 0:
            # Time to re-register to a new DS
            for _ in range(30):
                cand = int(rng.integers(0, num_ds))
                if local_exit[cand].size > 0:
                    current_ds = cand
                    contacted_ds.add(current_ds)
                    break

        # Select predecessor (entry) and successor (exit)
        pred = int(entry_ids[int(rng.integers(0, entry_ids.size))])
        succ = int(local_exit[current_ds][int(rng.integers(0, local_exit[current_ds].size))])

        # Check for repeat
        if pred in contacted_peers or succ in contacted_peers:
            break

        contacted_peers.add(pred)
        contacted_peers.add(succ)

    peer_fraction = len(contacted_peers) / max(N, 1)
    ds_count = len(contacted_ds)
    return tasks - 1, peer_fraction, ds_count  # tasks-1 because we count before the repeat

# -------------------------
# 输出表格相关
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

def export_fig3a_csv(network_sizes, theoretical_bounds, results, out_fig: str, out_dir: str = "csv"):
    """
    Fig3a uses: tasks before repeat (median) + theoretical bound.
    Wide-format: one row per N, one column per strategy.
    """
    rows = []
    for i, N in enumerate(network_sizes):
        row = {"N": int(N), "theory_bound": float(theoretical_bounds[i])}
        for strat in results.keys():
            row[f"tasks_{strat}"] = float(results[strat]["tasks"][i])
        rows.append(row)

    path = _csv_path_from_fig(out_fig, out_dir)
    fieldnames = list(rows[0].keys()) if rows else []
    _write_rows_csv(rows, path, fieldnames=fieldnames)
    print("Saved CSV:", path)

def export_fig3b_csv(network_sizes, results, out_fig: str, out_dir: str = "csv"):
    """
    Fig3b uses: DS diversity (median).
    Wide-format: one row per N, one column per strategy.
    """
    rows = []
    for i, N in enumerate(network_sizes):
        row = {"N": int(N)}
        for strat in results.keys():
            row[f"ds_{strat}"] = float(results[strat]["ds"][i])
        rows.append(row)

    path = _csv_path_from_fig(out_fig, out_dir)
    fieldnames = list(rows[0].keys()) if rows else []
    _write_rows_csv(rows, path, fieldnames=fieldnames)
    print("Saved CSV:", path)

# -------------------------
# Run experiment
# -------------------------
def run():
    rng_master = np.random.default_rng(RANDOM_SEED)

    # Storage for results
    results = {strategy: {"tasks": [], "peers": [], "ds": []}
               for strategy in STRATEGIES.keys()}

    theoretical_bounds = []

    print("Running enhanced Experiment 3...")
    for N in NETWORK_SIZES:
        print(f"  Network size: {N}")

        # Theoretical bound
        theoretical_bounds.append(birthday_bound_tasks(N))

        for strategy_name, strategy_config in STRATEGIES.items():
            interval = strategy_config["re_register_interval"]

            tasks_list = []
            peers_list = []
            ds_list = []

            for _ in range(NUM_RUNS):
                run_rng = np.random.default_rng(rng_master.integers(1, 2 ** 32 - 1))
                tasks, pfrac, dcnt = simulate_s_exposure_flexible(
                    N=N,
                    re_register_interval=interval,
                    num_ds=NUM_DS,
                    frac_entry=FRAC_ENTRY,
                    frac_s=FRAC_S,
                    dirichlet_alpha=DIRICHLET_ALPHA,
                    rng=run_rng,
                )
                tasks_list.append(tasks)
                peers_list.append(pfrac)
                ds_list.append(dcnt)

            results[strategy_name]["tasks"].append(float(np.nanmedian(tasks_list)))
            results[strategy_name]["peers"].append(float(np.nanmedian(peers_list)))
            results[strategy_name]["ds"].append(float(np.nanmedian(ds_list)))

    # -------------------------
    # Plot Figure 3a: Safety Window (Tasks before repeat)
    # -------------------------
    plt.figure(figsize=(8, 6))

    # Plot theoretical bound
    plt.plot(NETWORK_SIZES, theoretical_bounds,
             'k--', linewidth=2.5, label='Theoretical Upper Bound\n(Birthday Paradox)',
             alpha=0.7, zorder=10)

    # Plot each strategy
    for strategy_name, strategy_config in STRATEGIES.items():
        plt.plot(NETWORK_SIZES,
                 results[strategy_name]["tasks"],
                 marker=strategy_config["marker"],
                 linestyle=strategy_config["linestyle"],
                 linewidth=2.0,
                 markersize=8,
                 label=strategy_config["label"])

    plt.xlabel("Network Size (N)", fontsize=13)
    plt.ylabel("Tasks Before First Peer Repeat", fontsize=13)
    plt.title("Fig 3a: S-Relay Safety Window Under Different Re-registration Strategies",
              fontsize=14, fontweight='bold')
    plt.grid(True, linestyle=":", linewidth=0.8, alpha=0.6)
    plt.legend(fontsize=10, loc='upper left')
    plt.tight_layout()
    plt.savefig(OUT_FIG3A, dpi=300)
    plt.close()
    print(f"Saved: {OUT_FIG3A}")
    export_fig3a_csv(NETWORK_SIZES, theoretical_bounds, results, OUT_FIG3A, OUT_CSV_DIR)

    # -------------------------
    # Plot Figure 3b: Safety vs Cost Trade-off (DS diversity)
    # -------------------------
    plt.figure(figsize=(8, 6))

    for strategy_name, strategy_config in STRATEGIES.items():
        plt.plot(NETWORK_SIZES,
                 results[strategy_name]["ds"],
                 marker=strategy_config["marker"],
                 linestyle=strategy_config["linestyle"],
                 linewidth=2.0,
                 markersize=8,
                 label=strategy_config["label"])

    plt.xlabel("Network Size (N)", fontsize=13)
    plt.ylabel("Unique Directory Servers Used\n(Before First Repeat)", fontsize=13)
    plt.title("Fig 3b: Operational Cost vs Safety Trade-off",
              fontsize=14, fontweight='bold')
    plt.grid(True, linestyle=":", linewidth=0.8, alpha=0.6)
    plt.legend(fontsize=10, loc='upper left')

    # Add annotation explaining the trade-off
    plt.text(0.98, 0.05,
             'Higher DS diversity → Better anonymity\nbut higher operational overhead',
             transform=plt.gca().transAxes,
             fontsize=9,
             verticalalignment='bottom',
             horizontalalignment='right',
             bbox=dict(boxstyle='round', facecolor='wheat', alpha=0.3))

    plt.tight_layout()
    plt.savefig(OUT_FIG3B, dpi=300)
    plt.close()
    print(f"Saved: {OUT_FIG3B}")
    export_fig3b_csv(NETWORK_SIZES, results, OUT_FIG3B, OUT_CSV_DIR)

    # -------------------------
    # Print summary statistics
    # -------------------------
    print("\n" + "=" * 70)
    print("EXPERIMENT 3 SUMMARY: Safety Lower Bounds")
    print("=" * 70)

    for i, N in enumerate(NETWORK_SIZES):
        print(f"\nNetwork Size: {N} nodes")
        print(f"  Theoretical upper bound: {theoretical_bounds[i]:.1f} tasks")
        print("-" * 60)

        for strategy_name, strategy_config in STRATEGIES.items():
            tasks = results[strategy_name]["tasks"][i]
            ds_count = results[strategy_name]["ds"][i]
            efficiency = (tasks / theoretical_bounds[i]) * 100 if theoretical_bounds[i] > 0 else 0

            print(f"  {strategy_config['label']:35s}: "
                  f"{tasks:6.1f} tasks ({efficiency:5.1f}% of theory), "
                  f"{ds_count:4.1f} DSs")

    print("\n" + "=" * 70)
    print("KEY INSIGHTS:")
    print("  • More frequent re-registration extends safety window")
    print("  • Trade-off: safety window length vs DS diversity (overhead)")
    print("  • Theoretical bound assumes uniform peer selection (optimistic)")
    print("  • Real performance affected by network structure and DS distribution")
    print("=" * 70)


if __name__ == "__main__":
    run()