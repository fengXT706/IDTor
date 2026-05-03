import numpy as np


def discovery_rate(discovered: float, total: float) -> float:
    if total <= 0:
        return 0.0
    return float(discovered) / float(total)


def time_cost_multiplier(tor_discovered: float, idtor_discovered: float) -> float:
    if idtor_discovered <= 0:
        return float("inf")
    return float(tor_discovered) / float(idtor_discovered)


def mean_confidence_interval(values, confidence: float = 0.95):
    values = np.asarray(values, dtype=float)
    if len(values) == 0:
        return 0.0, 0.0
    if len(values) == 1:
        return float(values[0]), 0.0

    mean = float(np.mean(values))
    std = float(np.std(values, ddof=1))
    z = 1.96 if confidence == 0.95 else 1.96
    ci = z * std / np.sqrt(len(values))
    return mean, float(ci)
