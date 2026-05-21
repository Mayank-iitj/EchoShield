"""
Transcribes call audio to text using faster-whisper.
Supports whisper-large-v3 for high accuracy on backend.
"""

import torch
import numpy as np
import os

class MultilingualTranscriber:
    """
    Wraps faster-whisper for low-latency multilingual transcription.
    """

    def __init__(self, model_size: str = "large-v3", device: str = "cpu"):
        self.model_size = model_size
        self.device = device
        self._model = None

    def _load_model(self):
        if self._model is not None:
            return
        try:
            from faster_whisper import WhisperModel
            # Use CUDA if available
            compute_type = "float16" if self.device == "cuda" else "int8"
            self._model = WhisperModel(
                self.model_size,
                device=self.device,
                compute_type=compute_type,
            )
        except ImportError:
            print("[MultilingualTranscriber] faster-whisper not installed.")
            self._model = None
        except Exception as e:
            print(f"[MultilingualTranscriber] Failed to load model {self.model_size}: {e}")
            self._model = None

    def transcribe(
        self,
        audio_path: str | None = None,
        waveform: np.ndarray | None = None,
        sample_rate: int = 16000,
    ) -> dict:
        """
        Returns:
        {
          'text': '...',
          'language': '...',
          'confidence': ...
        }
        """
        self._load_model()
        if self._model is None:
            return {"text": "MOCK: Speech transcription failed or mocked.", "language": "en", "confidence": 0.0}

        source = audio_path if audio_path else waveform
        
        segments, info = self._model.transcribe(
            source,
            beam_size=5,
            language=None,  # auto-detect
            task="transcribe",
            without_timestamps=False,
        )

        text_parts = [s.text.strip() for s in segments]
        full_text = " ".join(text_parts)

        return {
            "text": full_text,
            "language": info.language,
            "confidence": round(info.language_probability, 4)
        }
