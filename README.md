# IDTor Simulation Artifact

This repository contains the simulation artifact for **IDTor**, an identifier-based anonymous communication system designed to reduce the IP exposure of volunteer relays.

The artifact provides the simulation code and experiment scripts used to reproduce the simulation-based evaluation in the paper, including relay-discovery analysis, adversarial probing experiments, coalition-size sensitivity, S-relay safety-window analysis, and circuit-establishment latency comparison.

## Repository Structure

```text
idtor_artifact/
├── README.md
├── requirements.txt
├── .gitignore
├── main.py
├── configs/
│   └── default.yaml
├── src/
│   └── idtor_sim/
│       ├── __init__.py
│       ├── topo.py
│       ├── simulator.py
│       ├── adversary.py
│       ├── metrics.py
│       └── plotting.py
├── experiments/
│   ├── exp0_compare2tor_discovery_speed/
│   │   └── main.py
│   ├── exp1_network_scale/
│   │   └── main.py
│   ├── exp2_security_bound/
│   │   └── main.py
│   ├── exp3_srelay_behavior_comparison/
│   │   └── main.py
│   └── exp4_latency_comparison/
│       └── main.py
├── data/
│   ├── G.edgelist
│   ├── G.graphml
│   └── availability_vs_k.csv
└── results/
    └── expected/
```

## Artifact Scope

This artifact is intended to reproduce the main simulation results reported in the evaluation section of the paper.

The artifact covers:

- Tor-style relay discovery baseline;
- IDTor relay discovery under identifier-based routing;
- S-relay discovery rate under different probing budgets;
- adversary coalition-size sensitivity;
- actual time-cost multiplier analysis;
- discovery time under partial directory views and different network scales;
- discovery rate under different malicious relay fractions;
- S-relay safety-window analysis under different re-registration strategies;
- circuit-establishment latency and identifier-resolution overhead.

The artifact does **not** include the internal engineering prototype, deployment scripts, private server configurations, or any live anonymity-network deployment environment.

## Requirements

Python 3.10 or later is recommended.

Install the required Python packages with:

```bash
pip install -r requirements.txt
```

The expected dependencies are:

```text
numpy
pandas
matplotlib
scipy
networkx
pyyaml
```

## One-Click Reproduction

The root-level `main.py` script runs all configured experiment modules.

From the repository root, run:

```bash
python main.py
```

This command sequentially executes the experiment entry scripts under `experiments/`.

## List Available Experiments

To check whether all configured experiment entries are available, run:

```bash
python main.py --list
```

Expected output should show the following experiment groups:

```text
exp0 | exp0_compare2tor_discovery_speed
exp1 | exp1_network_scale
exp2 | exp2_security_bound
exp3 | exp3_srelay_behavior_comparison
exp4 | exp4_latency_comparison
```

## Run Selected Experiments

To run only selected experiments:

```bash
python main.py --only exp0 exp2 exp4
```

To skip selected experiments:

```bash
python main.py --skip exp4
```

To continue running later experiments even if one experiment fails:

```bash
python main.py --continue-on-error
```

## Individual Experiment Execution

Each experiment can also be executed independently.

For example:

```bash
cd experiments/exp0_compare2tor_discovery_speed
python main.py
```

or:

```bash
cd experiments/exp4_latency_comparison
python main.py
```

This is useful when debugging or regenerating a single figure or table.

## Experiment Descriptions

### Experiment 0: Tor Baseline vs IDTor Discovery and Adversary Scaling

Directory:

```text
experiments/exp0_compare2tor_discovery_speed/
```

This experiment compares S-relay discovery under three settings: a Tor-style theoretical maximum baseline, a Tor-style random discovery baseline, and IDTor under restricted identifier visibility, epoch-based remapping, and S-relay churn. It also evaluates how discovery changes with the number of collaborating adversaries and generates an actual time-cost multiplier table for single and collaborative adversaries.

Typical outputs include:

```text
discovery_comparison_with_ci.png
discovery_comparison_with_ci.pdf
discovery_comparison_no_ci.png
discovery_comparison_no_ci.pdf
adversary_impact_analysis.png
adversary_impact_analysis.pdf
cost_multiplier_table.tex
```

### Experiment 1: Discovery Time under Network Scale and Partial Directory Views

Directory:

```text
experiments/exp1_network_scale/
```

This experiment evaluates the normalized probing time required to reach target discovery coverage under the IDTor partial-view directory model. It reports the time to discover 30%, 50%, and 80% of all relays and S-relays as the network size changes. It also studies sensitivity to directory load skew and the number of directory servers.

Typical outputs include:

```text
Fig1_main_with_S.png
Fig1A_load_skew_with_S.png
Fig1B_num_ds_with_S.png
csv/Fig1_main_with_S.csv
csv/Fig1A_load_skew_with_S.csv
csv/Fig1B_num_ds_with_S.csv
```

### Experiment 2: Discovery Rate versus Malicious Relay Fraction

Directory:

```text
experiments/exp2_security_bound/
```

This experiment studies how relay discovery changes as the malicious relay fraction increases. It reports both overall non-entry relay discovery and S-relay discovery under a fixed-size IDTor network. The experiment includes a single-round setting and a cumulative setting that runs until the discovery rate stabilizes. The figures mark safe, warning, and critical exposure regions using configurable discovery thresholds.

Typical outputs include:

```text
Fig2a_single_round_discovery_enhanced.png
Fig2b_multi_round_cumulative_enhanced.png
csv/Fig2a_single_round_discovery_enhanced.csv
csv/Fig2b_multi_round_cumulative_enhanced.csv
```

### Experiment 3: S-Relay Safety Window under Re-registration Strategies

Directory:

```text
experiments/exp3_srelay_behavior_comparison/
```

This experiment evaluates the safety window of a privacy-sensitive S-relay under different re-registration strategies. The safety window is measured as the number of tasks completed before the first repeated peer appears. The experiment compares persistent registration, moderate re-registration, cautious re-registration, and per-task re-registration, and uses a birthday-paradox-style theoretical bound as a reference.

Typical outputs include:

```text
Fig3a_safety_window.png
Fig3b_safety_lower_bound.png
csv/Fig3a_safety_window.csv
csv/Fig3b_safety_lower_bound.csv
```

### Experiment 4: Comparative Performance and Protocol Validation

Directory:

```text
experiments/exp4_latency_comparison/
```

This experiment compares the simulated performance of Tor, I2P, CloudNet, and IDTor. It measures circuit or tunnel establishment time, identifier or network-database resolution latency, throughput, success rate, and protocol-validation results. This experiment is used to quantify the protocol-level overhead introduced by IDTor's on-demand identifier resolution.

CloudNet is included as an additional comparison baseline in the artifact. Depending on the paper version, the main text may report only the systems directly used in the final performance table.

Typical outputs include:

```text
results/performance_comparison.csv
results/comparison_plots.png
```

## Outputs

Generated outputs are written to the corresponding experiment directories. Depending on the experiment, outputs may appear under:

```text
experiments/exp0_compare2tor_discovery_speed/
experiments/exp1_network_scale/csv/
experiments/exp2_security_bound/csv/
experiments/exp3_srelay_behavior_comparison/csv/
experiments/exp4_latency_comparison/results/
```

The main output types are:

```text
.csv   raw or summarized numerical results
.png   generated figures
.pdf   publication-quality figures
.tex   generated LaTeX tables
```

## Data

The artifact uses synthetic simulation data and generated topology files.

The included data files are:

```text
data/G.edgelist
data/G.graphml
data/availability_vs_k.csv
```

These files are used as simulation inputs or auxiliary topology data. The artifact does not contain real Tor traffic, real relay IP addresses, user data, or human-subject data.

## Configuration

The artifact includes:

```text
configs/default.yaml
```

This file records the default parameter settings used by the artifact. However, several experiment scripts are self-contained and define their parameters at the beginning of each `main.py` file for reproducibility and ease of review. When reproducing a specific figure, please check the corresponding experiment script for the exact parameter values used by that experiment.

Common parameters include:

```text
number of relays
S-relay ratio
number of directory servers
ID pool size
mapping refresh window
adversary coalition size
probing budget
relay online probability
malicious relay fraction
re-registration strategy
latency parameters
```

## Reproducibility Notes

The simulations are stochastic. Some scripts use random sampling to model relay selection, relay availability, directory assignment, adversarial probing, malicious relay placement, or re-registration behavior.

Several experiments use fixed random seeds inside the corresponding `main.py` files. Small numerical differences may occur across Python versions, dependency versions, or operating systems. The main expected result is the reproduction of the same qualitative trends and comparable quantitative ranges.

## Troubleshooting

### 1. `ModuleNotFoundError`

If Python cannot find local modules, run the command from the repository root:

```bash
python main.py
```

Do not run the root-level `main.py` from another working directory.

### 2. Missing experiment entry

If `python main.py --list` reports a missing entry, check whether the corresponding experiment directory contains a `main.py`.

Each experiment directory should contain its own entry script:

```text
experiments/<experiment_name>/main.py
```

### 3. Missing output figures

Some experiment scripts generate outputs only after their internal simulation completes. Check the corresponding experiment folder for generated `.png`, `.pdf`, `.csv`, or `.tex` files.

### 4. Matplotlib font or cache warnings

Some systems may show Matplotlib font-cache warnings. These warnings usually do not affect the simulation results.


```python
import os
import csv
```

## Anonymity and Review Notes

This artifact is prepared for anonymous review.

It should not contain:

```text
author names
institution names
email addresses
private GitHub usernames
local absolute paths
API keys
server addresses
internal deployment credentials
```

Before submitting the artifact through an anonymous repository service, please check the repository for identity-related strings and local paths.

## License

This artifact is released for academic review and reproducibility purposes.

A formal license can be added if the artifact is later made public after the review process.
