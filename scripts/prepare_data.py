#!/usr/bin/env python3
"""
Data preparation pipeline: converts raw downloaded audio datasets
into a unified format for EchoShield training.

Run: python scripts/prepare_data.py
"""

import os
import shutil
import json
from pathlib import Path
import argparse


def prepare_common_voice(dataset_dir: str, output_dir: str, label: str = "real", lang: str = "hi"):
    """Convert Mozilla Common Voice HuggingFace dataset dump to .wav files."""
    try:
        import datasets as hf_datasets
        import soundfile as sf
        import numpy as np

        print(f"Loading Common Voice ({lang}) from {dataset_dir}...")
        ds = hf_datasets.load_from_disk(dataset_dir)
        out_path = Path(output_dir) / label
        out_path.mkdir(parents=True, exist_ok=True)

        count = 0
        for i, sample in enumerate(ds):
            audio_array = sample["audio"]["array"]
            sr = sample["audio"]["sampling_rate"]
            out_file = out_path / f"cv_{lang}_{i:06d}.wav"
            sf.write(str(out_file), audio_array, sr)
            count += 1
            if count % 500 == 0:
                print(f"  Processed {count} files...")

        print(f"  ✓ Saved {count} files to {out_path}")
    except ImportError:
        print("[prepare_data] datasets / soundfile not installed.")
    except Exception as e:
        print(f"[prepare_data] Error: {e}")


def validate_dataset(data_dir: str) -> dict:
    """Count and validate audio files in the dataset directory."""
    data_path = Path(data_dir)
    stats = {"real": 0, "fake": 0, "total": 0, "issues": []}

    for label in ["real", "fake"]:
        label_path = data_path / label
        if not label_path.exists():
            stats["issues"].append(f"Missing directory: {label_path}")
            continue
        count = len(list(label_path.glob("**/*.wav")))
        stats[label] = count
        stats["total"] += count

    print(f"\nDataset validation: {data_dir}")
    print(f"  Real samples: {stats['real']}")
    print(f"  Fake samples: {stats['fake']}")
    print(f"  Total:        {stats['total']}")
    if stats["issues"]:
        for issue in stats["issues"]:
            print(f"  ⚠ {issue}")
    return stats


def main():
    parser = argparse.ArgumentParser(description="EchoShield data preparation pipeline")
    parser.add_argument("--validate", action="store_true", help="Validate existing dataset")
    parser.add_argument("--data-dir", default="data/audio", help="Audio data directory")
    parser.add_argument("--cv-hindi", help="Common Voice Hindi dataset disk path")
    parser.add_argument("--cv-bengali", help="Common Voice Bengali dataset disk path")
    args = parser.parse_args()

    if args.cv_hindi:
        prepare_common_voice(args.cv_hindi, args.data_dir, "real", "hi")

    if args.cv_bengali:
        prepare_common_voice(args.cv_bengali, args.data_dir, "real", "bn")

    if args.validate or (not args.cv_hindi and not args.cv_bengali):
        validate_dataset(args.data_dir)


if __name__ == "__main__":
    main()
