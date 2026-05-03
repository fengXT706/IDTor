import numpy as np
import pandas as pd
import matplotlib.pyplot as plt
from networks.tor import TorNetwork
from networks.i2p import I2PNetwork
from networks.cloudnet import CloudNetNetwork
from networks.idtor import IDTorNetwork
from validators.protocol_validator import ProtocolValidator


def run_comparative_experiment(num_trials=1000):
    """
    运行完整的对比实验

    返回:
    1. 性能对比表格 (Table II)
    2. 协议验证报告
    3. 可视化图表
    """

    print("=" * 60)
    print("IDTor vs Tor/I2P/CloudNet Comparative Experiment")
    print("=" * 60)
    print(f"Running {num_trials} trials for each network...\n")

    # 初始化网络
    networks = {
        'Tor': TorNetwork(),
        'I2P': I2PNetwork(),
        'CloudNet': CloudNetNetwork(),
        'IDTor': IDTorNetwork()
    }

    # 存储结果
    results = {}

    # 运行实验
    for name, network in networks.items():
        print(f"Testing {name}...")

        # 电路建立时间
        circuit_times = []
        id_resolution_times = []
        successes = 0

        for trial in range(num_trials):
            if name == 'I2P':
                result = network.build_tunnel_pair()
                if result['success']:
                    circuit_times.append(result['total_time'])
                    id_resolution_times.append(result.get('netdb_lookup_time', 0))
                    successes += 1
            else:
                result = network.build_circuit()
                if result['success']:
                    circuit_times.append(result['total_time'])
                    id_resolution_times.append(result.get('id_resolution_time', 0))
                    successes += 1

        # 吞吐量测试
        bandwidth_samples = [network.measure_throughput() for _ in range(100)]

        # 汇总结果
        results[name] = {
            'avg_time': np.mean(circuit_times),
            'std_time': np.std(circuit_times),
            'avg_id_resolution': np.mean(id_resolution_times) * 1000,  # 转为ms
            'avg_bandwidth': np.mean(bandwidth_samples),
            'success_rate': successes / num_trials,
            'raw_times': circuit_times,
            'last_result': result  # 用于协议验证
        }

        print(f"  Avg Circuit Time: {results[name]['avg_time']:.3f}s")
        print(f"  Avg ID Resolution: {results[name]['avg_id_resolution']:.2f}ms")
        print(f"  Avg Bandwidth: {results[name]['avg_bandwidth']:.1f} Mbps")
        print(f"  Success Rate: {results[name]['success_rate']:.2%}\n")

    # 生成Table II
    print("\n" + "=" * 60)
    print("TABLE II: PERFORMANCE COMPARISON")
    print("=" * 60)

    df = pd.DataFrame({
        'System': list(results.keys()),
        'ID Resolution Latency (ms)': [results[k]['avg_id_resolution'] for k in results],
        'Circuit Est. Time (s)': [f"{results[k]['avg_time']:.2f}" for k in results],
        'Throughput (Mbps)': [f"{results[k]['avg_bandwidth']:.1f}" for k in results],
        'Success Rate': [f"{results[k]['success_rate']:.2%}" for k in results]
    })

    print(df.to_string(index=False))
    df.to_csv('results/performance_comparison.csv', index=False)
    print("\nTable saved to: results/performance_comparison.csv")

    # 协议验证
    print("\n" + "=" * 60)
    print("PROTOCOL VALIDATION REPORT")
    print("=" * 60)

    validator = ProtocolValidator()

    for name in results:
        print(f"\n{name} Validation:")

        # Layer 1: 协议保真度
        fidelity = validator.layer1_protocol_fidelity(
            name,
            results[name]['last_result']
        )
        print(f"  Protocol Fidelity: {fidelity['status']} ({fidelity['fidelity_score']:.1%})")

        # Layer 2: 参数验证
        param_validation = validator.layer2_parameter_validation(
            name,
            {'avg_circuit_time': results[name]['avg_time'],
             'avg_tunnel_time': results[name]['avg_time']}
        )
        print(f"  Parameter Validation: {param_validation['status']} "
              f"(deviation: {param_validation['deviation_percent']:.1f}%)")

    # Layer 3: 交叉验证
    cross_check = validator.layer3_result_cross_check(results)
    print(f"\nCross-Validation: {cross_check['overall_status']} "
          f"(pass rate: {cross_check['pass_rate']:.0%})")

    for check_name, status in cross_check['checks']:
        print(f"  - {check_name}: {status}")

    # 可视化
    plot_results(results)

    return results, df


def plot_results(results):
    """生成对比图表"""
    fig, axes = plt.subplots(1, 3, figsize=(15, 5))

    systems = list(results.keys())

    # 图1: 电路建立时间
    times = [results[s]['avg_time'] for s in systems]
    stds = [results[s]['std_time'] for s in systems]
    axes[0].bar(systems, times, yerr=stds, capsize=5, alpha=0.7)
    axes[0].set_ylabel('Circuit Build Time (s)')
    axes[0].set_title('Circuit Establishment Latency')
    axes[0].grid(axis='y', alpha=0.3)

    # 图2: ID解析延迟
    id_times = [results[s]['avg_id_resolution'] for s in systems]
    axes[1].bar(systems, id_times, alpha=0.7, color='orange')
    axes[1].set_ylabel('ID Resolution Latency (ms)')
    axes[1].set_title('Identifier Resolution Overhead')
    axes[1].grid(axis='y', alpha=0.3)

    # 图3: 吞吐量
    bandwidths = [results[s]['avg_bandwidth'] for s in systems]
    axes[2].bar(systems, bandwidths, alpha=0.7, color='green')
    axes[2].set_ylabel('Throughput (Mbps)')
    axes[2].set_title('Data Plane Performance')
    axes[2].grid(axis='y', alpha=0.3)

    plt.tight_layout()
    plt.savefig('results/comparison_plots.png', dpi=300)
    print("\nPlots saved to: results/comparison_plots.png")
    plt.show()


if __name__ == '__main__':
    # 创建结果目录
    import os

    os.makedirs('results', exist_ok=True)

    # 运行实验
    results, table = run_comparative_experiment(num_trials=1000)

    print("\n" + "=" * 60)
    print("Experiment completed successfully!")
    print("=" * 60)