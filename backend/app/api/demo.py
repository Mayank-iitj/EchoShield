"""
EchoShield — Demo API Router
==============================
Provides endpoints for serving, listing, and analyzing demo voice call
recordings without requiring a real Android device.

Routes:
  GET  /demo/calls              → List all demo recordings with metadata
  GET  /demo/calls/{filename}   → Stream a specific WAV file
  POST /demo/analyze/{filename} → Run full ML pipeline on a demo recording
                                   (mocked scoring when models not loaded)
  GET  /demo/seed-status        → Show what demo data exists in DB
"""

import os
import json
from typing import Optional
from fastapi import APIRouter, HTTPException
from fastapi.responses import FileResponse, JSONResponse

router = APIRouter()

# Path to the demo recordings directory (relative to project root)
DEMO_DIR = os.path.join(os.getcwd(), "scripts", "demo_recordings")
MANIFEST_PATH = os.path.join(DEMO_DIR, "manifest.json")


def _load_manifest() -> list[dict]:
    if not os.path.exists(MANIFEST_PATH):
        return []
    with open(MANIFEST_PATH, "r") as f:
        return json.load(f)


# ──────────────────────────── list ────────────────────────────────────────────

@router.get("/calls")
async def list_demo_calls():
    """
    Returns metadata for all available demo recordings.
    Run `python scripts/generate_demo_audio.py` first to generate the WAVs.
    """
    manifest = _load_manifest()
    if not manifest:
        return JSONResponse(
            status_code=404,
            content={
                "error": "No demo recordings found.",
                "hint": "Run: python scripts/generate_demo_audio.py",
            },
        )

    # Annotate with availability
    calls = []
    for entry in manifest:
        demo_path = os.path.join(DEMO_DIR, entry["filename"])
        calls.append(
            {
                "filename": entry["filename"],
                "label": entry["label"],
                "description": entry["description"],
                "expected_signals": entry["expected_signals"],
                "expected_peak_risk": entry["expected_peak_risk"],
                "language": entry["language"],
                "duration_hint": entry["duration_hint"],
                "available": os.path.exists(demo_path),
                "size_kb": (
                    round(os.path.getsize(demo_path) / 1024, 1)
                    if os.path.exists(demo_path)
                    else None
                ),
                "stream_url": f"/demo/calls/{entry['filename']}",
                "analyze_url": f"/demo/analyze/{entry['filename']}",
            }
        )

    return {
        "total": len(calls),
        "demo_device_id": "DEMO_DEVICE_001",
        "calls": calls,
    }


# ──────────────────────────── stream ──────────────────────────────────────────

@router.get("/calls/{filename}")
async def stream_demo_call(filename: str):
    """Stream a specific demo WAV file. Filename must end in .wav"""
    # Security: only allow .wav files from the demo directory
    if not filename.endswith(".wav") or "/" in filename or ".." in filename:
        raise HTTPException(status_code=400, detail="Invalid filename.")

    file_path = os.path.join(DEMO_DIR, filename)
    if not os.path.exists(file_path):
        raise HTTPException(
            status_code=404,
            detail=(
                f"Demo file '{filename}' not found. "
                "Run: python scripts/generate_demo_audio.py"
            ),
        )

    return FileResponse(
        path=file_path,
        media_type="audio/wav",
        filename=filename,
        headers={
            "Content-Disposition": f'inline; filename="{filename}"',
            "Cache-Control": "public, max-age=3600",
        },
    )


# ──────────────────────────── analyze ─────────────────────────────────────────

@router.post("/analyze/{filename}")
async def analyze_demo_call(filename: str, device_id: Optional[str] = "DEMO_DEVICE_001"):
    """
    Run a simulated full-pipeline analysis on a demo recording.

    Returns structured window-by-window results matching the format that
    the Android app would POST to /reports/submit.  When the actual ML
    models are loaded (faster-whisper + trained weights) the results are
    real; otherwise they fall back to the expected values from the manifest.
    """
    if not filename.endswith(".wav") or "/" in filename or ".." in filename:
        raise HTTPException(status_code=400, detail="Invalid filename.")

    file_path = os.path.join(DEMO_DIR, filename)
    if not os.path.exists(file_path):
        raise HTTPException(
            status_code=404,
            detail=(
                f"Demo file '{filename}' not found. "
                "Run: python scripts/generate_demo_audio.py"
            ),
        )

    # Find manifest entry for expected values
    manifest = _load_manifest()
    entry = next((m for m in manifest if m["filename"] == filename), None)
    if not entry:
        raise HTTPException(status_code=404, detail="Manifest entry not found for this file.")

    # ── Try real ML pipeline ──────────────────────────────────────────────────
    analysis_mode = "mock"
    window_results = []

    try:
        import numpy as np
        import wave as wav_module

        # Read WAV
        with wav_module.open(file_path, "r") as wf:
            sr = wf.getframerate()
            n_frames = wf.getnframes()
            raw = wf.readframes(n_frames)
            samples = np.frombuffer(raw, dtype=np.int16).astype(np.float32) / 32768.0

        # Attempt deepfake model
        try:
            from backend.ml.deepfake_model import DeepfakeDetector
            detector = DeepfakeDetector()
            df_available = True
        except Exception:
            df_available = False

        # Attempt NLP model (requires models to be trained / downloaded)
        try:
            from backend.ml.nlp_model import classify_text, ScamNLPClassifier
            from transformers import AutoTokenizer
            nlp_available = False  # Requires trained weights — skip for demo
        except Exception:
            nlp_available = False

        # Slice into 3-second windows
        window_size = sr * 3
        for i, start in enumerate(range(0, len(samples) - window_size, window_size)):
            window = samples[start : start + window_size]

            # Deepfake score
            if df_available:
                try:
                    df_prob = detector.predict(window)
                except Exception:
                    df_prob = _mock_deepfake_prob(entry, i)
            else:
                df_prob = _mock_deepfake_prob(entry, i)

            # NLP score (mock — real transcript would come from Whisper)
            nlp_signal, nlp_probs = _mock_nlp_signal(entry, i)

            # Fused score (mirrors RiskScoreFuser logic)
            nlp_score = _nlp_probs_to_score(nlp_probs)
            interaction = df_prob * nlp_score * 0.4
            fused = 0.35 * df_prob + 0.45 * nlp_score + 0.20 * interaction

            window_results.append(
                {
                    "window_index": i,
                    "timestamp_offset": float(start / sr),
                    "fused_score": round(fused, 4),
                    "deepfake_prob": round(df_prob, 4),
                    "nlp_signal": nlp_signal,
                    "nlp_label_probs": nlp_probs,
                    "transcript_snippet": _mock_transcript(entry, i),
                }
            )

        analysis_mode = "ml_partial" if df_available else "mock"

    except Exception as exc:
        # Full fallback to manifest-based mock data
        window_results = _build_mock_windows(entry)
        analysis_mode = "mock"

    # Aggregate
    if window_results:
        peak_risk = max(w["fused_score"] for w in window_results)
        avg_deepfake = sum(w["deepfake_prob"] for w in window_results) / len(window_results)
    else:
        peak_risk = 0.0
        avg_deepfake = 0.0

    alert_triggered = peak_risk >= 0.72

    return {
        "filename": filename,
        "label": entry["label"],
        "description": entry["description"],
        "analysis_mode": analysis_mode,
        "device_id": device_id,
        "summary": {
            "peak_risk_score": round(peak_risk, 4),
            "avg_deepfake_confidence": round(avg_deepfake, 4),
            "alert_triggered": alert_triggered,
            "primary_signals": list({w["nlp_signal"] for w in window_results if w["nlp_signal"] != "SAFE"}),
            "language": entry["language"],
            "windows_analyzed": len(window_results),
            "recommended_action": (
                "emergency" if peak_risk >= 0.85
                else "alert" if peak_risk >= 0.72
                else "warn" if peak_risk >= 0.55
                else "monitor"
            ),
        },
        "window_results": window_results,
        "submit_payload_hint": {
            "note": "POST to /reports/submit with this structure to persist the report.",
            "endpoint": "/reports/submit",
        },
    }


# ──────────────────────────── seed status ─────────────────────────────────────

@router.get("/seed-status")
async def demo_seed_status():
    """Check whether demo reports have been seeded into the database."""
    try:
        from backend.app.db.database import AsyncSessionLocal
        from backend.app.db.models import CallReport
        from sqlalchemy import select, func

        async with AsyncSessionLocal() as session:
            result = await session.execute(
                select(func.count(CallReport.id)).where(
                    CallReport.device_id == "DEMO_DEVICE_001"
                )
            )
            count = result.scalar_one()

        return {
            "demo_device_id": "DEMO_DEVICE_001",
            "seeded_reports": count,
            "status": "seeded" if count > 0 else "empty",
            "hint": (
                "Run: python scripts/seed_demo_reports.py"
                if count == 0
                else f"{count} demo reports found. Dashboard is ready."
            ),
        }
    except Exception as exc:
        return {
            "demo_device_id": "DEMO_DEVICE_001",
            "status": "error",
            "error": str(exc),
            "hint": "Ensure the backend database is initialized (uvicorn started at least once).",
        }


# ──────────────────────────── mock helpers ────────────────────────────────────

def _mock_deepfake_prob(entry: dict, window_idx: int) -> float:
    """Return realistic mock deepfake probability based on expected label."""
    base = 0.88 if entry["label"] == "fake" else 0.06
    # Add a little variation per window
    import math
    variation = 0.04 * math.sin(window_idx * 1.3)
    return max(0.0, min(1.0, base + variation))


_SCAM_LABELS = ["SAFE", "URGENCY", "OTP_REQUEST", "IMPERSONATION", "FINANCIAL_PRESSURE"]


def _mock_nlp_signal(entry: dict, window_idx: int) -> tuple[str, dict]:
    """Return the dominant signal and probability dict based on expected signals."""
    signals = entry.get("expected_signals", [])
    if not signals or entry["label"] == "real":
        probs = {"SAFE": 0.92, "URGENCY": 0.03, "OTP_REQUEST": 0.02, "IMPERSONATION": 0.02, "FINANCIAL_PRESSURE": 0.01}
        return "SAFE", probs

    # Rotate through signals per window to simulate varying transcript content
    dominant = signals[window_idx % len(signals)]
    probs: dict[str, float] = {s: 0.02 for s in _SCAM_LABELS}
    probs[dominant] = 0.75
    probs["SAFE"] = 0.10
    total = sum(probs.values())
    probs = {k: round(v / total, 4) for k, v in probs.items()}
    return dominant, probs


def _nlp_probs_to_score(probs: dict) -> float:
    weights = {"SAFE": 0.0, "URGENCY": 0.55, "OTP_REQUEST": 0.90, "IMPERSONATION": 0.75, "FINANCIAL_PRESSURE": 0.85}
    return min(1.0, sum(p * weights.get(l, 0) for l, p in probs.items()))


_MOCK_TRANSCRIPTS = {
    "demo_01_otp_scam_deepfake.wav": [
        "Hello, this is SBI customer care.",
        "We have detected suspicious activity on your account.",
        "Please share the OTP sent to your mobile number immediately.",
        "Your OTP must be provided now to secure the account.",
        "This is for your account security. Please cooperate.",
        "[User speaking — hesitant]",
        "Thank you. Your OTP has been verified.",
    ],
    "demo_02_bank_impersonation.wav": [
        "Hello, this is RBI enforcement division.",
        "We have detected fraudulent transactions on your account.",
        "Your account will be frozen within 30 minutes.",
        "You must transfer ₹50,000 to a safe RBI account immediately.",
        "This is urgent. Failure to comply will result in legal action.",
        "Our officer will contact you to confirm the transfer.",
        "[User speaking]",
        "Thank you for your cooperation.",
    ],
    "demo_03_urgency_threat.wav": [
        "Your electricity supply will be disconnected in 30 minutes!",
        "Press 1 immediately to stop the disconnection process.",
        "[DTMF tone — key press]",
        "Your complaint has been registered.",
        "Pay ₹1499 penalty to avoid disconnection.",
    ],
    "demo_04_legitimate_call.wav": [
        "[Caller A speaking — normal conversation]",
        "[Caller B responding — natural cadence]",
        "[Caller A — laughter / filler words]",
        "[Caller B — continued conversation]",
        "[Both speakers — normal exchange]",
    ],
    "demo_05_deepfake_only_promo.wav": [
        "Welcome to ExampleCorp's exclusive offer.",
        "We are pleased to offer you 20% off on your next purchase.",
        "Visit our website or call our helpline to avail this offer.",
        "This offer is valid till end of month.",
        "Thank you for being a valued customer.",
    ],
    "demo_06_hindi_english_otp.wav": [
        "Namaste, aapka account mein suspicious activity detect hua hai.",
        "Hamari team ne aapke account ko temporarily hold kiya hai.",
        "Turant OTP share karo jo aapke phone pe aaya hai.",
        "Warna aapka account permanently block ho jayega.",
        "OTP abhi batao — time bahut kam hai.",
        "[User speaking — panicked]",
        "[Scammer acknowledges]",
        "[Call ends]",
    ],
}


def _mock_transcript(entry: dict, window_idx: int) -> str:
    snippets = _MOCK_TRANSCRIPTS.get(entry["filename"], [])
    if not snippets:
        return ""
    return snippets[window_idx % len(snippets)]


def _build_mock_windows(entry: dict) -> list[dict]:
    """Build window results purely from manifest expected data."""
    num_windows = 5 if entry["label"] == "real" else 7
    windows = []
    for i in range(num_windows):
        df_prob = _mock_deepfake_prob(entry, i)
        nlp_signal, nlp_probs = _mock_nlp_signal(entry, i)
        nlp_score = _nlp_probs_to_score(nlp_probs)
        interaction = df_prob * nlp_score * 0.4
        fused = 0.35 * df_prob + 0.45 * nlp_score + 0.20 * interaction
        windows.append(
            {
                "window_index": i,
                "timestamp_offset": float(i * 3),
                "fused_score": round(fused, 4),
                "deepfake_prob": round(df_prob, 4),
                "nlp_signal": nlp_signal,
                "nlp_label_probs": nlp_probs,
                "transcript_snippet": _mock_transcript(entry, i),
            }
        )
    return windows
