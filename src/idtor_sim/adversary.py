from dataclasses import dataclass


@dataclass
class AdversaryConfig:
    coalition_size: int = 1
    circuit_budget: int = 1000
    accessible_ids: int = 20


class Adversary:
    def __init__(self, config: AdversaryConfig):
        self.config = config

    @property
    def probing_power(self) -> int:
        return self.config.coalition_size * self.config.circuit_budget
