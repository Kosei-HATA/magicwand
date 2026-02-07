from fastapi import FastAPI, WebSocket, WebSocketDisconnect
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
import asyncio
import logging
import json
import numpy as np
from src.config import Config
from src.producers import LocalMicProducer, NetworkStreamProducer
from src.processing import AudioProcessor
from src.inference import InferenceEngine
from src.models import SpellList, LanguageConfig

# Configure logging
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')

app = FastAPI(title="MagicWand API")

# CORS
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Mount Static Files
app.mount("/static", StaticFiles(directory="static"), name="static")

# Global instances
audio_queue = asyncio.Queue(maxsize=Config.AUDIO_QUEUE_MAX_SIZE)
local_mic = LocalMicProducer(audio_queue)
network_stream = NetworkStreamProducer(audio_queue)
audio_processor = AudioProcessor(audio_queue)

@app.on_event("startup")
async def startup_event():
    Config.log_config()
    
    # Start Consumer
    asyncio.create_task(audio_processor.start())
    
    # Start Mic (optional, maybe controlled via API)
    # For now, auto-start mic if no network stream is active or as a default
    # But user might want to control it. Let's start it by default for this demo.
    await local_mic.start()
    
    # Network stream is ready to accept connections
    await network_stream.start()

    # Network stream is ready to accept connections
    await network_stream.start()

    # Check if spells are loaded
    if not audio_processor.spell_matcher.spells:
        # Register default spells if empty (first run)
        default_spells = {
            "fireball": ["fireball", "ファイアボール", "火の玉"],
            "heal": ["heal", "回復", "ヒール"],
            "shield": ["protego", "プロテego", "shield", "シールド"]
        }
        audio_processor.spell_matcher.register_spells(default_spells, save=True)
        logging.info(f"Registered default spells (first run): {list(default_spells.keys())}")
    else:
        logging.info(f"Spells already loaded from file: {list(audio_processor.spell_matcher.spells.keys())}")

@app.on_event("shutdown")
async def shutdown_event():
    await local_mic.stop()
    await network_stream.stop()
    await audio_processor.stop()

from fastapi.responses import RedirectResponse

@app.get("/")
async def root():
    return RedirectResponse(url="/static/index.html")

# WebSocket Connection Manager
class ConnectionManager:
    def __init__(self):
        self.active_connections: list[WebSocket] = []

    async def connect(self, websocket: WebSocket):
        await websocket.accept()
        self.active_connections.append(websocket)
        logging.info("WebSocket client connected")

    def disconnect(self, websocket: WebSocket):
        self.active_connections.remove(websocket)
        logging.info("WebSocket client disconnected")

    async def broadcast(self, message: str):
        for connection in self.active_connections:
            try:
                await connection.send_text(message)
            except Exception as e:
                logging.error(f"Error broadcasting message: {e}")

manager = ConnectionManager()

# Callback to broadcast transcription
async def broadcast_transcription(text: str):
    # Send as JSON
    msg = json.dumps({"type": "transcription", "text": text})
    await manager.broadcast(msg)

# Register callback
# Note: audio_processor is initialized globally at import time
audio_processor.add_callback(broadcast_transcription)

@app.websocket("/ws/audio")
async def websocket_endpoint(websocket: WebSocket):
    await manager.connect(websocket)
    try:
        while True:
            data = await websocket.receive_bytes()
            
            # Convert bytes to numpy float32
            # Assuming client sends raw float32 bytes (little endian)
            audio_chunk = np.frombuffer(data, dtype=np.float32)
            
            await network_stream.push_chunk(audio_chunk)
            
    except WebSocketDisconnect:
        manager.disconnect(websocket)
    except Exception as e:
        logging.error(f"WebSocket error: {e}")
        manager.disconnect(websocket)

@app.post("/spells")
async def register_spells(spell_list: SpellList):
    """
    Register new spells dynamically.
    """
    spells_dict = {spell.id: spell.variations for spell in spell_list.spells}
    audio_processor.spell_matcher.register_spells(spells_dict)
    logging.info(f"Registered spells: {spells_dict.keys()}")
    return {"status": "success", "count": len(spells_dict)}

@app.post("/config/language")
async def set_language(config: LanguageConfig):
    """
    Set STT language (e.g., 'ja', 'en') and task (e.g., 'transcribe', 'translate').
    """
    InferenceEngine().set_language(config.language, config.task)
    return {"status": "success", "language": config.language, "task": config.task}

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8001)
