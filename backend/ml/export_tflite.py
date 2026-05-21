"""
Converts trained PyTorch models → ONNX → TFLite for Android deployment.
Run after training: python -m backend.ml.export_tflite
"""

import torch
import numpy as np
from pathlib import Path
from backend.ml.deepfake_model import DeepfakeVoiceDetector


def export_deepfake_to_tflite(
    pt_path: str = "models/deepfake_detector.pt",
    output_dir: str = "android/app/src/main/assets/ml/",
) -> str:
    output_path = Path(output_dir)
    output_path.mkdir(parents=True, exist_ok=True)

    # Load PyTorch model
    model = DeepfakeVoiceDetector()
    model.load_state_dict(torch.load(pt_path, map_location="cpu"))
    model.eval()

    # Export to ONNX
    dummy_input = torch.randn(1, 1, 128, 128)
    onnx_path = "models/deepfake_detector.onnx"
    Path("models").mkdir(exist_ok=True)
    torch.onnx.export(
        model,
        dummy_input,
        onnx_path,
        export_params=True,
        opset_version=13,
        input_names=["spectrogram"],
        output_names=["logits"],
        dynamic_axes={"spectrogram": {0: "batch_size"}},
    )
    print(f"ONNX exported: {onnx_path}")

    # Convert ONNX → TFLite with INT8 quantization
    try:
        import onnx2tf

        tflite_path = str(output_path / "deepfake_detector.tflite")
        onnx2tf.convert(
            input_onnx_file_path=onnx_path,
            output_folder_path="models/tf_model",
            output_integer_quantized_tflite=True,
            quant_type="per-tensor",
            non_verbose=True,
        )

        import shutil

        shutil.copy(
            "models/tf_model/deepfake_detector_integer_quant.tflite",
            tflite_path,
        )
        file_size_kb = Path(tflite_path).stat().st_size / 1024
        print(f"TFLite model saved: {tflite_path} ({file_size_kb:.1f} KB)")
        return tflite_path

    except ImportError:
        print("[export_tflite] onnx2tf not installed. Skipping TFLite conversion.")
        print("Install: pip install onnx2tf tensorflow")
        return onnx_path


def verify_tflite_inference(tflite_path: str):
    """Verify model runs correctly before deploying to Android."""
    try:
        import tensorflow as tf
    except ImportError:
        print("[verify_tflite] TensorFlow not installed. Skipping verification.")
        return

    interpreter = tf.lite.Interpreter(model_path=tflite_path)
    interpreter.allocate_tensors()

    input_details = interpreter.get_input_details()
    output_details = interpreter.get_output_details()

    dummy = np.random.randn(1, 1, 128, 128).astype(np.float32)
    interpreter.set_tensor(input_details[0]["index"], dummy)
    interpreter.invoke()
    output = interpreter.get_tensor(output_details[0]["index"])

    print(f"TFLite input shape:  {input_details[0]['shape']}")
    print(f"TFLite output:       {output}")
    print("✓ TFLite inference verified")


if __name__ == "__main__":
    path = export_deepfake_to_tflite()
    verify_tflite_inference(path)
