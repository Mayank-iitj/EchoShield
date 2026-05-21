import asyncio
import websockets
import json
import requests
import os
import hashlib
import time
from datetime import datetime, UTC

# Configuration
BACKEND_URL = "http://localhost:8000"
WS_URL = "ws://localhost:8000/stream/ws/TEST_DEVICE_001"
DEMO_AUDIO_PATH = os.path.join("scripts", "demo_recordings", "demo_01_otp_scam_deepfake.wav")

def test_phonebook_check(phone_number: str):
    print(f"\n--- Testing Phonebook Check for {phone_number} ---")
    url = f"{BACKEND_URL}/phonebook/check"
    payload = {"phone_number": phone_number}
    response = requests.post(url, json=payload)
    print(f"Status: {response.status_code}")
    print(f"Response: {json.dumps(response.json(), indent=2)}")

async def test_websocket_streaming():
    print(f"\n--- Testing WebSocket Streaming Analysis ---")
    if not os.path.exists(DEMO_AUDIO_PATH):
        print(f"Error: Demo audio file not found at {DEMO_AUDIO_PATH}")
        return

    async with websockets.connect(WS_URL) as websocket:
        print(f"Connected to {WS_URL}")
        
        with open(DEMO_AUDIO_PATH, "rb") as f:
            # Skip WAV header (44 bytes) for raw PCM
            f.read(44)
            
            # Read in 1-second chunks (16000 samples * 2 bytes/sample)
            chunk_size = 32000 
            while True:
                data = f.read(chunk_size)
                if not data:
                    break
                
                print(f"Sending audio chunk ({len(data)} bytes)...")
                await websocket.send(data)
                
                # Wait for potential analysis result
                try:
                    # Non-blocking check for message
                    message = await asyncio.wait_for(websocket.recv(), timeout=0.5)
                    print(f"Received Analysis: {message}")
                except asyncio.TimeoutError:
                    pass
                
                # Simulate real-time streaming delay
                await asyncio.sleep(0.5)

def test_full_analyze_endpoint():
    print(f"\n--- Testing End-to-End Analyze Endpoint (File Upload) ---")
    url = f"{BACKEND_URL}/reports/analyze"
    
    with open(DEMO_AUDIO_PATH, "rb") as f:
        files = {"file": (os.path.basename(DEMO_AUDIO_PATH), f, "audio/wav")}
        response = requests.post(url, files=files)
        
    print(f"Status: {response.status_code}")
    print(f"Response: {json.dumps(response.json(), indent=2)}")

def test_report_submission(phone_number: str):
    print(f"\n--- Testing Call Report Submission ---")
    url = f"{BACKEND_URL}/reports/submit"
    
    payload = {
        "device_id": "TEST_DEVICE_001",
        "call_timestamp": datetime.now(UTC).isoformat(),
        "caller_number": phone_number,
        "duration_seconds": 45,
        "window_results": [
            {
                "window_index": 0,
                "timestamp_offset": 0.0,
                "fused_score": 0.85,
                "deepfake_prob": 0.9,
                "nlp_signal": "OTP_REQUEST",
                "transcript_snippet": "Please share the OTP sent to your phone."
            }
        ],
        "user_marked_scam": True,
        "detected_language": "en"
    }
    
    response = requests.post(url, json=payload)
    print(f"Status: {response.status_code}")
    print(f"Response: {json.dumps(response.json(), indent=2)}")

if __name__ == "__main__":
    # 1. Check a clean number
    test_phonebook_check("+1234567890")
    
    # 2. Submit a scam report
    test_report_submission("+1999888777")
    
    # 3. Check the reported number (should now be flagged)
    test_phonebook_check("+1999888777")
    
    # 4. Test full file analysis
    test_full_analyze_endpoint()
    
    # 5. Test real-time streaming
    try:
        asyncio.run(test_websocket_streaming())
    except Exception as e:
        print(f"WebSocket test failed: {e}")
