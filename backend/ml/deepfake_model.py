import torch
import torch.nn as nn
import librosa
import numpy as np
from pathlib import Path
from typing import Tuple

def extract_audio_features(audio_path: str) -> Tuple[np.ndarray, float]:
    """
    Extract MFCC + delta + delta-delta + spectral features.
    Returns feature matrix for CNN-BiLSTM input and pitch variance.
    """
    # Load and resample to 16kHz mono
    y, sr = librosa.load(audio_path, sr=16000, mono=True)

    # MFCC (40 coefficients)
    mfcc = librosa.feature.mfcc(y=y, sr=sr, n_mfcc=40)
    mfcc_delta = librosa.feature.delta(mfcc)
    mfcc_delta2 = librosa.feature.delta(mfcc, order=2)

    # Spectral features
    spectral_centroid = librosa.feature.spectral_centroid(y=y, sr=sr)
    spectral_rolloff = librosa.feature.spectral_rolloff(y=y, sr=sr)
    zero_crossing = librosa.feature.zero_crossing_rate(y)

    # Pitch (F0) regularity — unnaturally regular = synthetic voice
    f0, voiced_flag, _ = librosa.pyin(y, fmin=50, fmax=400)
    pitch_variance = np.nanvar(f0) if np.any(voiced_flag) else 0.0

    features = np.vstack([
        mfcc, mfcc_delta, mfcc_delta2,
        spectral_centroid, spectral_rolloff, zero_crossing
    ])

    return features, pitch_variance

class SpamCallAudioClassifier(nn.Module):
    """
    CNN-BiLSTM architecture for deepfake and robocall detection.
    """
    def __init__(self, input_dim=123, hidden_dim=256, num_classes=2):
        # input_dim updated to 123 (40*3 mfcc/deltas + 3 spectral)
        super().__init__()

        # CNN for local feature patterns
        self.cnn = nn.Sequential(
            nn.Conv1d(input_dim, 128, kernel_size=3, padding=1),
            nn.BatchNorm1d(128),
            nn.ReLU(),
            nn.Dropout(0.3),
            nn.Conv1d(128, 256, kernel_size=3, padding=1),
            nn.BatchNorm1d(256),
            nn.ReLU(),
            nn.MaxPool1d(2)
        )

        # BiLSTM for temporal patterns
        self.bilstm = nn.LSTM(
            input_size=256,
            hidden_size=hidden_dim,
            num_layers=2,
            batch_first=True,
            bidirectional=True,
            dropout=0.3
        )

        # Attention mechanism
        self.attention = nn.Linear(hidden_dim * 2, 1)

        # Classifier head
        self.classifier = nn.Sequential(
            nn.Linear(hidden_dim * 2, 128),
            nn.ReLU(),
            nn.Dropout(0.3),
            nn.Linear(128, num_classes)
        )

    def forward(self, x: torch.Tensor) -> torch.Tensor:
        # x: [batch, features, time]
        cnn_out = self.cnn(x)
        lstm_in = cnn_out.permute(0, 2, 1)  # [batch, time, features]
        lstm_out, _ = self.bilstm(lstm_in)

        # Attention pooling
        attn_weights = torch.softmax(self.attention(lstm_out), dim=1)
        context = (attn_weights * lstm_out).sum(dim=1)

        return self.classifier(context)

class DeepfakeDetector:
    """Wrapper for the audio classification model."""
    def __init__(self, model_path: str = None, device: str = "cpu"):
        self.device = device
        self.model = SpamCallAudioClassifier().to(device)
        if model_path and Path(model_path).exists():
            self.model.load_state_dict(torch.load(model_path, map_location=device))
        self.model.eval()

    def predict(self, audio_path: str) -> Tuple[float, float]:
        """Returns (deepfake_prob, pitch_variance)"""
        features, pitch_var = extract_audio_features(audio_path)
        # Convert to tensor and add batch dim
        x = torch.from_numpy(features).float().unsqueeze(0).to(self.device)
        
        with torch.no_grad():
            logits = self.model(x)
            probs = torch.softmax(logits, dim=-1)
            # Probability of class 1 (Scam/Deepfake)
            return probs[0, 1].item(), pitch_var
