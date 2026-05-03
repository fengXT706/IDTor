"""
参数来源可信度标注：
[HIGH] - 来自官方文档/公开测量数据
[MED]  - 来自同行评审论文
[EST]  - 基于合理假设的估算
"""

import numpy as np


class NetworkConfig:
    """基础网络参数"""
    # [HIGH] 基于 Tor Metrics 2023年数据
    TOR_AVG_CIRCUIT_BUILD_TIME = 3.2  # 秒
    TOR_AVG_RELAY_COUNT = 7000
    TOR_AVG_BANDWIDTH = 25  # Mbps

    # [MED] 基于 I2P Performance Analysis (Timpanaro et al., 2011)
    I2P_AVG_TUNNEL_BUILD_TIME = 6.5  # 秒
    I2P_TUNNEL_HOPS = 3  # 入站+出站各3跳
    I2P_AVG_BANDWIDTH = 18  # Mbps

    # [MED] 基于 CloudNet论文 (Song et al., DSC 2024)
    CLOUDNET_SDN_LOOKUP_LATENCY = 8  # ms
    CLOUDNET_CIRCUIT_BUILD_TIME = 3.8  # 秒
    CLOUDNET_AVG_BANDWIDTH = 23  # Mbps

    # [EST] IDTor参数（基于合理推算）
    IDTOR_DS_RTT = 50  # ms (假设DS在云端)
    IDTOR_SIGNATURE_VERIFY_TIME = 5  # ms
    IDTOR_CACHE_HIT_RATE = 0.8

    # 网络条件
    NETWORK_RTT_MEAN = 80  # ms
    NETWORK_RTT_STD = 20  # ms
    NETWORK_LOSS_RATE = 0.02  # 2%


class ValidationBenchmarks:
    """用于验证仿真结果的已发表数据"""

    # Tor Project官方数据 (2023)
    TOR_PUBLISHED = {
        'circuit_time': (2.8, 3.6),  # 范围 (s)
        'bandwidth': (20, 30),  # 范围 (Mbps)
        'success_rate': 0.95
    }

    # I2P Stats (i2p-projekt.de)
    I2P_PUBLISHED = {
        'tunnel_time': (5.5, 7.5),
        'bandwidth': (15, 22),
        'success_rate': 0.88
    }

    # CloudNet论文表3
    CLOUDNET_PUBLISHED = {
        'overhead': 0.18,  # 18%延迟增加
        'lookup_latency': (6, 10)  # ms
    }