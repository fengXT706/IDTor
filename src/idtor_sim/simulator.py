from dataclasses import dataclass
import numpy as np


@dataclass
class SimulationConfig:
    num_relays: int = 6000
    num_s_relays: int = 1200
    id_pool_size: int = 400
    mapping_refresh_window: int = 80
    s_relay_online_probability: float = 0.50
    seed: int = 42


class IDTorSimulator:
    def __init__(self, config: SimulationConfig):
        self.config = config
        self.rng = np.random.default_rng(config.seed)

    def tor_theoretical_discovery(self, circuit_budget: int) -> int:
        return min(circuit_budget, self.config.num_s_relays)

    def tor_random_discovery(self, circuit_budget: int) -> int:
        n = self.config.num_s_relays
        p = 1.0 / max(n, 1)
        expected = n * (1.0 - (1.0 - p) ** circuit_budget)
        noise = self.rng.normal(0, max(1.0, 0.01 * n))
        return int(np.clip(expected + noise, 0, n))

    def idtor_discovery(self, circuit_budget: int, coalition_size: int = 1) -> int:
        n = self.config.num_s_relays
        effective_budget = circuit_budget * np.sqrt(max(coalition_size, 1))

        visibility_factor = self.config.id_pool_size / max(self.config.num_relays, 1)
        churn_factor = self.config.s_relay_online_probability
        refresh_penalty = 1.0 / max(self.config.mapping_refresh_window, 1)

        rate = visibility_factor * churn_factor * refresh_penalty
        expected = n * (1.0 - np.exp(-rate * effective_budget))
        noise = self.rng.normal(0, max(1.0, 0.015 * n))
        return int(np.clip(expected + noise, 0, n))

    def latency_samples(self, runs: int = 30):
        tor = self.rng.normal(0.64, 0.03, size=runs)
        i2p = self.rng.normal(1.19, 0.05, size=runs)
        idtor = self.rng.normal(0.89, 0.04, size=runs)
        resolution = self.rng.normal(237.03, 10.0, size=runs)
        return tor, i2p, idtor, resolution
