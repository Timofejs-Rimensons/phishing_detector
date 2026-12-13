from dataclasses import dataclass


@dataclass
class GateResult:
    passed: bool
    reason: str


def check_quality_gate(f1: float, min_f1: float, baseline_f1: float, tolerance: float) -> GateResult:
    """A model may be registered only if it is good enough and not clearly worse than production."""
    if f1 < min_f1:
        return GateResult(False, f"F1 {f1:.4f} is below the minimum {min_f1:.4f}")
    if f1 < baseline_f1 - tolerance:
        return GateResult(False, f"F1 {f1:.4f} is more than {tolerance:.4f} below the production F1 {baseline_f1:.4f}")
    return GateResult(True, f"F1 {f1:.4f} passes (minimum {min_f1:.4f}, production {baseline_f1:.4f}, tolerance {tolerance:.4f})")
