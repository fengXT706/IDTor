import random
import time

from expr4.config import NetworkConfig


class IDTorNetwork:
    """
    IDTor网络仿真 - 你的论文方案

    核心创新 (需要在仿真中体现):
    1. 分布式目录服务 (不是全局共识)
    2. Epoch-based ID轮换
    3. S-relay的特殊保护
    """

    def __init__(self, config=NetworkConfig):
        self.config = config
        self.directory_servers = self._init_directory_servers()
        self.relay_pool = self._init_relay_pool()

    def _init_directory_servers(self, num_ds=20):
        """初始化分布式DS"""
        return [
            {
                'ds_id': i,
                'id_range': (i * 1000, (i + 1) * 1000),  # ID空间分区
                'local_cache': {},
                'rtt': random.gauss(50, 10)  # DS的网络延迟
            }
            for i in range(num_ds)
        ]

    def _init_relay_pool(self):
        """初始化relay池 (包含S-relay)"""
        return [
            {
                'relay_id': f'id_{i}',
                'ip': f'10.0.{i // 256}.{i % 256}',
                'bandwidth': random.gauss(25, 5),
                'is_s_relay': random.random() < 0.1,  # 10% S-relay
                'epoch_duration': 14400 if random.random() < 0.1 else 86400  # 4h vs 24h
            }
            for i in range(7000)
        ]

    def build_circuit(self):
        """
        IDTor电路构建

        关键差异 (相比Tor):
        1. 客户端只获得relay ID (不是IP)
        2. 每跳需要通过DS解析ID→IP
        3. 解析结果被缓存在relay本地
        """
        start_time = time.time()

        # Step 1: 客户端从DS获取路径描述符
        # 包含: 1个入口IP + 2个relay ID
        entry_relay = random.choice([r for r in self.relay_pool if not r['is_s_relay']])
        middle_relay = random.choice(self.relay_pool)
        exit_relay = random.choice([r for r in self.relay_pool if not r['is_s_relay']])

        # Step 2: 与入口建立连接 (与Tor相同，因为IP已知)
        rtt_entry = random.gauss(80, 20) / 1000
        entry_connection = rtt_entry
        entry_handshake = rtt_entry * 1.5 + 0.005

        # Step 3: 解析middle_relay的ID (关键创新点)
        middle_resolution = self._resolve_relay_id(
            middle_relay['relay_id'],
            requester='entry_relay'
        )

        # Step 4: 建立到middle的连接
        rtt_middle = random.gauss(80, 20) / 1000
        middle_connection = rtt_middle
        middle_handshake = rtt_middle * 1.5 + 0.005

        # Step 5: 解析exit_relay的ID
        exit_resolution = self._resolve_relay_id(
            exit_relay['relay_id'],
            requester='middle_relay'
        )

        # Step 6: 建立到exit的连接
        rtt_exit = random.gauss(80, 20) / 1000
        exit_connection = rtt_exit
        exit_handshake = rtt_exit * 1.5 + 0.005

        # 计算总时间
        id_resolution_time = middle_resolution['time'] + exit_resolution['time']
        connection_time = entry_connection + middle_connection + exit_connection
        handshake_time = entry_handshake + middle_handshake + exit_handshake

        total_time = (time.time() - start_time +
                      id_resolution_time +
                      connection_time +
                      handshake_time)

        return {
            'total_time': total_time,
            'id_resolution_time': id_resolution_time,
            'connection_time': connection_time,
            'handshake_time': handshake_time,
            'middle_resolution': middle_resolution,
            'exit_resolution': exit_resolution,
            'success': True
        }

    def _resolve_relay_id(self, relay_id, requester):
        """
        ID解析过程 (IDTor的核心创新)

        步骤:
        1. Relay检查本地缓存
        2. 如果未命中，查询home DS
        3. DS返回签名的ID→IP映射
        4. Relay缓存结果
        """
        # 缓存命中率
        if random.random() < self.config.IDTOR_CACHE_HIT_RATE:
            return {
                'time': 0.001,  # 1ms (本地缓存)
                'source': 'cache',
                'hops': 0
            }

        # 缓存未命中: 需要查询DS
        # 1. 确定ID所属的DS
        relay_hash = hash(relay_id) % len(self.directory_servers)
        target_ds = self.directory_servers[relay_hash]

        # 2. 网络RTT到DS
        ds_rtt = target_ds['rtt'] / 1000

        # 3. DS签名验证
        signature_time = self.config.IDTOR_SIGNATURE_VERIFY_TIME / 1000

        # 4. 返回映射
        total_resolution_time = ds_rtt + signature_time

        return {
            'time': total_resolution_time,
            'source': 'ds_query',
            'hops': 1,
            'ds_id': target_ds['ds_id']
        }

    def measure_throughput(self, duration=10):
        """
        IDTor吞吐量

        关键: 数据平面与Tor相同 (只有控制平面不同)
        """
        relays = random.sample(self.relay_pool, 3)
        bottleneck_bw = min([r['bandwidth'] for r in relays])

        encryption_overhead = 0.92  # 与Tor相同
        return bottleneck_bw * encryption_overhead