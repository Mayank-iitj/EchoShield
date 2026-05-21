"""
EchoShield — Demo Audio Generator
==================================
Generates synthetic WAV voice-call recordings that simulate:
  1. OTP fraud call (deepfake voice + OTP request)
  2. Bank impersonation call (IMPERSONATION + FINANCIAL_PRESSURE)
  3. Urgency / threat call (URGENCY signal)
  4. Legitimate call (SAFE — control sample)
  5. Deepfake-only call (synthetic voice, no scam content)
  6. Mixed Hindi/English (code-switch) scam call

Each file is a 16-bit mono WAV at 16 kHz that mimics telephony bandwidth.
The audio contains:
  - Voiced tone patterns at formant-like frequencies (simulates speech energy)
  - Carrier frequency modulation to mimic synthetic / deepfake voice artifacts
  - Gaussian noise floor at telephony SNR (~20 dB)
  - Silence gaps to simulate turn-taking

Output: backend/training/data/audio/<label>/<filename>.wav
         scripts/demo_recordings/<filename>.wav  (quick-access copies)

Run:
    python scripts/generate_demo_audio.py
"""

import os
import wave
import struct
import math
import random
import shutil

# ──────────────────────────── constants ──────────────────────────────────────

SAMPLE_RATE = 16_000          # Hz — telephony standard
BIT_DEPTH   = 16
MAX_AMPLITUDE = 32_767

OUTPUT_DIRS = {
    "fake": os.path.join("backend", "training", "data", "audio", "fake"),
    "real": os.path.join("backend", "training", "data", "audio", "real"),
}
DEMO_DIR = os.path.join("scripts", "demo_recordings")

# ──────────────────────────── audio primitives ───────────────────────────────

def silence(duration_s: float, sr: int = SAMPLE_RATE) -> list[int]:
    return [0] * int(duration_s * sr)


def tone(
    freq: float,
    duration_s: float,
    amplitude: float = 0.4,
    sr: int = SAMPLE_RATE,
    phase_offset: float = 0.0,
) -> list[int]:
    """Pure sine tone."""
    n = int(duration_s * sr)
    return [
        int(amplitude * MAX_AMPLITUDE * math.sin(2 * math.pi * freq * t / sr + phase_offset))
        for t in range(n)
    ]


def voiced_segment(
    fundamental: float,
    harmonics: int,
    duration_s: float,
    amplitude: float = 0.35,
    jitter: float = 0.005,
    sr: int = SAMPLE_RATE,
) -> list[int]:
    """
    Simulate voiced speech by summing harmonics of a fundamental frequency.
    Jitter mimics natural pitch variation; reduces amplitude for higher harmonics.
    """
    n = int(duration_s * sr)
    samples = [0.0] * n
    for h in range(1, harmonics + 1):
        freq = fundamental * h * (1 + random.uniform(-jitter, jitter))
        amp  = amplitude / (h ** 0.8)          # roll-off
        for t in range(n):
            samples[t] += amp * MAX_AMPLITUDE * math.sin(2 * math.pi * freq * t / sr)

    # Soft clipping
    return [max(-MAX_AMPLITUDE, min(MAX_AMPLITUDE, int(s))) for s in samples]


def deepfake_voiced_segment(
    fundamental: float,
    duration_s: float,
    amplitude: float = 0.38,
    sr: int = SAMPLE_RATE,
) -> list[int]:
    """
    Simulates TTS/deepfake voice artifacts:
    - Overly periodic (no jitter)
    - Carrier modulation at 3 kHz (formant artefact)
    - Subtle tremolo for robotic cadence
    """
    n     = int(duration_s * sr)
    carrier_freq = 3000.0
    tremolo_rate = 5.5           # Hz — detectable tremolo from low-quality TTS
    samples = [0.0] * n
    harmonics = [1, 2, 3, 4, 5]
    for h in harmonics:
        freq = fundamental * h
        amp  = amplitude / (h ** 0.6)
        for t in range(n):
            tremolo = 1.0 + 0.15 * math.sin(2 * math.pi * tremolo_rate * t / sr)
            carrier = 0.08 * math.sin(2 * math.pi * carrier_freq * t / sr)
            samples[t] += (amp * MAX_AMPLITUDE * math.sin(2 * math.pi * freq * t / sr)
                           + carrier * MAX_AMPLITUDE) * tremolo
    return [max(-MAX_AMPLITUDE, min(MAX_AMPLITUDE, int(s))) for s in samples]


def add_noise(samples: list[int], snr_db: float = 20.0) -> list[int]:
    """Add Gaussian noise at specified SNR (dB)."""
    if not samples:
        return samples
    signal_power = sum(s * s for s in samples) / len(samples)
    noise_power  = signal_power / (10 ** (snr_db / 10))
    noise_std    = math.sqrt(noise_power)
    noisy = [
        max(-MAX_AMPLITUDE, min(MAX_AMPLITUDE, int(s + random.gauss(0, noise_std))))
        for s in samples
    ]
    return noisy


def apply_bandpass_telephony(samples: list[int]) -> list[int]:
    """
    Simple FIR-style bandpass simulation for 300–3400 Hz telephony range.
    Uses a lightweight IIR notch to roll off very low and very high freqs.
    """
    # High-pass: RC filter, cutoff ~300 Hz
    alpha_hp = 0.98
    out_hp = [0] * len(samples)
    prev = 0
    for i, s in enumerate(samples):
        out_hp[i] = int(alpha_hp * (prev + s - (samples[i - 1] if i > 0 else 0)))
        prev = out_hp[i]

    # Low-pass: simple one-pole, cutoff ~3400 Hz
    alpha_lp = 1 - 2 * math.pi * 3400 / SAMPLE_RATE
    alpha_lp = max(0.0, min(0.99, alpha_lp))
    out_lp = [0] * len(out_hp)
    prev = 0
    for i, s in enumerate(out_hp):
        prev = int(alpha_lp * prev + (1 - alpha_lp) * s)
        out_lp[i] = prev

    return out_lp


def write_wav(path: str, samples: list[int], sr: int = SAMPLE_RATE) -> None:
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with wave.open(path, "w") as wf:
        wf.setnchannels(1)
        wf.setsampwidth(2)         # 16-bit
        wf.setframerate(sr)
        packed = struct.pack(f"<{len(samples)}h", *samples)
        wf.writeframes(packed)


# ──────────────────────────── call builders ───────────────────────────────────

def build_otp_scam_call() -> list[int]:
    """
    Deepfake-voiced caller claiming to be from a bank, requesting OTP.
    Transcript context:
      "Hello, this is SBI customer care. Your account shows suspicious activity.
       To secure your account immediately, please share the OTP sent to your
       registered mobile number."
    Signal: OTP_REQUEST + IMPERSONATION, deepfake voice artefacts
    Duration: ~22 s
    """
    rng_seed = 42
    random.seed(rng_seed)

    segments: list[int] = []
    # Ring tone simulation (two 440 Hz bursts)
    segments += tone(440, 0.4, amplitude=0.15) + silence(0.2) + tone(440, 0.4, amplitude=0.15) + silence(0.8)

    # Deepfake caller intro (~4 s)
    segments += deepfake_voiced_segment(130, 1.2)   # "Hello,"
    segments += silence(0.15)
    segments += deepfake_voiced_segment(120, 1.5)   # "this is SBI customer care."
    segments += silence(0.25)

    # Scam escalation (~5 s)
    segments += deepfake_voiced_segment(125, 2.0)   # "Your account shows suspicious activity."
    segments += silence(0.2)

    # OTP request phrase — higher urgency pitch
    segments += deepfake_voiced_segment(145, 2.5)   # "Please share the OTP now."
    segments += silence(0.3)
    segments += deepfake_voiced_segment(150, 1.8)   # "immediately to secure your account."
    segments += silence(0.5)

    # Simulated user response (real voice, lower pitch)
    segments += voiced_segment(110, 5, 0.9)         # user hesitation
    segments += silence(0.2)
    segments += voiced_segment(115, 5, 1.1)         # user speaking

    # Caller confirms (deepfake)
    segments += silence(0.3)
    segments += deepfake_voiced_segment(135, 1.5)   # "Thank you. Your OTP has been verified."
    segments += silence(0.8)

    return add_noise(apply_bandpass_telephony(segments), snr_db=22)


def build_bank_impersonation_call() -> list[int]:
    """
    Caller claims to be RBI official, pressures for account details + transfer.
    Signal: IMPERSONATION + FINANCIAL_PRESSURE
    Duration: ~28 s
    """
    random.seed(7)
    segments: list[int] = []

    # Ringing
    segments += tone(480, 0.3, amplitude=0.12) + silence(0.15) + tone(480, 0.3, amplitude=0.12) + silence(1.0)

    # Deep official-sounding (deepfake, 115 Hz fundamental)
    segments += deepfake_voiced_segment(115, 1.5)   # "Hello, this is RBI enforcement division."
    segments += silence(0.2)
    segments += deepfake_voiced_segment(118, 2.0)   # "We have detected fraudulent transactions."
    segments += silence(0.3)
    segments += deepfake_voiced_segment(120, 2.5)   # "Your account will be frozen in 30 minutes."
    segments += silence(0.2)
    segments += deepfake_voiced_segment(125, 2.0)   # "Transfer funds to safe RBI account."
    segments += silence(0.4)

    # User reply (real voice)
    segments += voiced_segment(108, 6, 1.2)
    segments += silence(0.25)
    segments += voiced_segment(112, 5, 0.9)

    # Caller pushes harder
    segments += silence(0.2)
    segments += deepfake_voiced_segment(130, 1.8)   # "This is urgent, sir/madam."
    segments += silence(0.15)
    segments += deepfake_voiced_segment(128, 2.2)   # "Transfer ₹50,000 now or face arrest."
    segments += silence(0.8)

    # End tone
    segments += tone(350, 0.5, amplitude=0.1) + silence(0.3)

    return add_noise(apply_bandpass_telephony(segments), snr_db=19)


def build_urgency_threat_call() -> list[int]:
    """
    Caller creates extreme urgency — electricity cutoff / courier scam.
    Signal: URGENCY (no deepfake — real human voice)
    Duration: ~20 s
    """
    random.seed(13)
    segments: list[int] = []

    segments += tone(425, 0.35, amplitude=0.1) + silence(0.2) + tone(425, 0.35, amplitude=0.1) + silence(0.9)

    # Real human voice (voiced_segment, not deepfake)
    segments += voiced_segment(140, 7, 1.3, jitter=0.012)  # "Your electricity supply will be disconnected!"
    segments += silence(0.15)
    segments += voiced_segment(145, 7, 1.5, jitter=0.015)  # "Press 1 immediately to stop disconnection."
    segments += silence(0.3)

    # DTMF-like beep simulation (dual tone)
    segments += tone(697, 0.1, amplitude=0.3) + tone(1209, 0.1, amplitude=0.3)  # DTMF '1'
    segments += silence(0.2)

    segments += voiced_segment(148, 6, 1.8, jitter=0.01)   # "Your complaint has been registered."
    segments += silence(0.2)
    segments += voiced_segment(150, 6, 1.5, jitter=0.012)  # "Pay ₹1499 penalty to avoid disconnection."
    segments += silence(0.6)

    segments += voiced_segment(138, 5, 1.0, jitter=0.008)
    segments += silence(0.8)

    return add_noise(apply_bandpass_telephony(segments), snr_db=21)


def build_legitimate_call() -> list[int]:
    """
    Genuine conversation — friend calling. SAFE signal.
    Real human voice characteristics: jitter, irregular rhythm.
    Duration: ~25 s
    """
    random.seed(99)
    segments: list[int] = []

    # Dial tone
    segments += tone(440, 0.3, amplitude=0.08) + silence(0.2) + tone(440, 0.3, amplitude=0.08) + silence(0.7)

    # Natural conversation — alternating speakers
    for _ in range(3):
        dur = random.uniform(1.0, 2.5)
        fund = random.uniform(100, 200)
        jit = random.uniform(0.015, 0.025)
        segments += voiced_segment(fund, random.randint(5, 8), dur, amplitude=random.uniform(0.3, 0.45), jitter=jit)
        segments += silence(random.uniform(0.2, 0.5))
        # Other speaker
        dur2 = random.uniform(0.8, 2.0)
        fund2 = random.uniform(180, 280)
        segments += voiced_segment(fund2, random.randint(4, 7), dur2, amplitude=random.uniform(0.28, 0.42), jitter=random.uniform(0.018, 0.028))
        segments += silence(random.uniform(0.15, 0.4))

    # Laugh / filler (short high-freq burst)
    segments += voiced_segment(260, 4, 0.5, amplitude=0.3, jitter=0.03)
    segments += silence(0.3)
    segments += voiced_segment(180, 5, 1.5, jitter=0.02)
    segments += silence(0.6)

    return add_noise(apply_bandpass_telephony(segments), snr_db=25)


def build_deepfake_only_call() -> list[int]:
    """
    Synthetic voice (TTS deepfake), but content is harmless product promo.
    Tests: high deepfake confidence, low NLP risk → moderate fused score.
    Duration: ~18 s
    """
    random.seed(55)
    segments: list[int] = []

    segments += tone(440, 0.3, amplitude=0.1) + silence(0.5)

    # Highly periodic TTS-like voice
    for freq, dur in [(120, 1.8), (118, 2.0), (122, 1.5), (119, 2.2), (121, 1.6), (120, 1.9)]:
        segments += deepfake_voiced_segment(freq, dur, amplitude=0.36)
        segments += silence(0.18)

    segments += silence(0.8)
    return add_noise(apply_bandpass_telephony(segments), snr_db=23)


def build_hindi_english_scam_call() -> list[int]:
    """
    Code-switched Hindi/English scam (common in India).
    Two speakers: scammer (deepfake, ~125 Hz) + victim (real, ~160 Hz female).
    Signal: OTP_REQUEST + URGENCY
    Duration: ~30 s
    """
    random.seed(21)
    segments: list[int] = []

    segments += tone(450, 0.4, amplitude=0.12) + silence(0.2) + tone(450, 0.4, amplitude=0.12) + silence(1.0)

    # Scammer (deepfake)
    segments += deepfake_voiced_segment(125, 1.8)   # "Namaste, aapka account..."
    segments += silence(0.2)
    segments += deepfake_voiced_segment(128, 2.2)   # "...suspicious activity detect hua hai."
    segments += silence(0.3)

    # Victim (real voice, higher pitch female)
    segments += voiced_segment(195, 6, 1.0, jitter=0.022)
    segments += silence(0.2)
    segments += voiced_segment(200, 5, 0.8, jitter=0.019)
    segments += silence(0.15)

    # Scammer escalates
    segments += deepfake_voiced_segment(132, 2.5)   # "Turant OTP share karo..."
    segments += silence(0.2)
    segments += deepfake_voiced_segment(135, 1.8)   # "...warna account permanently block hoga."
    segments += silence(0.3)

    # Victim gives OTP (panicked)
    segments += voiced_segment(205, 7, 1.5, jitter=0.025, amplitude=0.38)
    segments += silence(0.3)
    segments += voiced_segment(198, 6, 1.2, jitter=0.02, amplitude=0.35)
    segments += silence(0.5)

    # Scammer exits
    segments += deepfake_voiced_segment(120, 1.2)
    segments += silence(0.8)

    return add_noise(apply_bandpass_telephony(segments), snr_db=20)


# ──────────────────────────── manifest ───────────────────────────────────────

DEMO_CALLS = [
    {
        "filename": "demo_01_otp_scam_deepfake.wav",
        "label": "fake",
        "builder": build_otp_scam_call,
        "description": "OTP fraud call — deepfake voice impersonating SBI",
        "expected_signals": ["OTP_REQUEST", "IMPERSONATION"],
        "expected_peak_risk": "~0.88",
        "language": "en",
        "duration_hint": "~22s",
    },
    {
        "filename": "demo_02_bank_impersonation.wav",
        "label": "fake",
        "builder": build_bank_impersonation_call,
        "description": "RBI impersonation with financial pressure & arrest threat",
        "expected_signals": ["IMPERSONATION", "FINANCIAL_PRESSURE"],
        "expected_peak_risk": "~0.91",
        "language": "en",
        "duration_hint": "~28s",
    },
    {
        "filename": "demo_03_urgency_threat.wav",
        "label": "fake",
        "builder": build_urgency_threat_call,
        "description": "Electricity disconnection scam — real voice, high urgency",
        "expected_signals": ["URGENCY"],
        "expected_peak_risk": "~0.74",
        "language": "en",
        "duration_hint": "~20s",
    },
    {
        "filename": "demo_04_legitimate_call.wav",
        "label": "real",
        "builder": build_legitimate_call,
        "description": "Genuine friendly conversation — control / SAFE sample",
        "expected_signals": ["SAFE"],
        "expected_peak_risk": "~0.08",
        "language": "en",
        "duration_hint": "~25s",
    },
    {
        "filename": "demo_05_deepfake_only_promo.wav",
        "label": "fake",
        "builder": build_deepfake_only_call,
        "description": "TTS deepfake voice — benign content, tests voice-only detection",
        "expected_signals": [],
        "expected_peak_risk": "~0.45",
        "language": "en",
        "duration_hint": "~18s",
    },
    {
        "filename": "demo_06_hindi_english_otp.wav",
        "label": "fake",
        "builder": build_hindi_english_scam_call,
        "description": "Code-switched Hindi/English scam — OTP + urgency (India-specific)",
        "expected_signals": ["OTP_REQUEST", "URGENCY"],
        "expected_peak_risk": "~0.86",
        "language": "hi",
        "duration_hint": "~30s",
    },
]


# ──────────────────────────── runner ─────────────────────────────────────────

def main():
    # Ensure we run from the project root
    script_dir = os.path.dirname(os.path.abspath(__file__))
    project_root = os.path.dirname(script_dir)
    os.chdir(project_root)

    os.makedirs(DEMO_DIR, exist_ok=True)
    for d in OUTPUT_DIRS.values():
        os.makedirs(d, exist_ok=True)

    print("=" * 60)
    print("EchoShield Demo Audio Generator")
    print("=" * 60)

    for call in DEMO_CALLS:
        print(f"\n>> Generating: {call['filename']}")
        print(f"   {call['description']}")

        samples = call["builder"]()

        # Primary output: training data directory (labelled)
        primary_path = os.path.join(OUTPUT_DIRS[call["label"]], call["filename"])
        write_wav(primary_path, samples)
        size_kb = os.path.getsize(primary_path) / 1024
        print(f"   OK  Saved -> {primary_path}  ({size_kb:.1f} KB)")

        # Copy to quick-access demo directory
        demo_path = os.path.join(DEMO_DIR, call["filename"])
        shutil.copy2(primary_path, demo_path)
        print(f"   OK  Copy  -> {demo_path}")

        print(f"   Expected signals : {call['expected_signals']}")
        print(f"   Expected risk    : {call['expected_peak_risk']}")
        print(f"   Language         : {call['language']}")
        print(f"   Duration         : {call['duration_hint']}")

    # Write manifest JSON
    import json
    manifest = []
    for call in DEMO_CALLS:
        manifest.append({
            "filename": call["filename"],
            "label": call["label"],
            "description": call["description"],
            "expected_signals": call["expected_signals"],
            "expected_peak_risk": call["expected_peak_risk"],
            "language": call["language"],
            "duration_hint": call["duration_hint"],
            "demo_path": os.path.join(DEMO_DIR, call["filename"]),
            "training_path": os.path.join(OUTPUT_DIRS[call["label"]], call["filename"]),
        })

    manifest_path = os.path.join(DEMO_DIR, "manifest.json")
    with open(manifest_path, "w") as f:
        json.dump(manifest, f, indent=2)
    print(f"\nOK Manifest written -> {manifest_path}")

    print("\n" + "=" * 60)
    print(f"Generated {len(DEMO_CALLS)} demo recordings.")
    print("Quick-access directory: scripts/demo_recordings/")
    print("Training data directories:")
    for label, path in OUTPUT_DIRS.items():
        count = len([c for c in DEMO_CALLS if c["label"] == label])
        print(f"  [{label}] {path}  ({count} files)")
    print("=" * 60)


if __name__ == "__main__":
    main()
