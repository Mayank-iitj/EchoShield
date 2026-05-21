"""
Dataset loading and augmentation utilities shared across training scripts.
"""

import torch
import torchaudio
import random
import numpy as np
from pathlib import Path
from torch.utils.data import Dataset


class AudioDataPipeline:
    """Preprocessing + augmentation pipeline for audio datasets."""

    def __init__(self, sample_rate: int = 16000, window_seconds: float = 3.0):
        self.sample_rate = sample_rate
        self.n_samples = int(sample_rate * window_seconds)

    def load_and_normalize(self, path: str) -> torch.Tensor:
        """Load audio, resample to 16kHz mono, normalize amplitude."""
        waveform, sr = torchaudio.load(path)
        if sr != self.sample_rate:
            waveform = torchaudio.transforms.Resample(sr, self.sample_rate)(waveform)
        if waveform.shape[0] > 1:
            waveform = waveform.mean(dim=0, keepdim=True)
        # Peak normalization
        peak = waveform.abs().max()
        if peak > 0:
            waveform = waveform / peak * 0.9
        return waveform

    def chunk(self, waveform: torch.Tensor) -> list[torch.Tensor]:
        """Split long audio into non-overlapping 3-second windows."""
        chunks = []
        total = waveform.shape[-1]
        for start in range(0, total - self.n_samples + 1, self.n_samples):
            chunk = waveform[..., start : start + self.n_samples]
            chunks.append(chunk)
        return chunks if chunks else [waveform]

    def augment(self, waveform: torch.Tensor) -> torch.Tensor:
        """Apply random augmentations to simulate phone call degradation."""
        # Gaussian noise
        if random.random() < 0.5:
            waveform += torch.randn_like(waveform) * random.uniform(0.001, 0.01)

        # Random gain
        waveform *= random.uniform(0.6, 1.4)

        # Time shift
        if random.random() < 0.3:
            shift = random.randint(0, self.n_samples // 4)
            waveform = torch.roll(waveform, shift, dims=-1)

        # Frequency masking (simple band dropout)
        if random.random() < 0.2:
            mask_width = random.randint(50, 200)
            mask_start = random.randint(0, max(0, waveform.shape[-1] - mask_width))
            waveform[..., mask_start : mask_start + mask_width] = 0

        return waveform.clamp(-1.0, 1.0)


class MelFilterbank:
    """Precomputed Mel filterbank matrices for on-device spectrogram computation."""

    @staticmethod
    def create(
        sample_rate: int,
        n_fft: int,
        n_mels: int,
        f_min: float = 20.0,
        f_max: float = 8000.0,
    ) -> np.ndarray:
        def hz_to_mel(hz):
            return 2595.0 * np.log10(1.0 + hz / 700.0)

        def mel_to_hz(mel):
            return 700.0 * (10.0 ** (mel / 2595.0) - 1.0)

        mel_min = hz_to_mel(f_min)
        mel_max = hz_to_mel(f_max)
        mel_points = np.linspace(mel_min, mel_max, n_mels + 2)
        hz_points = mel_to_hz(mel_points)

        fft_freqs = np.linspace(0, sample_rate / 2, n_fft // 2 + 1)
        filterbank = np.zeros((n_mels, n_fft // 2 + 1))

        for i in range(n_mels):
            lower = hz_points[i]
            center = hz_points[i + 1]
            upper = hz_points[i + 2]
            for j, freq in enumerate(fft_freqs):
                if lower <= freq <= center:
                    filterbank[i, j] = (freq - lower) / (center - lower + 1e-10)
                elif center < freq <= upper:
                    filterbank[i, j] = (upper - freq) / (upper - center + 1e-10)

        return filterbank
