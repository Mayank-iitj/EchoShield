from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from contextlib import asynccontextmanager
from backend.app.api import reports, phonebook, auth, demo, stream
from backend.app.db.database import create_tables
from backend.app.config import settings
import uvicorn


@asynccontextmanager
async def lifespan(app: FastAPI):
    await create_tables()
    yield


app = FastAPI(
    title="EchoShield API",
    description=(
        "Backend for EchoShield — real-time AI scam call and deepfake voice detection. "
        "Handles device auth, call report ingestion, stats aggregation, and known scammer lookup."
    ),
    version="1.0.0",
    lifespan=lifespan,
    docs_url="/docs",
    redoc_url="/redoc",
)

# Add CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.CORS_ORIGINS,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(auth.router, prefix="/auth", tags=["authentication"])
app.include_router(reports.router, prefix="/reports", tags=["call reports"])
app.include_router(phonebook.router, prefix="/phonebook", tags=["scam numbers"])
app.include_router(demo.router, prefix="/demo", tags=["demo & testing"])
app.include_router(stream.router, prefix="/stream", tags=["real-time streaming"])


@app.get("/health")
async def health():
    return {"status": "ok", "service": "EchoShield API", "version": "1.0.0"}


if __name__ == "__main__":
    uvicorn.run(
        "backend.app.main:app",
        host="0.0.0.0",
        port=8000,
        reload=True,
    )
