"""
Benchmark script: measures inference latency and accuracy of exported models.
Run: python -m backend.training.evaluate
"""

import time
import torch
import numpy as np
from pathlib import Path
from backend.ml.deepfake_model import DeepfakeVoiceDetector, AudioFeatureExtractor, get_deepfake_confidence


def benchmark_deepfake_latency(
    model_path: str = "models/deepfake_detector.pt",
    n_runs: int = 100,
    device: str = "cpu",
) -> dict:
    """Measure average inference latency for the deepfake detector."""
    if not Path(model_path).exists():
        print(f"[benchmark] Model not found at {model_path}. Train first.")
        return {}

    model = DeepfakeVoiceDetector()
    model.load_state_dict(torch.load(model_path, map_location=device))
    model.eval()
    model = model.to(device)

    extractor = AudioFeatureExtractor()

    # Warmup
    dummy_wave = torch.randn(1, 48000)
    for _ in range(5):
        get_deepfake_confidence(model, extractor, dummy_wave, device)

    # Benchmark
    times = []
    for _ in range(n_runs):
        waveform = torch.randn(1, 48000)
        start = time.perf_counter()
        _ = get_deepfake_confidence(model, extractor, waveform, device)
        elapsed_ms = (time.perf_counter() - start) * 1000
        times.append(elapsed_ms)

    stats = {
        "mean_ms": round(np.mean(times), 2),
        "p50_ms": round(np.percentile(times, 50), 2),
        "p95_ms": round(np.percentile(times, 95), 2),
        "p99_ms": round(np.percentile(times, 99), 2),
        "min_ms": round(np.min(times), 2),
        "max_ms": round(np.max(times), 2),
        "n_runs": n_runs,
        "device": device,
    }
    print("\n=== Deepfake Detector Latency ===")
    for k, v in stats.items():
        print(f"  {k}: {v}")
    return stats


def benchmark_tflite_latency(
    tflite_path: str = "android/app/src/main/assets/ml/deepfake_detector.tflite",
    n_runs: int = 50,
) -> dict:
    """Measure TFLite interpreter latency (simulates Android performance)."""
    try:
        import tensorflow as tf
    except ImportError:
        print("[benchmark] TensorFlow not installed. Skipping TFLite benchmark.")
        return {}

    if not Path(tflite_path).exists():
        print(f"[benchmark] TFLite model not found at {tflite_path}. Run export first.")
        return {}

    interpreter = tf.lite.Interpreter(model_path=tflite_path)
    interpreter.allocate_tensors()
    input_details = interpreter.get_input_details()
    output_details = interpreter.get_output_details()

    # Warmup
    for _ in range(3):
        dummy = np.random.randn(1, 1, 128, 128).astype(np.float32)
        interpreter.set_tensor(input_details[0]["index"], dummy)
        interpreter.invoke()

    times = []
    for _ in range(n_runs):
        dummy = np.random.randn(1, 1, 128, 128).astype(np.float32)
        start = time.perf_counter()
        interpreter.set_tensor(input_details[0]["index"], dummy)
        interpreter.invoke()
        _ = interpreter.get_tensor(output_details[0]["index"])
        elapsed_ms = (time.perf_counter() - start) * 1000
        times.append(elapsed_ms)

    stats = {
        "mean_ms": round(np.mean(times), 2),
        "p95_ms": round(np.percentile(times, 95), 2),
        "n_runs": n_runs,
    }
    print("\n=== TFLite Inference Latency ===")
    for k, v in stats.items():
        print(f"  {k}: {v}")
    return stats


if __name__ == "__main__":
    benchmark_deepfake_latency()
    benchmark_tflite_latency()
