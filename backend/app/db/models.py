from sqlalchemy import Column, String, Float, Integer, Boolean, DateTime, JSON, Text
from sqlalchemy.orm import DeclarativeBase
from datetime import datetime, UTC
import uuid


class Base(DeclarativeBase):
    pass


class Device(Base):
    __tablename__ = "devices"
    id = Column(String, primary_key=True, default=lambda: str(uuid.uuid4()))
    device_fingerprint = Column(String, unique=True, index=True)
    registered_at = Column(DateTime, default=lambda: datetime.now(UTC))
    last_seen = Column(DateTime, default=lambda: datetime.now(UTC))
    trusted_contact_number = Column(String, nullable=True)


class CallReport(Base):
    __tablename__ = "call_reports"
    id = Column(String, primary_key=True, default=lambda: str(uuid.uuid4()))
    device_id = Column(String, index=True)
    call_timestamp = Column(DateTime)
    caller_number_hash = Column(String)  # SHA-256 of phone number (privacy)
    duration_seconds = Column(Integer)
    peak_risk_score = Column(Float)
    alert_triggered = Column(Boolean, default=False)
    primary_signals = Column(JSON)       # List of detected signal types
    deepfake_confidence = Column(Float)
    social_engineering_confidence = Column(Float)
    detected_language = Column(String)
    transcript_summary = Column(Text, nullable=True)
    user_reported_as_scam = Column(Boolean, nullable=True)
    created_at = Column(DateTime, default=lambda: datetime.now(UTC))


class ScamNumber(Base):
    __tablename__ = "scam_numbers"
    id = Column(String, primary_key=True, default=lambda: str(uuid.uuid4()))
    number_hash = Column(String, unique=True, index=True)
    report_count = Column(Integer, default=1)
    scam_types = Column(JSON)            # Most commonly reported signal types
    first_reported = Column(DateTime, default=lambda: datetime.now(UTC))
    last_reported = Column(DateTime, default=lambda: datetime.now(UTC))
    confidence_level = Column(Float)     # Based on report count + agreement
