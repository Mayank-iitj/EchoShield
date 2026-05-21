"""
EchoShield — Demo Report Seeder
=================================
Seeds the database with realistic pre-analyzed CallReport rows that
correspond to each demo WAV recording.  Run AFTER the backend has
started at least once (so tables exist) and AFTER generate_demo_audio.py.

Usage:
    python scripts/seed_demo_reports.py [--db-path echoshield.db]

The device_id used is "DEMO_DEVICE_001" so you can filter history with:
    GET /reports/history/DEMO_DEVICE_001
"""

import asyncio
import hashlib
import uuid
import argparse
from datetime import datetime, UTC, timedelta
import sys
import os

# Allow running from any working directory
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from sqlalchemy.ext.asyncio import create_async_engine, async_sessionmaker, AsyncSession
from sqlalchemy.dialects.sqlite import insert as sqlite_upsert
from backend.app.db.models import Base, CallReport, ScamNumber

# ──────────────────────────── demo data ──────────────────────────────────────

DEMO_DEVICE_ID = "DEMO_DEVICE_001"

# Fake phone numbers — will be hashed server-side (not stored raw)
# We use deterministic IDs for idempotency based on the number_hash
DEMO_REPORTS = [
    {
        "caller_number": "+91-9800000001",
        "call_timestamp_offset_hours": -1,        # 1 hour ago
        "duration_seconds": 22,
        "peak_risk_score": 0.882,
        "alert_triggered": True,
        "primary_signals": ["OTP_REQUEST", "IMPERSONATION"],
        "deepfake_confidence": 0.91,
        "social_engineering_confidence": 0.87,
        "detected_language": "en",
        "user_reported_as_scam": True,
        "transcript_summary": (
            "Caller claimed to be SBI customer care. Reported suspicious account activity "
            "and urgently requested the OTP sent to the victim's mobile number. "
            "Voice analysis indicates high deepfake probability (0.91). "
            "Recommend: block number, report to TRAI."
        ),
        "window_results": [
            {"window_index": 0, "timestamp_offset": 0.0,  "fused_score": 0.61, "deepfake_prob": 0.88, "nlp_signal": "IMPERSONATION"},
            {"window_index": 1, "timestamp_offset": 3.0,  "fused_score": 0.79, "deepfake_prob": 0.90, "nlp_signal": "OTP_REQUEST"},
            {"window_index": 2, "timestamp_offset": 6.0,  "fused_score": 0.88, "deepfake_prob": 0.93, "nlp_signal": "OTP_REQUEST"},
            {"window_index": 3, "timestamp_offset": 9.0,  "fused_score": 0.85, "deepfake_prob": 0.91, "nlp_signal": "OTP_REQUEST"},
            {"window_index": 4, "timestamp_offset": 12.0, "fused_score": 0.72, "deepfake_prob": 0.89, "nlp_signal": "IMPERSONATION"},
            {"window_index": 5, "timestamp_offset": 15.0, "fused_score": 0.55, "deepfake_prob": 0.87, "nlp_signal": "SAFE"},
            {"window_index": 6, "timestamp_offset": 18.0, "fused_score": 0.42, "deepfake_prob": 0.85, "nlp_signal": "SAFE"},
        ],
    },
    {
        "caller_number": "+91-9800000002",
        "call_timestamp_offset_hours": -3,
        "duration_seconds": 28,
        "peak_risk_score": 0.913,
        "alert_triggered": True,
        "primary_signals": ["IMPERSONATION", "FINANCIAL_PRESSURE"],
        "deepfake_confidence": 0.87,
        "social_engineering_confidence": 0.93,
        "detected_language": "en",
        "user_reported_as_scam": True,
        "transcript_summary": (
            "Caller impersonated RBI enforcement division. Claimed fraudulent transactions "
            "were detected and threatened account freeze + arrest unless ₹50,000 was transferred "
            "to a 'safe RBI account'. Classic advance-fee / vishing attack. "
            "Voice analysis: deepfake confidence 0.87."
        ),
        "window_results": [
            {"window_index": 0, "timestamp_offset": 0.0,  "fused_score": 0.58, "deepfake_prob": 0.82, "nlp_signal": "IMPERSONATION"},
            {"window_index": 1, "timestamp_offset": 3.0,  "fused_score": 0.77, "deepfake_prob": 0.85, "nlp_signal": "FINANCIAL_PRESSURE"},
            {"window_index": 2, "timestamp_offset": 6.0,  "fused_score": 0.91, "deepfake_prob": 0.88, "nlp_signal": "FINANCIAL_PRESSURE"},
            {"window_index": 3, "timestamp_offset": 9.0,  "fused_score": 0.89, "deepfake_prob": 0.87, "nlp_signal": "IMPERSONATION"},
            {"window_index": 4, "timestamp_offset": 12.0, "fused_score": 0.83, "deepfake_prob": 0.86, "nlp_signal": "FINANCIAL_PRESSURE"},
            {"window_index": 5, "timestamp_offset": 15.0, "fused_score": 0.79, "deepfake_prob": 0.87, "nlp_signal": "URGENCY"},
            {"window_index": 6, "timestamp_offset": 18.0, "fused_score": 0.64, "deepfake_prob": 0.84, "nlp_signal": "SAFE"},
            {"window_index": 7, "timestamp_offset": 21.0, "fused_score": 0.45, "deepfake_prob": 0.83, "nlp_signal": "SAFE"},
        ],
    },
    {
        "caller_number": "+91-9800000003",
        "call_timestamp_offset_hours": -6,
        "duration_seconds": 20,
        "peak_risk_score": 0.741,
        "alert_triggered": True,
        "primary_signals": ["URGENCY"],
        "deepfake_confidence": 0.18,
        "social_engineering_confidence": 0.78,
        "detected_language": "en",
        "user_reported_as_scam": True,
        "transcript_summary": (
            "Recorded IVR-style threat: electricity supply disconnection in 30 minutes "
            "unless ₹1499 penalty paid. Real human voice — no deepfake artefacts detected. "
            "High NLP urgency signal. Common utility scam pattern."
        ),
        "window_results": [
            {"window_index": 0, "timestamp_offset": 0.0,  "fused_score": 0.52, "deepfake_prob": 0.14, "nlp_signal": "URGENCY"},
            {"window_index": 1, "timestamp_offset": 3.0,  "fused_score": 0.74, "deepfake_prob": 0.17, "nlp_signal": "URGENCY"},
            {"window_index": 2, "timestamp_offset": 6.0,  "fused_score": 0.72, "deepfake_prob": 0.19, "nlp_signal": "URGENCY"},
            {"window_index": 3, "timestamp_offset": 9.0,  "fused_score": 0.68, "deepfake_prob": 0.18, "nlp_signal": "FINANCIAL_PRESSURE"},
            {"window_index": 4, "timestamp_offset": 12.0, "fused_score": 0.55, "deepfake_prob": 0.16, "nlp_signal": "SAFE"},
        ],
    },
    {
        "caller_number": "+91-9800000004",
        "call_timestamp_offset_hours": -8,
        "duration_seconds": 25,
        "peak_risk_score": 0.079,
        "alert_triggered": False,
        "primary_signals": [],
        "deepfake_confidence": 0.06,
        "social_engineering_confidence": 0.04,
        "detected_language": "en",
        "user_reported_as_scam": False,
        "transcript_summary": (
            "Genuine conversation between two people. Natural voice characteristics "
            "(pitch jitter, irregular rhythm). No scam signals detected. "
            "Low deepfake probability (0.06). Classified as SAFE."
        ),
        "window_results": [
            {"window_index": 0, "timestamp_offset": 0.0,  "fused_score": 0.07, "deepfake_prob": 0.05, "nlp_signal": "SAFE"},
            {"window_index": 1, "timestamp_offset": 3.0,  "fused_score": 0.08, "deepfake_prob": 0.06, "nlp_signal": "SAFE"},
            {"window_index": 2, "timestamp_offset": 6.0,  "fused_score": 0.07, "deepfake_prob": 0.07, "nlp_signal": "SAFE"},
            {"window_index": 3, "timestamp_offset": 9.0,  "fused_score": 0.09, "deepfake_prob": 0.06, "nlp_signal": "SAFE"},
            {"window_index": 4, "timestamp_offset": 12.0, "fused_score": 0.06, "deepfake_prob": 0.05, "nlp_signal": "SAFE"},
        ],
    },
    {
        "caller_number": "+91-9800000005",
        "call_timestamp_offset_hours": -12,
        "duration_seconds": 18,
        "peak_risk_score": 0.448,
        "alert_triggered": False,
        "primary_signals": [],
        "deepfake_confidence": 0.82,
        "social_engineering_confidence": 0.07,
        "detected_language": "en",
        "user_reported_as_scam": None,
        "transcript_summary": (
            "Highly synthetic TTS voice (deepfake confidence: 0.82) delivering "
            "a product promotional message. No social engineering detected. "
            "Moderate fused risk due to deepfake voice alone — below alert threshold. "
            "Possible robocall / telemarketing."
        ),
        "window_results": [
            {"window_index": 0, "timestamp_offset": 0.0,  "fused_score": 0.38, "deepfake_prob": 0.79, "nlp_signal": "SAFE"},
            {"window_index": 1, "timestamp_offset": 3.0,  "fused_score": 0.44, "deepfake_prob": 0.82, "nlp_signal": "SAFE"},
            {"window_index": 2, "timestamp_offset": 6.0,  "fused_score": 0.45, "deepfake_prob": 0.83, "nlp_signal": "SAFE"},
            {"window_index": 3, "timestamp_offset": 9.0,  "fused_score": 0.43, "deepfake_prob": 0.81, "nlp_signal": "SAFE"},
            {"window_index": 4, "timestamp_offset": 12.0, "fused_score": 0.39, "deepfake_prob": 0.80, "nlp_signal": "SAFE"},
        ],
    },
    {
        "caller_number": "+91-9800000006",
        "call_timestamp_offset_hours": -18,
        "duration_seconds": 30,
        "peak_risk_score": 0.862,
        "alert_triggered": True,
        "primary_signals": ["OTP_REQUEST", "URGENCY"],
        "deepfake_confidence": 0.89,
        "social_engineering_confidence": 0.88,
        "detected_language": "hi",
        "user_reported_as_scam": True,
        "transcript_summary": (
            "Code-switched Hindi/English scam call. Caller (deepfake voice, 0.89 confidence) "
            "used phrases like 'aapka account suspicious activity detect hua hai' and "
            "'turant OTP share karo warna account permanently block hoga'. "
            "Victim appeared to share OTP mid-call. High-severity alert."
        ),
        "window_results": [
            {"window_index": 0, "timestamp_offset": 0.0,  "fused_score": 0.55, "deepfake_prob": 0.84, "nlp_signal": "IMPERSONATION"},
            {"window_index": 1, "timestamp_offset": 3.0,  "fused_score": 0.74, "deepfake_prob": 0.87, "nlp_signal": "OTP_REQUEST"},
            {"window_index": 2, "timestamp_offset": 6.0,  "fused_score": 0.86, "deepfake_prob": 0.90, "nlp_signal": "OTP_REQUEST"},
            {"window_index": 3, "timestamp_offset": 9.0,  "fused_score": 0.85, "deepfake_prob": 0.89, "nlp_signal": "URGENCY"},
            {"window_index": 4, "timestamp_offset": 12.0, "fused_score": 0.88, "deepfake_prob": 0.91, "nlp_signal": "OTP_REQUEST"},
            {"window_index": 5, "timestamp_offset": 15.0, "fused_score": 0.79, "deepfake_prob": 0.88, "nlp_signal": "URGENCY"},
            {"window_index": 6, "timestamp_offset": 18.0, "fused_score": 0.65, "deepfake_prob": 0.87, "nlp_signal": "SAFE"},
            {"window_index": 7, "timestamp_offset": 21.0, "fused_score": 0.48, "deepfake_prob": 0.85, "nlp_signal": "SAFE"},
        ],
    },
]


# ──────────────────────────── seeder ─────────────────────────────────────────

async def seed(db_url: str):
    engine = create_async_engine(db_url, echo=False, future=True)
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)

    SessionLocal = async_sessionmaker(bind=engine, class_=AsyncSession, expire_on_commit=False)
    now = datetime.now(UTC)

    async with SessionLocal() as session:
        call_reports_to_upsert = []
        scam_numbers_to_upsert = []

        for idx, rdata in enumerate(DEMO_REPORTS):
            number_hash = hashlib.sha256(rdata["caller_number"].encode()).hexdigest()
            call_ts = now + timedelta(hours=rdata["call_timestamp_offset_hours"])
            
            # Deterministic ID for idempotency
            report_id = f"DEMO-{hashlib.md5(f'{DEMO_DEVICE_ID}-{rdata['caller_number']}-{rdata['call_timestamp_offset_hours']}'.encode()).hexdigest()[:12].upper()}"

            call_reports_to_upsert.append({
                "id": report_id,
                "device_id": DEMO_DEVICE_ID,
                "call_timestamp": call_ts,
                "caller_number_hash": number_hash,
                "duration_seconds": rdata["duration_seconds"],
                "peak_risk_score": rdata["peak_risk_score"],
                "alert_triggered": rdata["alert_triggered"],
                "primary_signals": rdata["primary_signals"],
                "deepfake_confidence": rdata["deepfake_confidence"],
                "social_engineering_confidence": rdata["social_engineering_confidence"],
                "detected_language": rdata["detected_language"],
                "transcript_summary": rdata["transcript_summary"],
                "user_reported_as_scam": rdata["user_reported_as_scam"],
                "created_at": now
            })

            # Add to scam numbers table if flagged
            if rdata["alert_triggered"] or rdata["user_reported_as_scam"]:
                scam_numbers_to_upsert.append({
                    "id": str(uuid.uuid5(uuid.NAMESPACE_DNS, number_hash)),
                    "number_hash": number_hash,
                    "report_count": max(1, idx + 1),
                    "scam_types": rdata["primary_signals"],
                    "first_reported": call_ts,
                    "last_reported": call_ts,
                    "confidence_level": min(0.50 + (idx + 1) * 0.06, 0.99),
                })

        try:
            # Batch upsert CallReports
            if call_reports_to_upsert:
                stmt_reports = sqlite_upsert(CallReport).values(call_reports_to_upsert)
                stmt_reports = stmt_reports.on_conflict_do_nothing(index_elements=['id'])
                await session.execute(stmt_reports)

            # Batch upsert ScamNumbers
            if scam_numbers_to_upsert:
                stmt_scams = sqlite_upsert(ScamNumber).values(scam_numbers_to_upsert)
                stmt_scams = stmt_scams.on_conflict_do_nothing(index_elements=['number_hash'])
                await session.execute(stmt_scams)

            await session.commit()
            print(f"\nOK Idempotently seeded/updated {len(DEMO_REPORTS)} demo call reports.")
        except Exception as e:
            await session.rollback()
            print(f"\nERROR Failed to seed database: {e}")
            raise

    await engine.dispose()


def main():
    parser = argparse.ArgumentParser(description="Seed EchoShield DB with demo call reports")
    parser.add_argument(
        "--db-path",
        default="echoshield.db",
        help="Path to the SQLite database file (default: echoshield.db)",
    )
    args = parser.parse_args()

    db_url = f"sqlite+aiosqlite:///{os.path.abspath(args.db_path)}"
    print("=" * 60)
    print("EchoShield Demo Report Seeder")
    print("=" * 60)
    print(f"Database : {db_url}")
    print(f"Device   : {DEMO_DEVICE_ID}")
    print(f"Records  : {len(DEMO_REPORTS)}")
    print()

    asyncio.run(seed(db_url))

    print()
    print("Dashboard URLs to verify:")
    print("  GET /reports/history/DEMO_DEVICE_001")
    print("  GET /reports/stats?device_id=DEMO_DEVICE_001")
    print("  GET /reports/stats  (all devices)")
    print("=" * 60)


if __name__ == "__main__":
    main()
