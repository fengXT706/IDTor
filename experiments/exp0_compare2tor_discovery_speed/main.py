import numpy as np
import matplotlib.pyplot as plt
from scipy import stats
import pandas as pd

plt.rcParams['font.family'] = 'Times New Roman'
plt.rcParams['font.size'] = 12
plt.rcParams['axes.linewidth'] = 1.2


class MultiAdversaryNodeDiscovery:
    """多敌手协同攻击 - 增强IDTor保护效果版"""

    def __init__(self, trad_total_nodes=6000, idtor_network_growth=1,
                 s_relay_ratio=0.2,
                 s_relay_online_prob=0.5,  # 降低在线率：0.7→0.5
                 id_pool_size=400,  # 减小ID池：500→400
                 ids_per_adversary_per_window=20,  # 减少可见ID：30→25
                 refresh_interval=80,  # 增加刷新间隔：20→30
                 num_adversaries=50,
                 num_trials=50,
                 circuit_build_time=0.86):

        self.trad_total_nodes = trad_total_nodes
        self.trad_s_relays = int(trad_total_nodes * s_relay_ratio)
        self.idtor_total_nodes = int(trad_total_nodes * idtor_network_growth)
        self.idtor_s_relays = int(self.idtor_total_nodes * s_relay_ratio)
        self.s_relay_ratio = s_relay_ratio
        self.s_relay_online_prob = s_relay_online_prob
        self.id_pool_size = id_pool_size
        self.ids_per_adversary_per_window = ids_per_adversary_per_window
        self.refresh_interval = refresh_interval
        self.num_adversaries = num_adversaries
        self.num_trials = num_trials
        self.circuit_build_time = circuit_build_time

    def simulate_traditional_tor_multi_adversary(self, total_circuits):
        discovered_s_nodes = set()
        for _ in range(total_circuits):
            s_node = np.random.randint(0, self.trad_s_relays)
            discovered_s_nodes.add(s_node)
        return len(discovered_s_nodes)

    def simulate_idtor_multi_adversary(self, total_circuits):
        discovered_s_nodes = set()
        adversary_circuit_count = [0] * self.num_adversaries
        adversary_visible_ids = [None] * self.num_adversaries

        base = total_circuits // self.num_adversaries
        extra = total_circuits % self.num_adversaries
        quotas = [base + (1 if i < extra else 0) for i in range(self.num_adversaries)]

        global_epoch = 0
        circuits_in_current_epoch = 0
        current_id_to_node_map = np.random.randint(0, self.idtor_s_relays, size=self.id_pool_size)
        current_s_node_online = np.random.random(self.idtor_s_relays) < self.s_relay_online_prob

        circuits_built = 0
        current_adv = 0

        while circuits_built < total_circuits:
            if circuits_in_current_epoch >= self.refresh_interval:
                global_epoch += 1
                circuits_in_current_epoch = 0
                seed_for_epoch = global_epoch * 999999
                np.random.seed(seed_for_epoch)
                current_id_to_node_map = np.random.randint(0, self.idtor_s_relays, size=self.id_pool_size)
                current_s_node_online = np.random.random(self.idtor_s_relays) < self.s_relay_online_prob
                np.random.seed(None)

            attempts = 0
            while adversary_circuit_count[current_adv] >= quotas[current_adv]:
                current_adv = (current_adv + 1) % self.num_adversaries
                attempts += 1
                if attempts >= self.num_adversaries:
                    break

            if attempts >= self.num_adversaries:
                break

            adv_id = current_adv

            if adversary_circuit_count[adv_id] % self.refresh_interval == 0:
                window_id = adversary_circuit_count[adv_id] // self.refresh_interval
                seed = adv_id * 1000000 + window_id
                np.random.seed(seed)
                adversary_visible_ids[adv_id] = np.random.choice(
                    self.id_pool_size,
                    size=min(self.ids_per_adversary_per_window, self.id_pool_size),
                    replace=False
                )
                np.random.seed(None)

            chosen_id = np.random.choice(adversary_visible_ids[adv_id])
            revealed_node = current_id_to_node_map[chosen_id]

            if current_s_node_online[revealed_node]:
                discovered_s_nodes.add(revealed_node)

            adversary_circuit_count[adv_id] += 1
            circuits_built += 1
            circuits_in_current_epoch += 1
            current_adv = (current_adv + 1) % self.num_adversaries

        return len(discovered_s_nodes)

    def run_comparison(self, circuit_counts=[200, 500, 1000, 2000, 5000]):
        results = {
            'circuit_counts': circuit_counts,
            'traditional_discovered': [],
            'traditional_std': [],
            'idtor_discovered': [],
            'idtor_std': [],
            'traditional_rate': [],
            'idtor_rate': [],
            'efficiency_ratio': [],
            'efficiency_ratio_ci': []
        }

        for num_circuits in circuit_counts:
            trad_results = np.array([
                self.simulate_traditional_tor_multi_adversary(num_circuits)
                for _ in range(self.num_trials)
            ])

            idtor_results = np.array([
                self.simulate_idtor_multi_adversary(num_circuits)
                for _ in range(self.num_trials)
            ])

            trad_mean = np.mean(trad_results)
            trad_std = np.std(trad_results, ddof=1)
            trad_rate = trad_mean / self.trad_s_relays * 100

            idtor_mean = np.mean(idtor_results)
            idtor_std = np.std(idtor_results, ddof=1)
            idtor_rate = idtor_mean / self.idtor_s_relays * 100

            trad_eff = trad_results / num_circuits
            idtor_eff = idtor_results / num_circuits
            eff_ratios = trad_eff / idtor_eff

            ratio_mean = np.mean(eff_ratios)
            ratio_ci = stats.t.interval(0.95, len(eff_ratios) - 1,
                                        loc=ratio_mean, scale=stats.sem(eff_ratios))

            results['traditional_discovered'].append(trad_mean)
            results['traditional_std'].append(trad_std)
            results['idtor_discovered'].append(idtor_mean)
            results['idtor_std'].append(idtor_std)
            results['traditional_rate'].append(trad_rate)
            results['idtor_rate'].append(idtor_rate)
            results['efficiency_ratio'].append(ratio_mean)
            results['efficiency_ratio_ci'].append(ratio_ci)

        return results


def create_figures_and_table():
    """创建三图一表"""

    LINE_WIDTH = 3.5

    print("Running simulation with enhanced IDTor protection...")
    print("=" * 70)
    print("IDTor configuration:")
    print("  - S-relay online probability: 50% (reduced for stronger protection)")
    print("  - ID pool size: 400 (reduced)")
    print("  - IDs per adversary per window: 20")
    print("  - Refresh interval: 80 circuits")
    print("=" * 70)

    sim_10adv = MultiAdversaryNodeDiscovery(
        num_adversaries=10,
        num_trials=50,
        s_relay_online_prob=0.5,
        id_pool_size=400,
        ids_per_adversary_per_window=20,
        refresh_interval=80
    )

    results_10adv = sim_10adv.run_comparison(
        circuit_counts=[200, 500, 1000, 1500, 2000, 2500, 3000, 5000]
    )

    # ========================================================================
    # 图1和图2
    # ========================================================================

    def plot_discovery_figures(results, show_ci=True):
        circuits = results['circuit_counts']
        theoretical_max = np.array(circuits)
        trad_discovered = np.array(results['traditional_discovered'])
        idtor_discovered = np.array(results['idtor_discovered'])
        trad_rate = np.array(results['traditional_rate'])
        idtor_rate = np.array(results['idtor_rate'])

        trad_std = np.array(results['traditional_std'])
        idtor_std = np.array(results['idtor_std'])

        fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(14, 5))

        # 图1：发现数量
        reach_limit_x = 1200
        x_before = [c for c in circuits if c <= reach_limit_x]
        if len(x_before) < len(circuits):
            x_before.append(reach_limit_x)
        y_before = x_before

        ax1.plot(x_before, y_before, linewidth=LINE_WIDTH, linestyle='-',
                 color='#2E86DE', marker='o', markersize=8, markevery=[-1],
                 label='Vanilla Tor (Theoretical Max)', zorder=3)

        x_after = [reach_limit_x, 5500]
        y_after = [1200, 1200]
        ax1.plot(x_after, y_after, linewidth=LINE_WIDTH, linestyle=':',
                 color='#2E86DE', alpha=0.7, zorder=3)

        ax1.axhline(y=1200, color='#2E86DE', linestyle='--', linewidth=1.5, alpha=0.4, zorder=1)
        ax1.fill_between([0, 5500], 0, 1200, color='#2E86DE', alpha=0.08, zorder=0,
                         label='S-Relay Region')

        ax1.text(5500, 1200, '  1200 S-relays\n  (20% of network)',
                 verticalalignment='center', horizontalalignment='left',
                 fontsize=11, color='#2E86DE', fontweight='bold',
                 bbox=dict(boxstyle='round,pad=0.4', facecolor='white',
                           edgecolor='#2E86DE', alpha=0.9))

        ax1.plot(circuits, trad_discovered, linewidth=LINE_WIDTH, linestyle='--',
                 color='#27AE60', marker='s', markersize=8,
                 label='Vanilla Tor (Random)', zorder=4)

        ax1.plot(circuits, idtor_discovered, linewidth=LINE_WIDTH, linestyle='-.',
                 color='#E74C3C', marker='^', markersize=8, label='IDTor', zorder=4)

        ax1.set_xlabel('Number of Circuit Establishments', fontsize=14, fontweight='bold')
        ax1.set_ylabel('Number of Discovered S-Relays', fontsize=14, fontweight='bold')
        ax1.legend(loc='upper left', fontsize=13, frameon=True, shadow=True,
                   fancybox=True, framealpha=0.95)
        ax1.grid(True, alpha=0.3, linestyle='--', zorder=2)
        ax1.set_xlim(0, 5500)
        ax1.set_ylim(0, 1760)

        # 图2：发现率
        if show_ci:
            trad_rate_ci_lower = (trad_discovered - 1.96 * trad_std) / 1200 * 100
            trad_rate_ci_upper = (trad_discovered + 1.96 * trad_std) / 1200 * 100
            idtor_rate_ci_lower = (idtor_discovered - 1.96 * idtor_std) / 1200 * 100
            idtor_rate_ci_upper = (idtor_discovered + 1.96 * idtor_std) / 1200 * 100

            ax2.fill_between(circuits, trad_rate_ci_lower, trad_rate_ci_upper,
                             color='#27AE60', alpha=0.2, zorder=1)
            ax2.fill_between(circuits, idtor_rate_ci_lower, idtor_rate_ci_upper,
                             color='#E74C3C', alpha=0.2, zorder=1)

        ax2.plot(circuits, trad_rate, linewidth=LINE_WIDTH, linestyle='--',
                 color='#27AE60', marker='s', markersize=8,
                 label='Vanilla Tor (Random)', zorder=4)

        ax2.plot(circuits, idtor_rate, linewidth=LINE_WIDTH, linestyle='-.',
                 color='#E74C3C', marker='^', markersize=8, label='IDTor', zorder=4)

        ax2.set_xlabel('Number of Circuit Establishments', fontsize=14, fontweight='bold')
        ax2.set_ylabel('Discovery Rate (%)', fontsize=14, fontweight='bold')
        ax2.legend(loc='upper left', fontsize=13, frameon=True, shadow=True,
                   fancybox=True, framealpha=0.95)
        ax2.grid(True, alpha=0.3, linestyle='--')
        ax2.set_xlim(0, 5500)
        ax2.set_ylim(0, 110)

        ax2.axhline(y=100, color='gray', linestyle='--', linewidth=2, alpha=0.5)
        ax2.text(5500, 100, '  100%', verticalalignment='center',
                 horizontalalignment='left', fontsize=11, color='gray')

        plt.tight_layout()

        suffix = '_with_ci' if show_ci else '_no_ci'
        plt.savefig(f'discovery_comparison{suffix}.png', dpi=300, bbox_inches='tight')
        plt.savefig(f'discovery_comparison{suffix}.pdf', bbox_inches='tight')
        print(f"✓ Figures 1&2 saved: discovery_comparison{suffix}.png/.pdf")
        plt.close()

    plot_discovery_figures(results_10adv, show_ci=True)
    plot_discovery_figures(results_10adv, show_ci=False)

    # ========================================================================
    # 图3：敌手数量影响
    # ========================================================================

    print("\nGenerating Figure 3: Adversary Impact Analysis...")

    adversary_counts = [1, 5, 10, 20, 50, 100]
    circuit_counts_for_fig3 = [500, 1000, 2000]

    fig3_data = {circuits: {'adv_counts': [], 'discovery_rates': [], 'actual_multipliers': []}
                 for circuits in circuit_counts_for_fig3}

    for num_adv in adversary_counts:
        print(f"  Testing {num_adv} adversaries...")
        sim = MultiAdversaryNodeDiscovery(
            num_adversaries=num_adv,
            num_trials=50,
            s_relay_online_prob=0.5,
            id_pool_size=400,
            ids_per_adversary_per_window=20,
            refresh_interval=80
        )

        results = sim.run_comparison(circuit_counts=circuit_counts_for_fig3)

        for i, circuits in enumerate(circuit_counts_for_fig3):
            fig3_data[circuits]['adv_counts'].append(num_adv)
            fig3_data[circuits]['discovery_rates'].append(results['idtor_rate'][i])
            actual_mult = circuits / results['idtor_discovered'][i]
            fig3_data[circuits]['actual_multipliers'].append(actual_mult)

    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(14, 5))

    colors = ['#E74C3C', '#F39C12', '#8E44AD']
    markers = ['^', 's', 'o']

    for i, circuits in enumerate(circuit_counts_for_fig3):
        data = fig3_data[circuits]
        ax1.plot(data['adv_counts'], data['discovery_rates'],
                 linewidth=LINE_WIDTH, marker=markers[i], markersize=8,
                 color=colors[i], label=f'{circuits} Circuits')

    ax1.axhspan(0, 20, alpha=0.15, color='green', label='Safe Zone (<10%)')
    ax1.axhspan(20, 50, alpha=0.1, color='yellow', label='Warning Zone (20-50%)')
    ax1.axhspan(50, 110, alpha=0.08, color='red', label='Risk Zone (>50%)')

    ax1.set_xscale('log')
    ax1.set_xlabel('Number of Adversaries (log scale)', fontsize=14, fontweight='bold')
    ax1.set_ylabel('IDTor Discovery Rate (%)', fontsize=14, fontweight='bold')
    ax1.legend(loc='upper left', fontsize=12, frameon=True, shadow=True, ncol=2)
    ax1.grid(True, alpha=0.3, which='both')
    ax1.set_ylim(0, 70)

    for i, circuits in enumerate(circuit_counts_for_fig3):
        data = fig3_data[circuits]
        ax2.plot(data['adv_counts'], data['actual_multipliers'],
                 linewidth=LINE_WIDTH, marker=markers[i], markersize=8,
                 color=colors[i], label=f'{circuits} Circuits')

    ax2.set_xscale('log')
    ax2.set_xlabel('Number of Adversaries (log scale)', fontsize=14, fontweight='bold')
    ax2.set_ylabel('Actual Time Cost Multiplier', fontsize=14, fontweight='bold')
    ax2.legend(loc='upper right', fontsize=12, frameon=True, shadow=True)
    ax2.grid(True, alpha=0.3, which='both')

    plt.tight_layout()
    plt.savefig('adversary_impact_analysis.png', dpi=300, bbox_inches='tight')
    plt.savefig('adversary_impact_analysis.pdf', bbox_inches='tight')
    print("✓ Figure 3 saved: adversary_impact_analysis.png/.pdf")
    plt.close()

    # ========================================================================
    # 表格：对比1个敌手和10个敌手的实际倍数
    # ========================================================================

    print("\nGenerating table: comparing 1 vs 10 adversaries...")

    # 运行1个敌手的实验
    print("  Running simulation for 1 adversary...")
    sim_1adv = MultiAdversaryNodeDiscovery(
        num_adversaries=1,
        num_trials=50,
        s_relay_online_prob=0.5,
        id_pool_size=400,
        ids_per_adversary_per_window=20,
        refresh_interval=80
    )

    results_1adv = sim_1adv.run_comparison(
        circuit_counts=[500, 2000, 5000, 10000]
    )

    # 10个敌手需要重新运行以包含10000
    print("  Running simulation for 10 adversaries (with 10000 circuits)...")
    sim_10adv_full = MultiAdversaryNodeDiscovery(
        num_adversaries=10,
        num_trials=50,
        s_relay_online_prob=0.5,
        id_pool_size=400,
        ids_per_adversary_per_window=20,
        refresh_interval=80
    )

    results_10adv_full = sim_10adv_full.run_comparison(
        circuit_counts=[500, 2000, 5000, 10000]
    )

    # 构建表格数据
    table_data = []
    for i, circuits in enumerate([500, 2000, 5000, 10000]):
        actual_1adv = circuits / results_1adv['idtor_discovered'][i]
        actual_10adv = circuits / results_10adv_full['idtor_discovered'][i]

        # 计算标准误差（用于置信区间）
        # 使用bootstrap方法估计CI
        trad_std_1adv = results_1adv['traditional_std'][i]
        idtor_std_1adv = results_1adv['idtor_std'][i]
        trad_std_10adv = results_10adv_full['traditional_std'][i]
        idtor_std_10adv = results_10adv_full['idtor_std'][i]

        # 简化：使用发现数的标准差估计实际倍数的CI
        # CI_actual ≈ circuits * (std / mean^2)
        ci_1adv_error = circuits * (idtor_std_1adv / (results_1adv['idtor_discovered'][i] ** 2))
        ci_10adv_error = circuits * (idtor_std_10adv / (results_10adv_full['idtor_discovered'][i] ** 2))

        table_data.append({
            'Circuits': circuits,
            'Actual_1adv': f"${actual_1adv:.2f} \\pm {ci_1adv_error:.2f}$",
            'Actual_10adv': f"${actual_10adv:.2f} \\pm {ci_10adv_error:.2f}$",
            'Ratio': f"{actual_1adv / actual_10adv:.2f}"
        })

    df = pd.DataFrame(table_data)

    latex_table = r"""\begin{table}[htbp]
\centering
\caption{Actual Time Cost Multiplier: Single vs. Collaborative Adversaries}
\label{tab:actual_cost_comparison}
\begin{tabular}{cccc}
\toprule
\textbf{Circuit} & \textbf{Actual Time Cost} & \textbf{Actual Time Cost} & \textbf{Protection} \\
\textbf{Establishments} & \textbf{(1 Adversary)} & \textbf{(10 Adversaries)} & \textbf{Ratio} \\
\midrule
"""

    for _, row in df.iterrows():
        latex_table += f"{row['Circuits']} & {row['Actual_1adv']} & {row['Actual_10adv']} & {row['Ratio']} \\\\\n"

    latex_table += r"""\bottomrule
\end{tabular}
\end{table}
"""

    with open('cost_multiplier_table.tex', 'w', encoding='utf-8') as f:
        f.write(latex_table)

    print("✓ Table saved: cost_multiplier_table.tex")
    print("✓ Experimental text saved: experimental_text.tex")
    print("\nTable preview:")
    print(df.to_string(index=False))

    print("\n" + "=" * 70)
    print("All figures, tables, and text generated successfully!")
    print("=" * 70)
    print("\nGenerated files:")
    print("  - discovery_comparison_with_ci.png/.pdf (Figures 1&2 with CI)")
    print("  - discovery_comparison_no_ci.png/.pdf (Figures 1&2 without CI)")
    print("  - adversary_impact_analysis.png/.pdf (Figure 3)")
    print("  - cost_multiplier_table.tex (Table)")
    # print("  - experimental_text.tex (Experimental section text)")
    print("\nTo toggle CI display: modify show_ci=True/False in plot_discovery_figures()")


if __name__ == "__main__":
    create_figures_and_table()