from fastapi import APIRouter, Depends, Query, HTTPException
from typing import Optional
import hashlib
from datetime import datetime, UTC
from backend.app.db.database import get_db
from backend.app.db.models import ScamNumber
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, desc

router = APIRouter()


@router.post("/check")
async def check_number(
    payload: dict,
    db: AsyncSession = Depends(get_db),
):
    """
    Check if a phone number is in the known scammer database.
    Matches the Android app's POST /phonebook/check call.
    """
    number = payload.get("phone_number")
    if not number:
        from fastapi import HTTPException
        raise HTTPException(status_code=400, detail="phone_number is required in payload")
        
    number_hash = hashlib.sha256(number.encode()).hexdigest()
    result = await db.execute(
        select(ScamNumber).where(ScamNumber.number_hash == number_hash)
    )
    record = result.scalar_one_or_none()

    if record:
        return {
            "is_scam": True,
            "risk_score": record.confidence_level,
            "report_count": record.report_count,
            "scam_types": record.scam_types or [],
        }
    return {"is_scam": False, "risk_score": 0.0, "report_count": 0, "scam_types": []}


@router.get("/lookup")
async def lookup_number(
    number: str = Query(..., description="Raw phone number to check"),
    db: AsyncSession = Depends(get_db),
):
    """
    Check if a phone number is in the known scammer database.
    The number is hashed server-side for privacy before lookup.
    """
    number_hash = hashlib.sha256(number.encode()).hexdigest()
    result = await db.execute(
        select(ScamNumber).where(ScamNumber.number_hash == number_hash)
    )
    record = result.scalar_one_or_none()

    if record:
        return {
            "is_known_scammer": True,
            "confidence": record.confidence_level,
            "report_count": record.report_count,
            "scam_types": record.scam_types or [],
            "first_reported": record.first_reported.isoformat() if record.first_reported else None,
            "last_reported": record.last_reported.isoformat() if record.last_reported else None,
        }
    return {"is_known_scammer": False, "confidence": 0.0, "report_count": 0, "scam_types": []}


@router.get("/top")
async def get_top_scam_numbers(limit: int = 20, db: AsyncSession = Depends(get_db)):
    """Return the most-reported scam number hashes (anonymized)."""
    result = await db.execute(
        select(ScamNumber).order_by(desc(ScamNumber.report_count)).limit(limit)
    )
    records = result.scalars().all()
    return [
        {
            "number_hash_prefix": r.number_hash[:8] + "...",
            "report_count": r.report_count,
            "confidence": r.confidence_level,
            "scam_types": r.scam_types or [],
            "last_reported": r.last_reported.isoformat() if r.last_reported else None,
        }
        for r in records
    ]


@router.post("/report/{number_hash}")
async def community_report(
    number_hash: str,
    scam_type: str = Query(..., description="Scam signal type"),
    db: AsyncSession = Depends(get_db),
):
    """Community reporting endpoint — users can flag a number hash directly."""
    valid_types = {"URGENCY", "OTP_REQUEST", "IMPERSONATION", "FINANCIAL_PRESSURE"}
    if scam_type not in valid_types:
        from fastapi import HTTPException
        raise HTTPException(status_code=400, detail=f"Invalid scam_type. Must be one of {valid_types}")

    result = await db.execute(
        select(ScamNumber).where(ScamNumber.number_hash == number_hash)
    )
    existing = result.scalar_one_or_none()

    if existing:
        existing.report_count += 1
        existing.last_reported = datetime.now(UTC)
        if scam_type not in (existing.scam_types or []):
            existing.scam_types = (existing.scam_types or []) + [scam_type]
        existing.confidence_level = min(0.5 + (existing.report_count * 0.05), 0.99)
    else:
        new_entry = ScamNumber(
            number_hash=number_hash,
            report_count=1,
            scam_types=[scam_type],
            confidence_level=0.55,
        )
        db.add(new_entry)

    try:
        await db.commit()
    except Exception:
        await db.rollback()
        raise HTTPException(status_code=500, detail="Database transaction failed")
        
    return {"status": "reported", "number_hash_prefix": number_hash[:8] + "..."}
