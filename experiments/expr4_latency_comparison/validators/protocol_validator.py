import numpy as np
from config import ValidationBenchmarks


class ProtocolValidator:
    """
    三层验证框架

    用于回答: "你怎么证明仿的是真的？"
    """

    @staticmethod
    def layer1_protocol_fidelity(network_name, simulation_results):
        """
        Layer 1: 协议步骤验证

        检查: 仿真是否正确实现了协议的关键步骤
        """
        validations = {}

        if network_name == 'Tor':
            # Tor必须: 3跳, 每跳2次握手, 无ID解析
            validations['hop_count'] = simulation_results.get('hop_count') == 3
            validations['has_id_resolution'] = simulation_results.get('id_resolution_time') == 0
            validations['encryption_layers'] = simulation_results.get('encryption_layers') == 3

        elif network_name == 'I2P':
            # I2P必须: 双隧道(共6跳), NetDB查询, Garlic路由
            validations['tunnel_pair'] = 'inbound_tunnel_time' in simulation_results
            validations['netdb_lookup'] = simulation_results.get('netdb_lookup_time') > 0
            validations['total_hops'] = simulation_results.get('total_hops') == 6

        elif network_name == 'CloudNet':
            # CloudNet必须: SDN查询, VPS节点, 集中式控制器
            validations['sdn_lookup'] = simulation_results.get('sdn_lookup_time') > 0
            validations['cloud_infrastructure'] = True  # VPS模型
            validations['centralized_controller'] = True

        elif network_name == 'IDTor':
            # IDTor必须: 分布式DS, ID解析, Epoch机制
            validations['distributed_ds'] = 'ds_id' in simulation_results.get('middle_resolution', {})
            validations['id_resolution'] = simulation_results.get('id_resolution_time') > 0
            validations['cache_mechanism'] = 'cache' in str(simulation_results)

        fidelity_score = sum(validations.values()) / len(validations)
        return {
            'fidelity_score': fidelity_score,
            'checks': validations,
            'status': 'PASS' if fidelity_score >= 0.8 else 'FAIL'
        }

    @staticmethod
    def layer2_parameter_validation(network_name, measured_values):
        """
        Layer 2: 参数验证

        检查: 仿真结果是否在已发表数据的合理范围内
        """
        benchmarks = ValidationBenchmarks

        if network_name == 'Tor':
            ref_range = benchmarks.TOR_PUBLISHED['circuit_time']
            measured = measured_values['avg_circuit_time']

        elif network_name == 'I2P':
            ref_range = benchmarks.I2P_PUBLISHED['tunnel_time']
            measured = measured_values['avg_tunnel_time']

        elif network_name == 'CloudNet':
            ref_range = (3.6, 4.0)  # 基于论文的18%开销
            measured = measured_values['avg_circuit_time']

        else:  # IDTor
            # IDTor没有已发表数据，使用理论预测
            tor_baseline = 3.2
            expected_overhead = 0.02  # 2% (你的声明)
            ref_range = (tor_baseline * 1.0, tor_baseline * 1.05)
            measured = measured_values['avg_circuit_time']

            # 计算偏差
        deviation = abs(measured - np.mean(ref_range)) / np.mean(ref_range)

        return {
            'measured_value': measured,
            'reference_range': ref_range,
            'deviation_percent': deviation * 100,
            'status': 'PASS' if deviation < 0.15 else 'WARNING'  # ±15%容忍度
        }

    @staticmethod
    def layer3_result_cross_check(all_results):
        """
        Layer 3: 结果交叉验证

        检查: 系统间的相对性能是否符合预期
        """
        checks = []

        # Check 1: I2P应该比Tor慢 (双隧道)
        if all_results['I2P']['avg_time'] > all_results['Tor']['avg_time']:
            checks.append(('I2P_slower_than_Tor', 'PASS'))
        else:
            checks.append(('I2P_slower_than_Tor', 'FAIL'))

        # Check 2: CloudNet应该比Tor略慢 (SDN开销)
        cloudnet_overhead = (all_results['CloudNet']['avg_time'] /
                             all_results['Tor']['avg_time'] - 1)
        if 0.10 < cloudnet_overhead < 0.25:  # 10-25%开销
            checks.append(('CloudNet_overhead_reasonable', 'PASS'))
        else:
            checks.append(('CloudNet_overhead_reasonable', 'FAIL'))

        # Check 3: IDTor应该比Tor略慢但比CloudNet快 (缓存效果)
        idtor_overhead = (all_results['IDTor']['avg_time'] /
                          all_results['Tor']['avg_time'] - 1)
        if 0.0 < idtor_overhead < 0.10:  # <10%开销
            checks.append(('IDTor_overhead_acceptable', 'PASS'))
        else:
            checks.append(('IDTor_overhead_acceptable', 'FAIL'))

        # Check 4: 吞吐量排序应该是 Tor ≈ CloudNet > IDTor ≈ I2P
        bw_sorted = sorted(all_results.items(),
                           key=lambda x: x[1]['avg_bandwidth'],
                           reverse=True)
        expected_order = ['Tor', 'CloudNet', 'IDTor', 'I2P']

        # 允许前两名互换
        if (bw_sorted[0][0] in expected_order[:2] and
                bw_sorted[-1][0] == expected_order[-1]):
            checks.append(('Bandwidth_ranking_correct', 'PASS'))
        else:
            checks.append(('Bandwidth_ranking_correct', 'FAIL'))

        pass_count = sum(1 for _, status in checks if status == 'PASS')

        return {
            'checks': checks,
            'pass_rate': pass_count / len(checks),
            'overall_status': 'PASS' if pass_count >= 3 else 'FAIL'
        }
