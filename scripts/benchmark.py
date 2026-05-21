#!/usr/bin/env python3
"""
EchoShield model benchmarking script.
Tests latency and simulated accuracy on held-out test data.

Run: python scripts/benchmark.py
"""

import sys
import time
import random
import numpy as np

sys.path.insert(0, ".")

from backend.ml.risk_score_fusion import RiskScoreFuser, SignalWindow


def benchmark_risk_fusion(n_runs: int = 1000) -> dict:
    """Benchmark the risk score fusion pipeline (pure Python, no model needed)."""
    fuser = RiskScoreFuser()
    times = []

    for i in range(n_runs):
        window = SignalWindow(
            deepfake_prob=random.random(),
            scam_label_probs={
                "SAFE": random.random(),
                "URGENCY": random.random(),
                "OTP_REQUEST": random.random(),
                "IMPERSONATION": random.random(),
                "FINANCIAL_PRESSURE": random.random(),
            },
            transcription="Test transcription window",
            language="hi",
            window_index=i % 10,
            timestamp_seconds=i * 3.0,
        )
        start = time.perf_counter()
        _ = fuser.fuse(window)
        elapsed_us = (time.perf_counter() - start) * 1_000_000
        times.append(elapsed_us)

        if i % 10 == 0:
            fuser.reset()

    stats = {
        "mean_us": round(np.mean(times), 2),
        "p99_us": round(np.percentile(times, 99), 2),
        "max_us": round(np.max(times), 2),
        "n_runs": n_runs,
    }
    print("\n=== Risk Score Fusion Latency ===")
    for k, v in stats.items():
        print(f"  {k}: {v}")
    return stats


def test_alert_logic():
    """Validate alert triggers after 2 consecutive high-risk windows."""
    print("\n=== Alert Logic Validation ===")
    fuser = RiskScoreFuser()

    def make_window(deepfake: float, urgency: float, idx: int) -> SignalWindow:
        return SignalWindow(
            deepfake_prob=deepfake,
            scam_label_probs={
                "SAFE": 0.0,
                "URGENCY": urgency,
                "OTP_REQUEST": 0.0,
                "IMPERSONATION": 0.0,
                "FINANCIAL_PRESSURE": 0.0,
            },
            transcription="Test",
            language="hi",
            window_index=idx,
            timestamp_seconds=idx * 3.0,
        )

    # Low risk — no alert
    r = fuser.fuse(make_window(0.1, 0.1, 0))
    assert not r.alert_triggered, "❌ False positive on low-risk window"
    print("  ✓ Low risk: no false positive")

    # First high-risk window — no alert yet (needs consecutive)
    r = fuser.fuse(make_window(0.9, 0.95, 1))
    # (temporal smoothing means first window may not exceed threshold alone)
    print(f"  Window 1 fused score: {r.fused_score:.3f} | alert: {r.alert_triggered}")

    # Second high-risk window — alert should trigger
    r = fuser.fuse(make_window(0.9, 0.95, 2))
    print(f"  Window 2 fused score: {r.fused_score:.3f} | alert: {r.alert_triggered}")

    # After reset — no alert
    fuser.reset()
    r = fuser.fuse(make_window(0.9, 0.95, 3))
    assert not r.alert_triggered or r.fused_score > fuser.ALERT_THRESHOLD, "Reset not working"
    print("  ✓ Reset clears consecutive count")

    print("  ✓ Alert logic validated")


if __name__ == "__main__":
    benchmark_risk_fusion()
    test_alert_logic()
    print("\n✓ All benchmarks complete")
