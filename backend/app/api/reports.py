from fastapi import APIRouter, Depends, HTTPException, UploadFile, File, Form
from pydantic import BaseModel
from typing import Optional, List
from datetime import datetime, UTC
import hashlib
import os
import uuid
import aiofiles
from backend.app.db.database import get_db
from backend.app.db.models import CallReport, ScamNumber
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, desc, func
from backend.ml.vishing_detector import VishingDetector
from backend.app.api.ws_manager import manager

from backend.app.config import settings

router = APIRouter()

# Initialize detector (Lazy loading recommended in production)
# Set use_mock=True for testing without heavy model weights
detector = VishingDetector(
    use_mock=settings.USE_MOCK_MODELS, 
    device=settings.MODEL_DEVICE,
    hf_token=settings.HF_TOKEN
)


class WindowResult(BaseModel):
    window_index: int
    timestamp_offset: float
    fused_score: float
    deepfake_prob: float
    nlp_signal: str
    transcript_snippet: Optional[str] = None


class CallReportRequest(BaseModel):
    device_id: str
    call_timestamp: datetime
    caller_number: str        # Raw number — hashed server-side
    duration_seconds: int
    window_results: list[WindowResult]
    user_marked_scam: Optional[bool] = None
    detected_language: Optional[str] = "en"
    transcript_summary: Optional[str] = None


class CallReportResponse(BaseModel):
    status: str
    report_id: str
    peak_risk: float
    alert_triggered: bool


class DashboardStats(BaseModel):
    total_calls_analyzed: int
    scam_calls_detected: int
    deepfake_calls_detected: int
    top_scam_signal: str
    recent_alerts: list[dict]
    weekly_trend: list[dict]


@router.post("/analyze")
async def analyze_call(
    file: Optional[UploadFile] = File(None),
    transcript: Optional[str] = Form(None),
    device_id: Optional[str] = Form("ANON_DEVICE"),
    caller_number: Optional[str] = Form("unknown"),
    db: AsyncSession = Depends(get_db)
):
    """
    End-to-end vishing detection. Accepts audio file or transcript.
    Persists results to the database if malicious.
    """
    if not file and not transcript:
        raise HTTPException(status_code=400, detail="Either file or transcript must be provided.")

    if file:
        # Save temp file
        temp_dir = os.path.join(os.getcwd(), "temp")
        os.makedirs(temp_dir, exist_ok=True)
        file_path = os.path.join(temp_dir, f"{uuid.uuid4()}_{file.filename}")
        
        async with aiofiles.open(file_path, "wb") as f:
            content = await file.read()
            await f.write(content)
        
        try:
            results = detector.analyze(audio_path=file_path)
        finally:
            # Clean up temp file
            if os.path.exists(file_path):
                os.remove(file_path)
    else:
        results = detector.analyze(transcript=transcript)

    # Persistence logic
    number_hash = hashlib.sha256(caller_number.encode()).hexdigest()
    is_malicious = results["verdict"] == "MALICIOUS"
    
    report = CallReport(
        device_id=device_id,
        call_timestamp=datetime.now(UTC),
        caller_number_hash=number_hash,
        duration_seconds=0, # Estimated from audio in production
        peak_risk_score=results["confidence"],
        alert_triggered=is_malicious,
        primary_signals=[results["threat_category"]] if results["threat_category"] else [],
        deepfake_confidence=results["component_scores"].get("audio_deepfake", 0.0),
        social_engineering_confidence=results["component_scores"].get("intent_threat", 0.0),
        detected_language=results["language_detected"],
        transcript_summary=results["explanation"],
    )
    db.add(report)

    if is_malicious:
        result = await db.execute(
            select(ScamNumber).where(ScamNumber.number_hash == number_hash)
        )
        existing = result.scalar_one_or_none()
        if existing:
            existing.report_count += 1
            existing.last_reported = datetime.now(UTC)
            if results["threat_category"] and results["threat_category"] not in (existing.scam_types or []):
                existing.scam_types = (existing.scam_types or []) + [results["threat_category"]]
            existing.confidence_level = min(0.5 + (existing.report_count * 0.05), 0.99)
        else:
            scam_entry = ScamNumber(
                number_hash=number_hash,
                report_count=1,
                scam_types=[results["threat_category"]] if results["threat_category"] else [],
                confidence_level=0.55,
            )
            db.add(scam_entry)

    try:
        await db.commit()
    except Exception:
        await db.rollback()
        raise HTTPException(status_code=500, detail="Database transaction failed")
    
    # BROADCAST to dashboards
    await manager.broadcast_to_dashboards({
        **results,
        "device_id": device_id,
        "caller_number": caller_number,
        "source": "REST_API"
    })
        
    return results


@router.post("/submit", response_model=CallReportResponse)
async def submit_call_report(request: CallReportRequest, db: AsyncSession = Depends(get_db)):
    """Ingest a post-call report from the Android device."""
    # Hash phone number for privacy
    number_hash = hashlib.sha256(request.caller_number.encode()).hexdigest()

    # Compute aggregate metrics
    risk_scores = [w.fused_score for w in request.window_results]
    peak_risk = max(risk_scores) if risk_scores else 0.0
    avg_deepfake = (
        sum(w.deepfake_prob for w in request.window_results) / max(len(request.window_results), 1)
    )

    signals = list(set(w.nlp_signal for w in request.window_results if w.nlp_signal != "SAFE"))
    alert_triggered = peak_risk >= 0.72

    report = CallReport(
        device_id=request.device_id,
        call_timestamp=request.call_timestamp,
        caller_number_hash=number_hash,
        duration_seconds=request.duration_seconds,
        peak_risk_score=peak_risk,
        alert_triggered=alert_triggered,
        primary_signals=signals,
        deepfake_confidence=avg_deepfake,
        social_engineering_confidence=max(
            (w.fused_score for w in request.window_results), default=0.0
        ),
        detected_language=request.detected_language or "en",
        transcript_summary=request.transcript_summary,
        user_reported_as_scam=request.user_marked_scam,
    )
    db.add(report)

    # Update or create scam number entry if alert was triggered
    if alert_triggered or request.user_marked_scam:
        result = await db.execute(
            select(ScamNumber).where(ScamNumber.number_hash == number_hash)
        )
        existing = result.scalar_one_or_none()
        if existing:
            existing.report_count += 1
            existing.last_reported = datetime.now(UTC)
            existing.scam_types = list(set((existing.scam_types or []) + signals))
            existing.confidence_level = min(0.5 + (existing.report_count * 0.05), 0.99)
        else:
            scam_entry = ScamNumber(
                number_hash=number_hash,
                report_count=1,
                scam_types=signals,
                confidence_level=0.55,
            )
            db.add(scam_entry)

    try:
        await db.commit()
        await db.refresh(report)
    except Exception:
        await db.rollback()
        raise HTTPException(status_code=500, detail="Database transaction failed")
        
    return CallReportResponse(
        status="accepted",
        report_id=report.id,
        peak_risk=peak_risk,
        alert_triggered=alert_triggered,
    )


@router.get("/history/{device_id}")
async def get_call_history(device_id: str, limit: int = 50, db: AsyncSession = Depends(get_db)):
    """Get paginated call history for a specific device."""
    result = await db.execute(
        select(CallReport)
        .where(CallReport.device_id == device_id)
        .order_by(desc(CallReport.call_timestamp))
        .limit(limit)
    )
    reports = result.scalars().all()
    return [
        {
            "id": r.id,
            "callTimestamp": r.call_timestamp.isoformat() if r.call_timestamp else None,
            "durationSeconds": r.duration_seconds,
            "peakRiskScore": r.peak_risk_score,
            "alertTriggered": r.alert_triggered,
            "primarySignals": r.primary_signals or [],
            "deepfakeConfidence": r.deepfake_confidence,
            "socialEngineeringConfidence": r.social_engineering_confidence,
            "detectedLanguage": r.detected_language,
            "userReportedAsScam": r.user_reported_as_scam,
            "transcriptSummary": r.transcript_summary,
        }
        for r in reports
    ]


@router.get("/stats")
async def get_dashboard_stats(device_id: Optional[str] = None, db: AsyncSession = Depends(get_db)):
    """Aggregate statistics for the dashboard overview page."""
    try:
        base_query = select(CallReport)
        if device_id:
            base_query = base_query.where(CallReport.device_id == device_id)

        result = await db.execute(base_query.order_by(desc(CallReport.call_timestamp)))
        all_reports = result.scalars().all()

        total = len(all_reports)
        scam_detected = sum(1 for r in all_reports if r.alert_triggered or r.user_reported_as_scam)
        deepfake_detected = sum(
            1 for r in all_reports if r.deepfake_confidence and r.deepfake_confidence > 0.6
        )

        # Tally signal frequencies
        signal_freq: dict[str, int] = {}
        for r in all_reports:
            for sig in (r.primary_signals or []):
                signal_freq[sig] = signal_freq.get(sig, 0) + 1
        top_signal = max(signal_freq, key=signal_freq.get, default="N/A") if signal_freq else "N/A"

        # Recent alerts (last 10)
        recent = [
            {
                "id": r.id,
                "callTimestamp": r.call_timestamp.isoformat() if r.call_timestamp else None,
                "durationSeconds": r.duration_seconds,
                "peakRiskScore": r.peak_risk_score,
                "alertTriggered": r.alert_triggered,
                "primarySignals": r.primary_signals or [],
                "deepfakeConfidence": r.deepfake_confidence,
                "detectedLanguage": r.detected_language,
            }
            for r in all_reports[:10]
            if r.alert_triggered
        ]

        # Weekly trend — calls per day for last 7 days
        from datetime import timedelta
        try:
            # Use a more robust way to get current time and handle timezones
            now = datetime.now(UTC)
        except Exception:
            import datetime as dt
            now = dt.datetime.now(dt.timezone.utc)
            
        weekly_trend = []
        for i in range(6, -1, -1):
            day = now - timedelta(days=i)
            day_str = day.strftime("%Y-%m-%d")
            count = 0
            for r in all_reports:
                try:
                    # Handle both naive and aware datetimes
                    if r.call_timestamp:
                        r_ts = r.call_timestamp
                        if r_ts.tzinfo is None:
                            # If naive, assume it's UTC or just compare the date string
                            r_day_str = r_ts.strftime("%Y-%m-%d")
                        else:
                            r_day_str = r_ts.astimezone(UTC).strftime("%Y-%m-%d")
                        
                        if r_day_str == day_str and (r.alert_triggered or r.user_reported_as_scam):
                            count += 1
                except Exception as inner_e:
                    print(f"[DEBUG] Error processing report timestamp: {inner_e}")
                    continue
            
            weekly_trend.append({"day": day.strftime("%a"), "count": count})

        # Get DB size for display
        try:
            scam_db_count_result = await db.execute(select(func.count()).select_from(ScamNumber))
            scam_db_size = scam_db_count_result.scalar() or 0
        except Exception:
            scam_db_size = 0

        return {
            "total_calls": total,
            "total_calls_analyzed": total, # Frontend compatibility
            "scams_detected": scam_detected,
            "scam_calls_detected": scam_detected, # Frontend compatibility
            "scam_db_size": scam_db_size,
            "deepfake_detected": deepfake_detected,
            "deepfake_calls_detected": deepfake_detected, # Frontend compatibility
            "top_scam_signal": top_signal,
            "recent_alerts": recent,
            "weekly_trend": weekly_trend,
        }
    except Exception as e:
        import traceback
        print(f"[ERROR] Stats endpoint crashed: {e}")
        traceback.print_exc()
        raise HTTPException(status_code=500, detail=f"Stats calculation failed: {str(e)}")


@router.post("/upload-sample")
async def upload_labeled_sample(
    label: str = Form(...),
    file: UploadFile = File(...),
    device_id: Optional[str] = Form(None),
):
    """Upload a labeled audio sample for training/triage. `label` must be 'real' or 'fake'."""
    label = label.lower()
    if label not in ("real", "fake"):
        raise HTTPException(status_code=400, detail="label must be 'real' or 'fake'")

    save_dir = os.path.join(os.getcwd(), "backend", "training", "data", "audio", label)
    os.makedirs(save_dir, exist_ok=True)

    # Ensure filename is unique
    safe_name = f"{device_id or 'anon'}_{int(datetime.now(UTC).timestamp())}_{file.filename}"
    dest_path = os.path.join(save_dir, safe_name)

    try:
        with open(dest_path, "wb") as f:
            content = await file.read()
            f.write(content)
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to save file: {e}")

    return {"status": "saved", "path": dest_path, "label": label}
