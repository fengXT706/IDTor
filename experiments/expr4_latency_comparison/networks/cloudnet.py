import random
import time

from expr4.config import NetworkConfig


class CloudNetNetwork:
    """
    CloudNet网络仿真 - 基于SDN的云端匿名网络

    参考文献:
    [1] Song et al., "CloudNet: Building a data-plane for anonymous
        communication network based on cloud service", DSC 2024

    关键特性 (与Tor/I2P的区别):
    - 所有relay都是云VPS节点 (非志愿者)
    - 使用SDN控制器进行ID→IP映射
    - 控制平面和数据平面分离
    """

    def __init__(self, config=NetworkConfig):
        self.config = config
        self.sdn_controller = self._init_sdn_controller()
        self.cloud_relays = self._init_cloud_relays()

    def _init_sdn_controller(self):
        """SDN控制器 (集中式但高性能)"""
        return {
            'mapping_table': {},  # ID → IP映射表
            'lookup_latency': self.config.CLOUDNET_SDN_LOOKUP_LATENCY,
            'cache': {}  # 本地缓存
        }

    def _init_cloud_relays(self):
        """
        云端relay节点

        协议真实性: CloudNet使用VPS，特点是:
        - 延迟更低 (云厂商骨干网)
        - 带宽更稳定
        - 成本更高 (非志愿者)
        """
        return [
            {
                'id': f'relay_{i}',
                'ip': f'cloud_vps_{i}',
                'bandwidth': random.gauss(23, 2),  # 更稳定
                'region': random.choice(['us-east', 'eu-west', 'ap-south'])
            }
            for i in range(500)  # 网络规模受成本限制
        ]

    def build_circuit(self):
        """
        CloudNet电路构建

        协议真实性:
        1. 客户端只看到relay ID (不是IP)
        2. 每跳需要通过SDN控制器解析ID
        3. VPS节点间的连接更快
        """
        start_time = time.time()

        # Step 1: 选择3个relay (通过ID)
        relays = random.sample(self.cloud_relays, 3)

        # Step 2: SDN查询 (对于中继和出口节点)
        sdn_lookup_times = []
        for hop in range(1, 3):  # 入口节点的IP是公开的
            # 检查缓存
            if random.random() < 0.7:  # 70% 缓存命中率
                lookup_time = 0.001  # 1ms (缓存)
            else:
                # 协议真实性: SDN查询需要网络往返
                lookup_time = self.config.CLOUDNET_SDN_LOOKUP_LATENCY / 1000
            sdn_lookup_times.append(lookup_time)

        # Step 3: 建立连接 (VPS间延迟较低)
        connection_times = []
        for hop in range(3):
            # 云厂商骨干网RTT通常更低
            rtt = random.gauss(40, 10) / 1000  # 40ms平均
            connection_times.append(rtt)

        # Step 4: 加密握手 (与Tor相同)
        handshake_times = [rtt * 1.5 + 0.005 for rtt in connection_times]

        total_time = (time.time() - start_time +
                      sum(sdn_lookup_times) +
                      sum(connection_times) +
                      sum(handshake_times))

        return {
            'total_time': total_time,
            'sdn_lookup_time': sum(sdn_lookup_times),
            'connection_time': sum(connection_times),
            'handshake_time': sum(handshake_times),
            'success': True
        }

    def measure_throughput(self, duration=10):
        """
        CloudNet吞吐量

        协议真实性:
        - VPS节点带宽更稳定
        - 加密开销与Tor相同
        """
        relays = random.sample(self.cloud_relays, 3)
        bottleneck_bw = min([r['bandwidth'] for r in relays])

        encryption_overhead = 0.92
        return bottleneck_bw * encryption_overhead