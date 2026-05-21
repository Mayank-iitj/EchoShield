from fastapi import APIRouter, WebSocket, WebSocketDisconnect
import asyncio
import os
import uuid
import aiofiles
import numpy as np
from backend.ml.vishing_detector import VishingDetector

from backend.app.config import settings
from backend.app.api.ws_manager import manager

router = APIRouter()

# Initialize detector
detector = VishingDetector(
    use_mock=settings.USE_MOCK_MODELS, 
    device=settings.MODEL_DEVICE,
    hf_token=settings.HF_TOKEN
)

@router.websocket("/ws/{device_id}")
async def websocket_endpoint(websocket: WebSocket, device_id: str):
    """
    WebSocket endpoint for real-time audio streaming analysis.
    Expects binary audio chunks (PCM 16kHz Mono).
    """
    await manager.connect(websocket, device_id)
    
    # If it's just a dashboard connection, keep it open but don't process audio
    if device_id == "WEB_DASHBOARD":
        try:
            while True:
                # Keep connection alive
                await websocket.receive_text()
        except WebSocketDisconnect:
            manager.disconnect(websocket, device_id)
            return

    # Buffer for audio chunks (e.g., 5 seconds of audio)
    SAMPLE_RATE = 16000
    BUFFER_DURATION = 5 
    MAX_SAMPLES = SAMPLE_RATE * BUFFER_DURATION
    audio_buffer = []
    
    try:
        while True:
            # Receive binary data
            data = await websocket.receive_bytes()
            
            # Convert bytes to numpy array (assuming int16)
            chunk = np.frombuffer(data, dtype=np.int16).astype(np.float32) / 32768.0
            audio_buffer.extend(chunk.tolist())
            
            if len(audio_buffer) >= MAX_SAMPLES:
                current_buffer = np.array(audio_buffer[:MAX_SAMPLES])
                audio_buffer = audio_buffer[int(MAX_SAMPLES * 0.5):]
                
                temp_dir = os.path.join(os.getcwd(), "temp")
                os.makedirs(temp_dir, exist_ok=True)
                temp_path = os.path.join(temp_dir, f"stream_{device_id}_{uuid.uuid4()}.wav")
                
                import soundfile as sf
                sf.write(temp_path, current_buffer, SAMPLE_RATE)
                
                try:
                    results = detector.analyze(audio_path=temp_path)
                    results["device_id"] = device_id
                    results["timestamp"] = uuid.uuid4().hex[:8] # Simplified for UI
                    
                    # Send to the caller
                    await websocket.send_json(results)
                    # BROADCAST to dashboards
                    await manager.broadcast_to_dashboards(results)
                    
                except Exception as e:
                    error_msg = {"error": str(e), "device_id": device_id}
                    await websocket.send_json(error_msg)
                    await manager.broadcast_to_dashboards(error_msg)
                finally:
                    if os.path.exists(temp_path):
                        os.remove(temp_path)
                        
    except WebSocketDisconnect:
        manager.disconnect(websocket, device_id)
        print(f"Client {device_id} disconnected")
    except Exception as e:
        manager.disconnect(websocket, device_id)
        print(f"Error in stream for {device_id}: {e}")
