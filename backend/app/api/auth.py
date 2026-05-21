from fastapi import APIRouter, Depends, HTTPException, status
from pydantic import BaseModel
from datetime import datetime, UTC, timedelta
import uuid
import hashlib
from jose import jwt, JWTError
from backend.app.config import settings
from backend.app.db.database import get_db
from backend.app.db.models import Device
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select

router = APIRouter()


class RegisterRequest(BaseModel):
    device_fingerprint: str  # e.g., ANDROID_ID or derived hash
    trusted_contact_number: str | None = None


class RegisterResponse(BaseModel):
    device_id: str
    access_token: str
    token_type: str = "bearer"


class TokenVerifyResponse(BaseModel):
    device_id: str
    valid: bool


def create_jwt(device_id: str) -> str:
    payload = {
        "sub": device_id,
        "iat": datetime.now(UTC),
        "exp": datetime.now(UTC) + timedelta(hours=settings.JWT_EXPIRE_HOURS),
    }
    return jwt.encode(payload, settings.JWT_SECRET, algorithm=settings.JWT_ALGORITHM)


def decode_jwt(token: str) -> str | None:
    try:
        payload = jwt.decode(token, settings.JWT_SECRET, algorithms=[settings.JWT_ALGORITHM])
        return payload.get("sub")
    except JWTError:
        return None


@router.post("/register", response_model=RegisterResponse, status_code=status.HTTP_201_CREATED)
async def register_device(request: RegisterRequest, db: AsyncSession = Depends(get_db)):
    """Register a new device and receive a JWT for authenticated API calls."""
    fingerprint_hash = hashlib.sha256(request.device_fingerprint.encode()).hexdigest()

    # Check if device already registered
    result = await db.execute(
        select(Device).where(Device.device_fingerprint == fingerprint_hash)
    )
    existing = result.scalar_one_or_none()

    if existing:
        # Update last_seen and return new token
        existing.last_seen = datetime.now(UTC)
        if request.trusted_contact_number:
            existing.trusted_contact_number = request.trusted_contact_number
        try:
            await db.commit()
        except Exception:
            await db.rollback()
            raise HTTPException(status_code=500, detail="Database transaction failed")
        token = create_jwt(existing.id)
        return RegisterResponse(device_id=existing.id, access_token=token)

    # Create new device record
    device = Device(
        id=str(uuid.uuid4()),
        device_fingerprint=fingerprint_hash,
        trusted_contact_number=request.trusted_contact_number,
    )
    db.add(device)
    try:
        await db.commit()
        await db.refresh(device)
    except Exception:
        await db.rollback()
        raise HTTPException(status_code=500, detail="Database transaction failed")

    token = create_jwt(device.id)
    return RegisterResponse(device_id=device.id, access_token=token)


@router.post("/verify", response_model=TokenVerifyResponse)
async def verify_token(token: str, db: AsyncSession = Depends(get_db)):
    """Verify a JWT token and return the device_id if valid."""
    device_id = decode_jwt(token)
    if not device_id:
        raise HTTPException(status_code=401, detail="Invalid or expired token")

    result = await db.execute(select(Device).where(Device.id == device_id))
    device = result.scalar_one_or_none()
    if not device:
        raise HTTPException(status_code=404, detail="Device not found")

    return TokenVerifyResponse(device_id=device_id, valid=True)
