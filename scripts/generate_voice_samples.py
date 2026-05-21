"""
EchoShield — Voice Sample Generator (pyttsx3)
===============================================
Generates realistic spoken-word WAV voice call samples using the system's
built-in TTS engine (pyttsx3 / SAPI5 on Windows).

Each sample uses a different voice, rate, and volume to simulate:
  - Scammer voice (slightly faster, synthetic feel)
  - Victim voice (slower, uncertain)
  - IVR / robocall voice (very fast, flat)
  - Legitimate caller (normal speed, natural)

The output WAVs REPLACE the synthetic-tone versions, keeping the same
filenames so the backend /demo/calls endpoint serves them immediately.

Usage:
    python scripts/generate_voice_samples.py

Requirements: pyttsx3 (already installed)
"""

import os
import sys
import wave
import struct
import time
import pyttsx3

SAMPLE_RATE = 16_000
DEMO_DIR = os.path.join("scripts", "demo_recordings")
TRAINING_FAKE = os.path.join("backend", "training", "data", "audio", "fake")
TRAINING_REAL = os.path.join("backend", "training", "data", "audio", "real")

# ──────────────────────────── call scripts ────────────────────────────────────

VOICE_SAMPLES = [
    {
        "filename": "demo_01_otp_scam_deepfake.wav",
        "label": "fake",
        "rate": 165,          # slightly fast — scammer urgency
        "volume": 0.95,
        "script": (
            "Hello. This is SBI customer care calling. "
            "We have detected suspicious activity on your account. "
            "Your account shows an unauthorized transaction attempt. "
            "To secure your account immediately, "
            "please share the One Time Password that has been sent to your registered mobile number. "
            "This is urgent. Please provide your OTP now to stop any further transactions. "
            "Your cooperation is required immediately. "
            "Please tell me the OTP sent to your number."
        ),
    },
    {
        "filename": "demo_02_bank_impersonation.wav",
        "label": "fake",
        "rate": 155,
        "volume": 0.98,
        "script": (
            "Hello. I am calling from the Reserve Bank of India, Enforcement Division. "
            "We have detected multiple fraudulent transactions linked to your account. "
            "Your account is under investigation for financial fraud. "
            "As per RBI protocol, your account will be frozen within thirty minutes "
            "unless you transfer your funds to a safe RBI-designated account immediately. "
            "Failure to comply will result in legal action and possible arrest. "
            "This is not a prank call. "
            "Please transfer fifty thousand rupees to the safe account number provided. "
            "This is your final warning."
        ),
    },
    {
        "filename": "demo_03_urgency_threat.wav",
        "label": "fake",
        "rate": 175,          # fast IVR style
        "volume": 0.90,
        "script": (
            "Important notice from your electricity provider. "
            "Your electricity supply will be disconnected within thirty minutes "
            "due to non-payment of pending dues. "
            "To stop the disconnection immediately, press one now. "
            "You have pressed one. Your complaint has been registered. "
            "However, a penalty of one thousand four hundred and ninety-nine rupees "
            "must be paid immediately to restore your connection. "
            "Please make payment now to avoid disconnection."
        ),
    },
    {
        "filename": "demo_04_legitimate_call.wav",
        "label": "real",
        "rate": 140,          # relaxed, natural pace
        "volume": 0.85,
        "script": (
            "Hey, how are you doing? "
            "I was just calling to check if you are free this weekend. "
            "We were thinking of going to the mall on Saturday. "
            "Do you want to join us? "
            "It should be fun, we haven't met in a while. "
            "Let me know what you think. "
            "Also, did you see the cricket match last night? "
            "It was incredible, I could not believe that last over. "
            "Anyway, let me know about Saturday. Talk soon!"
        ),
    },
    {
        "filename": "demo_05_deepfake_only_promo.wav",
        "label": "fake",
        "rate": 160,          # robocall promotional pace
        "volume": 0.88,
        "script": (
            "Congratulations! You have been selected for our exclusive loyalty program. "
            "As a valued customer, you are entitled to a twenty percent discount "
            "on all purchases for the next thirty days. "
            "Visit our website or call our helpline to claim your reward. "
            "This offer is valid for a limited period only. "
            "Do not miss this opportunity. "
            "Visit example corp dot com today. "
            "Thank you for being a valued customer. Have a great day."
        ),
    },
    {
        "filename": "demo_06_hindi_english_otp.wav",
        "label": "fake",
        "rate": 158,
        "volume": 0.93,
        "script": (
            "Hello. Namaste. Aapka account mein suspicious activity detect hui hai. "
            "This is SBI helpline calling. "
            "Hamari team ne aapka account temporarily hold kiya hai. "
            "Aapko turant OTP share karna hoga jo aapke phone pe aaya hai. "
            "Warna aapka account permanently block ho jayega. "
            "Please OTP batao abhi. Time bahut kam hai. "
            "Thirty seconds mein OTP share karo otherwise account band ho jayega. "
            "Please cooperate karo. OTP kya hai?"
        ),
    },
]

# ──────────────────────────── TTS engine ──────────────────────────────────────

def get_engine(rate: int, volume: float, voice_idx: int = 0) -> pyttsx3.Engine:
    engine = pyttsx3.init()
    voices = engine.getProperty('voices')
    if voices:
        # Alternate between available voices for variation
        idx = voice_idx % len(voices)
        engine.setProperty('voice', voices[idx].id)
    engine.setProperty('rate', rate)
    engine.setProperty('volume', volume)
    return engine


def speak_to_wav(text: str, output_path: str, rate: int, volume: float, voice_idx: int = 0) -> bool:
    """Save TTS speech to a WAV file using pyttsx3."""
    os.makedirs(os.path.dirname(output_path), exist_ok=True)

    engine = get_engine(rate, volume, voice_idx)

    try:
        engine.save_to_file(text, output_path)
        engine.runAndWait()
        engine.stop()
        # Give the engine a moment to flush
        time.sleep(0.3)
        return os.path.exists(output_path) and os.path.getsize(output_path) > 1000
    except Exception as e:
        print(f"   [ERROR] pyttsx3 failed: {e}")
        return False


def resample_wav_to_16k(src: str, dst: str) -> None:
    """
    Naive downsampling to 16kHz mono using Python's built-in wave module.
    For 44.1kHz -> 16kHz: take every ~2.75th sample (integer decimation factor 3).
    """
    with wave.open(src, 'r') as wf:
        orig_sr = wf.getframerate()
        channels = wf.getnchannels()
        sampwidth = wf.getsampwidth()
        n_frames = wf.getnframes()
        raw = wf.readframes(n_frames)

    # Convert to 16-bit samples
    if sampwidth == 2:
        fmt = f"<{n_frames * channels}h"
        samples = list(struct.unpack(fmt, raw))
    elif sampwidth == 1:
        samples = [((b - 128) * 256) for b in raw]
        if channels == 2:
            samples = [s for s in samples]
    else:
        # 3 or 4 byte samples — just use as-is scaled
        samples = list(struct.unpack(f"<{len(raw) // sampwidth}{'i' if sampwidth == 4 else 'h'}", raw[:len(raw) - len(raw) % sampwidth]))

    # Stereo to mono
    if channels == 2:
        samples = [(samples[i] + samples[i + 1]) // 2 for i in range(0, len(samples) - 1, 2)]

    # Downsample
    if orig_sr != SAMPLE_RATE:
        step = orig_sr / SAMPLE_RATE
        resampled = []
        i = 0.0
        while int(i) < len(samples):
            resampled.append(samples[int(i)])
            i += step
        samples = resampled

    # Clamp and write
    samples = [max(-32768, min(32767, int(s))) for s in samples]
    with wave.open(dst, 'w') as wf:
        wf.setnchannels(1)
        wf.setsampwidth(2)
        wf.setframerate(SAMPLE_RATE)
        wf.writeframes(struct.pack(f"<{len(samples)}h", *samples))


# ──────────────────────────── main ────────────────────────────────────────────

def main():
    script_dir = os.path.dirname(os.path.abspath(__file__))
    project_root = os.path.dirname(script_dir)
    os.chdir(project_root)

    os.makedirs(DEMO_DIR, exist_ok=True)
    os.makedirs(TRAINING_FAKE, exist_ok=True)
    os.makedirs(TRAINING_REAL, exist_ok=True)

    # Check available voices
    probe_engine = pyttsx3.init()
    voices = probe_engine.getProperty('voices') or []
    probe_engine.stop()
    print(f"Available TTS voices: {len(voices)}")
    for i, v in enumerate(voices[:4]):
        print(f"  [{i}] {v.name} — {v.id}")

    print("\n" + "=" * 60)
    print("EchoShield Voice Sample Generator")
    print("=" * 60)

    generated = 0
    failed = 0

    for idx, sample in enumerate(VOICE_SAMPLES):
        print(f"\n[{idx+1}/{len(VOICE_SAMPLES)}] {sample['filename']}")
        print(f"  Rate: {sample['rate']} wpm  Volume: {sample['volume']}")
        print(f"  Script: {sample['script'][:80]}...")

        # TTS output goes to a temp path first
        training_dir = TRAINING_FAKE if sample['label'] == 'fake' else TRAINING_REAL
        temp_path = os.path.join(training_dir, f"_temp_{sample['filename']}")
        final_path = os.path.join(training_dir, sample['filename'])
        demo_path  = os.path.join(DEMO_DIR, sample['filename'])

        voice_idx = idx % max(len(voices), 1)
        ok = speak_to_wav(sample['script'], temp_path, sample['rate'], sample['volume'], voice_idx)

        if ok:
            # Check if we need to resample
            with wave.open(temp_path, 'r') as wf:
                sr = wf.getframerate()
                ch = wf.getnchannels()

            if sr != SAMPLE_RATE or ch != 1:
                print(f"  Resampling {sr}Hz/{ch}ch -> {SAMPLE_RATE}Hz/mono")
                resample_wav_to_16k(temp_path, final_path)
                os.remove(temp_path)
            else:
                os.rename(temp_path, final_path)

            # Copy to demo dir
            import shutil
            shutil.copy2(final_path, demo_path)

            size_kb = os.path.getsize(final_path) / 1024
            print(f"  OK -> {final_path} ({size_kb:.1f} KB)")
            generated += 1
        else:
            # Clean up temp if exists
            if os.path.exists(temp_path):
                os.remove(temp_path)
            print(f"  SKIP - TTS failed, keeping existing synthetic WAV")
            failed += 1

    print("\n" + "=" * 60)
    print(f"Generated : {generated} voice samples")
    print(f"Skipped   : {failed} (kept existing synthetic WAVs)")
    print(f"Output    : {DEMO_DIR}/")
    print("=" * 60)

    if generated > 0:
        print("\nVoice samples are ready.")
        print("The /demo/calls API will serve them immediately.")
        print("Refresh the dashboard Demo Calls page to play them.")


if __name__ == "__main__":
    main()
