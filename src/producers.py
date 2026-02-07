import asyncio
import logging
import sounddevice as sd
import numpy as np
from src.interfaces import AudioSource
from src.config import Config

class LocalMicProducer(AudioSource):
    def __init__(self, queue: asyncio.Queue, device_index=None):
        super().__init__(queue)
        self.device_index = device_index
        self.stream = None

    def _callback(self, indata, frames, time, status):
        if status:
            logging.warning(f"Audio callback status: {status}")
        
        # indata is (frames, channels) float32
        # functionality to flatten to mono if needed, though we request 1 channel
        audio_chunk = indata.flatten().astype(np.float32)
        
        # Push to queue in a thread-safe manner for asyncio
        try:
            self.queue.put_nowait(audio_chunk)
        except asyncio.QueueFull:
            logging.warning("Audio queue full, dropping chunk")

    async def start(self):
        self.running = True
        loop = asyncio.get_event_loop()
        logging.info(f"Starting LocalMicProducer on device {self.device_index if self.device_index is not None else 'default'}")
        
        # running sounddevice in a separate thread/callback usually works fine
        # but the interaction with asyncio queue needs `loop.call_soon_threadsafe` if not using thread-safe queue method
        # standard asyncio.Queue is not thread-safe for put/get from other threads...
        # Wait, loop.call_soon_threadsafe is robust. Let's adjust callback.
        
        def callback_wrapper(indata, frames, time, status):
             if status:
                logging.warning(f"Audio callback status: {status}")
             audio_chunk = indata.flatten().astype(np.float32)
             loop.call_soon_threadsafe(self.queue.put_nowait, audio_chunk)

        try:
            self.stream = sd.InputStream(
                samplerate=Config.SAMPLE_RATE,
                channels=Config.CHANNELS,
                blocksize=Config.CHUNK_SIZE,
                device=self.device_index,
                callback=callback_wrapper,
                dtype="float32" # sounddevice default is float32
            )
            self.stream.start()
        except Exception as e:
            logging.error(f"Failed to start microphone: {e}")
            self.running = False

    async def stop(self):
        if self.stream:
            self.stream.stop()
            self.stream.close()
            self.stream = None
        self.running = False
        logging.info("LocalMicProducer stopped.")


class NetworkStreamProducer(AudioSource):
    """
    Receives raw PCM float32/int16 data via WebSocket or internal method.
    Actual WebSocket endpoint will drive this by calling `process_chunk`.
    This class can be used to manage the state or act as a bridge.
    """
    async def start(self):
        self.running = True
        logging.info("NetworkStreamProducer ready.")

    async def stop(self):
        self.running = False
        logging.info("NetworkStreamProducer stopped.")

    async def push_chunk(self, audio_chunk: np.ndarray):
        """
        Push a numpy audio chunk directly to the queue.
        """
        if not self.running:
             return
        
        try:
            if len(audio_chunk) == 0:
                return

            await self.queue.put(audio_chunk)
        except Exception as e:
            logging.error(f"Error pushing network chunk: {e}")

    async def process_chunk(self, audio_bytes: bytes):
        """
        To be called by the FastAPI WebSocket route.
        Assumes incoming data is raw bytes of float32.
        """
        if not self.running:
             return
        
        try:
            # Assming bytes are sent as float32 for simplicity or we need a protocol
            # If sending standard PCM 16-bit, we need to convert.
            # Let's assume the client sends float32 bytes for now or robust conversion.
            # For robustness, let's try to interpret as float32.
            audio_chunk = np.frombuffer(audio_bytes, dtype=np.float32)
            
            await self.push_chunk(audio_chunk)
        except Exception as e:
            logging.error(f"Error processing network chunk: {e}")
