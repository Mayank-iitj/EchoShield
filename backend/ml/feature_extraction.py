"""
Transcribes 3-second audio windows to text using faster-whisper.
Auto-detects Hindi / Bengali / English and routes appropriately.

Install:  pip install faster-whisper langdetect soundfile
Models:
  - 'tiny'  → on-device Android (converted to TFLite separately)
  - 'small' → backend / dashboard processing
"""

import torch
import numpy as np


class MultilingualTranscriber:
    """
    Wraps faster-whisper for low-latency multilingual transcription.
    Falls back gracefully if faster-whisper is unavailable (CI/test mode).
    """

    SUPPORTED_LANGUAGES = {"hi", "bn", "en"}

    def __init__(self, model_size: str = "tiny", device: str = "cpu"):
        self.model_size = model_size
        self.device = device
        self._model = None
        self._load_model()

    def _load_model(self):
        try:
            from faster_whisper import WhisperModel

            self._model = WhisperModel(
                self.model_size,
                device=self.device,
                compute_type="int8",
            )
        except ImportError:
            print(
                "[MultilingualTranscriber] faster-whisper not installed. "
                "Transcription disabled. Install with: pip install faster-whisper"
            )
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
          'text': 'aapka account band hone wala hai',
          'language': 'hi',
          'confidence': 0.91,
          'segments': [...]
        }
        """
        if self._model is None:
            return {"text": "", "language": "en", "confidence": 0.0, "segments": []}

        if audio_path:
            segments, info = self._model.transcribe(
                audio_path,
                beam_size=1,
                language=None,  # auto-detect
                task="transcribe",
                without_timestamps=True,
            )
        elif waveform is not None:
            import tempfile
            import soundfile as sf

            with tempfile.NamedTemporaryFile(suffix=".wav", delete=False) as f:
                sf.write(f.name, waveform, sample_rate)
                temp_path = f.name

            segments, info = self._model.transcribe(
                temp_path,
                beam_size=1,
                language=None,
                task="transcribe",
                without_timestamps=True,
            )
        else:
            return {"text": "", "language": "en", "confidence": 0.0, "segments": []}

        text_parts = [s.text.strip() for s in segments]
        full_text = " ".join(text_parts)
        detected_lang = (
            info.language
            if info.language in self.SUPPORTED_LANGUAGES
            else "en"
        )

        return {
            "text": full_text,
            "language": detected_lang,
            "confidence": round(info.language_probability, 4),
            "segments": [],
        }
