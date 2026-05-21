# 🛡️ EchoShield: Real-Time Multimodal Vishing & Deepfake Detection

[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](https://opensource.org/licenses/MIT)
[![Python 3.11+](https://img.shields.io/badge/python-3.11+-blue.svg)](https://www.python.org/downloads/)
[![Next.js 16](https://img.shields.io/badge/Next.js-16-black.svg)](https://nextjs.org/)
[![FastAPI](https://img.shields.io/badge/FastAPI-0.115+-009688.svg)](https://fastapi.tiangolo.com/)
[![Docker](https://img.shields.io/badge/Docker-Ready-2496ED.svg)](https://www.docker.com/)

**EchoShield** is a production-grade, AI-driven defense system designed to identify and block fraudulent phone calls (Vishing), OTP scams, and AI-cloned voice attacks in real-time. By combining acoustic deep learning with linguistic intent analysis, EchoShield provides an unbreakable shield against the next generation of voice-based social engineering.

---

## 🚀 Key Features

### 🧠 Multimodal ML Pipeline
*   **Audio Deepfake Detection**: Identifies synthetic voices and AI-cloned speech using high-frequency spectral analysis.
*   **Intent Classification**: Detects social engineering patterns (OTP requests, financial pressure, urgency) using MuRIL/XLM-R models.
*   **Real-Time Diarization**: Separates caller and receiver audio to isolate and analyze the threat source.
*   **Faster-Whisper ASR**: High-speed, multilingual transcription for immediate linguistic processing.

### 📱 Real-Time Dashboard
*   **Live Event Log**: WebSocket-powered stream of system traces and detection signals.
*   **Threat Visualization**: Instant risk scoring, peak risk tracking, and signal breakdown.
*   **Weekly Trends**: Statistical overview of call volumes and detected threats.
*   **Global Scam Database**: Unified repository of reported malicious numbers with confidence scoring.

### 🛡️ Android Integration
*   **Silent Call Screening**: Intercepts and checks incoming calls against the EchoShield global database before the phone even rings.
*   **Telemetry Streaming**: Streams real-time audio segments to the backend for deep analysis.

---

## 🏗️ System Architecture

EchoShield is built with a focus on **Resilience**, **Idempotency**, and **Scalability**.

```mermaid
graph TD
    A[Android Client] -- REST/WebSocket --> B[FastAPI Backend]
    B -- Lazy Load --> C[ML Pipeline]
    C -- Analysis --> B
    B -- Broadcast --> D[Next.js Dashboard]
    B -- Async Persist --> E[SQLite/PostgreSQL]
    C -- Components --> F[ASR/Diarization/Deepfake/Intent]
```

### Technical Stack
*   **Backend**: FastAPI, Gunicorn, Uvicorn (Async ASGI)
*   **Frontend**: Next.js 16 (Turbopack), TailwindCSS, Recharts, Lucide
*   **ML Frameworks**: PyTorch, Transformers, Faster-Whisper, Pyannote.audio
*   **Database**: SQLAlchemy 2.0 (Asyncio), aiosqlite
*   **DevOps**: Docker, Docker Compose

---

## 🛠️ Quick Start

### 🐳 Using Docker (Recommended)

1.  **Clone the Repository**:
    ```bash
    git clone https://github.com/Mayank-iitj/EchoShield.git
    cd EchoShield
    ```

2.  **Configure Environment**:
    ```bash
    cp .env.example .env
    # Edit .env with your secrets (JWT, HF_TOKEN, etc.)
    ```

3.  **Launch the Stack**:
    ```bash
    docker-compose up --build -d
    ```
    *   **Backend API**: `http://localhost:8000/docs`
    *   **Dashboard**: `http://localhost:3000`

---

## 🔧 Manual Development Setup

### Backend
```bash
cd backend
python -m venv venv
source venv/bin/activate  # or venv\Scripts\activate on Windows
pip install -r requirements.txt
python -m backend.app.main
```

### Frontend
```bash
cd frontend
npm install
npm run dev
```

---

## 🛡️ Database Hardening Rules

EchoShield follows **6 Unbreakable Database Rules** to ensure production reliability:
1.  **Always Upsert**: Prevent duplicate records using modern `ON CONFLICT` logic.
2.  **Ban `utcnow()`**: Use explicit `datetime.now(UTC)` for consistent time-series data.
3.  **Strict Idempotency**: Every operation must be safe to retry.
4.  **Atomic Transactions**: Automatic rollback on any pipeline failure.
5.  **Async-Only**: Powered by `aiosqlite` and `asyncio` for non-blocking ML execution.
6.  **Batch Operations**: Optimized for high-throughput telemetry ingestion.

---

## 🤝 Contributing

We welcome contributions to the EchoShield project! Please see our `CONTRIBUTING.md` (coming soon) for details on our code of conduct and the process for submitting pull requests.

---

## 📄 License

This project is licensed under the MIT License - see the [LICENSE](LICENSE) file for details.

---

**Developed with ❤️ for a safer digital communication era.**
