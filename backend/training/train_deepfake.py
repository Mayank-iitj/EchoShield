"""
Full training script for the deepfake voice detector.
Expects data/audio/real/ and data/audio/fake/ directories of 16kHz mono .wav files.

Open-source datasets to populate:
  REAL: LibriSpeech, Mozilla Common Voice (Hindi/Bengali), IndicSpeech, MUCS dataset
  FAKE: WaveFake, Coqui TTS generated Hindi/Bengali, Bark, VITS

Run: python -m backend.training.train_deepfake
"""

import torch
import torch.nn as nn
from torch.utils.data import Dataset, DataLoader, random_split
import torchaudio
from pathlib import Path
import json
import random
import numpy as np
from sklearn.metrics import roc_auc_score, classification_report
from backend.ml.deepfake_model import DeepfakeVoiceDetector, AudioFeatureExtractor


class ScamAudioDataset(Dataset):
    """
    Directory structure:
      data/
        real/    → genuine human voice recordings (.wav, 16kHz mono)
        fake/    → TTS/VC generated audio (.wav, 16kHz mono)
    """

    def __init__(self, data_dir: str, extractor: AudioFeatureExtractor, augment: bool = True):
        self.extractor = extractor
        self.augment = augment
        self.samples: list[tuple[str, int]] = []

        data_path = Path(data_dir)
        for wav_path in (data_path / "real").glob("**/*.wav"):
            self.samples.append((str(wav_path), 0))  # label 0 = real
        for wav_path in (data_path / "fake").glob("**/*.wav"):
            self.samples.append((str(wav_path), 1))  # label 1 = fake

        random.shuffle(self.samples)
        n_real = sum(1 for _, l in self.samples if l == 0)
        n_fake = sum(1 for _, l in self.samples if l == 1)
        print(f"Dataset loaded: {n_real} real, {n_fake} fake")

        if len(self.samples) == 0:
            raise RuntimeError(
                f"No audio files found in {data_dir}/real or {data_dir}/fake. "
                "Run scripts/download_datasets.sh first."
            )

    def __len__(self) -> int:
        return len(self.samples)

    def _augment(self, waveform: torch.Tensor) -> torch.Tensor:
        # Add Gaussian noise (simulates phone call noise)
        if random.random() < 0.5:
            noise_level = random.uniform(0.001, 0.01)
            waveform = waveform + torch.randn_like(waveform) * noise_level

        # Random gain variation
        gain = random.uniform(0.7, 1.3)
        waveform = waveform * gain

        # Random time shift (circular)
        if random.random() < 0.3:
            shift = random.randint(0, waveform.shape[-1] // 4)
            waveform = torch.roll(waveform, shift, dims=-1)

        return waveform.clamp(-1.0, 1.0)

    def __getitem__(self, idx: int) -> tuple[torch.Tensor, torch.Tensor]:
        path, label = self.samples[idx]
        waveform, sr = torchaudio.load(path)

        if sr != 16000:
            resampler = torchaudio.transforms.Resample(sr, 16000)
            waveform = resampler(waveform)

        if waveform.shape[0] > 1:
            waveform = waveform.mean(dim=0, keepdim=True)

        if self.augment and label == 0:
            waveform = self._augment(waveform)

        features = self.extractor.extract(waveform).squeeze(0)  # (1, 128, 128)
        return features, torch.tensor(label, dtype=torch.long)


def train_deepfake_detector(
    data_dir: str = "data/audio",
    output_path: str = "models/deepfake_detector.pt",
    epochs: int = 30,
    batch_size: int = 32,
    lr: float = 1e-3,
    device: str = "cuda" if torch.cuda.is_available() else "cpu",
) -> DeepfakeVoiceDetector:
    print(f"Training on device: {device}")
    Path("models").mkdir(exist_ok=True)

    extractor = AudioFeatureExtractor()
    dataset = ScamAudioDataset(data_dir, extractor, augment=True)

    train_size = int(0.8 * len(dataset))
    val_size = len(dataset) - train_size
    train_ds, val_ds = random_split(dataset, [train_size, val_size])

    train_loader = DataLoader(train_ds, batch_size=batch_size, shuffle=True, num_workers=2)
    val_loader = DataLoader(val_ds, batch_size=batch_size, shuffle=False, num_workers=2)

    model = DeepfakeVoiceDetector().to(device)

    class_weights = torch.tensor([1.0, 1.5], dtype=torch.float).to(device)
    criterion = nn.CrossEntropyLoss(weight=class_weights)
    optimizer = torch.optim.AdamW(model.parameters(), lr=lr, weight_decay=1e-4)
    scheduler = torch.optim.lr_scheduler.CosineAnnealingLR(optimizer, T_max=epochs)

    best_auc = 0.0

    for epoch in range(1, epochs + 1):
        model.train()
        train_loss = 0.0
        for features, labels in train_loader:
            features, labels = features.to(device), labels.to(device)
            optimizer.zero_grad()
            logits = model(features)
            loss = criterion(logits, labels)
            loss.backward()
            nn.utils.clip_grad_norm_(model.parameters(), 1.0)
            optimizer.step()
            train_loss += loss.item()

        scheduler.step()

        model.eval()
        all_probs, all_labels = [], []
        with torch.no_grad():
            for features, labels in val_loader:
                features = features.to(device)
                logits = model(features)
                probs = torch.softmax(logits, dim=-1)[:, 1]
                all_probs.extend(probs.cpu().numpy())
                all_labels.extend(labels.numpy())

        auc = roc_auc_score(all_labels, all_probs)
        print(f"Epoch {epoch:2d} | Loss: {train_loss / len(train_loader):.4f} | AUC: {auc:.4f}")

        if auc > best_auc:
            best_auc = auc
            torch.save(model.state_dict(), output_path)
            print(f"  ✓ Saved model (best AUC: {best_auc:.4f})")

    preds = [1 if p > 0.5 else 0 for p in all_probs]
    print("\nFinal evaluation:")
    print(classification_report(all_labels, preds, target_names=["Real", "Fake"]))
    return model


if __name__ == "__main__":
    train_deepfake_detector()
