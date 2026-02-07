import asyncio
import logging
import numpy as np
from src.inference import InferenceEngine
from src.spell_matcher import SpellMatcher
from src.config import Config

class AudioProcessor:
    def __init__(self, queue: asyncio.Queue):
        self.queue = queue
        self.running = False
        self.inference_engine = InferenceEngine()
        self.spell_matcher = SpellMatcher()
        
        # Audio buffer for STT
        self.audio_buffer = []
        self.is_speaking = False
        self.silence_counter = 0
        self.SILENCE_THRESHOLD = 10  # chunks (~0.5s if chunk is 50ms)
        
        # Buffer for VAD (needs 512 samples)
        self.vad_buffer = np.array([], dtype=np.float32)
        
        # Callbacks for transcription results
        self.callbacks = []

    def add_callback(self, callback):
        self.callbacks.append(callback)

    async def start(self):
        self.running = True
        logging.info("AudioProcessor consumer started.")
        while self.running:
            try:
                # Retrieve chunk from queue
                # Use a timeout to allow checking self.running periodically
                chunk = await asyncio.wait_for(self.queue.get(), timeout=1.0)
                await self.process_chunk(chunk)
            except asyncio.TimeoutError:
                continue
            except Exception as e:
                logging.error(f"Error in AudioProcessor loop: {e}")

    async def stop(self):
        self.running = False
        logging.info("AudioProcessor consumer stopped.")

    async def process_chunk(self, chunk: np.ndarray):
        # Append new chunk to VAD buffer
        self.vad_buffer = np.concatenate((self.vad_buffer, chunk))
        
        # Process in 512-sample blocks
        VAD_WINDOW = 512
        
        while len(self.vad_buffer) >= VAD_WINDOW:
            vad_chunk = self.vad_buffer[:VAD_WINDOW]
            self.vad_buffer = self.vad_buffer[VAD_WINDOW:]
            
            await self.process_vad_window(vad_chunk)

    async def process_vad_window(self, chunk: np.ndarray):
        is_speech = self.inference_engine.is_speech(chunk, Config.SAMPLE_RATE)
        
        if is_speech:
            self.is_speaking = True
            self.silence_counter = 0
            self.audio_buffer.append(chunk)
        else:
            if self.is_speaking:
                self.silence_counter += 1
                self.audio_buffer.append(chunk) # Keep a bit of silence context
                
                if self.silence_counter > self.SILENCE_THRESHOLD:
                    # End of speech detected
                    self.is_speaking = False
                    self.silence_counter = 0
                    await self.handle_speech_end()
            else:
                # Just noise/silence, ignore or keep ring buffer if needed for start-of-speech context
                pass

    async def handle_speech_end(self):
        if not self.audio_buffer:
            return

        # Concatenate buffer
        full_audio = np.concatenate(self.audio_buffer)
        self.audio_buffer = [] # Clear buffer
        
        # 2. STT (Async execution)
        # We start the transcription task
        logging.info("Speech detected, starting transcription...")
        future = self.inference_engine.transcribe(full_audio)
        
        # future is a concurrent.futures.Future. We can await it directly using wrap_future
        text = await asyncio.wrap_future(future)
        
        if text:
            logging.info(f"Transcribed: {text}")
            
            # Notify callbacks
            for callback in self.callbacks:
                try:
                    if asyncio.iscoroutinefunction(callback):
                        await callback(text)
                    else:
                        callback(text)
                except Exception as e:
                    logging.error(f"Error in callback: {e}")
            
            # 3. Spell Matching
            spell = self.spell_matcher.match(text)
            if spell:
                logging.info(f"*** SPELL DETECTED: {spell} ***")
                # TODO: Trigger Output Layer (Webhook/HTTP)
                await self.notify_output(spell, text)

    async def notify_output(self, spell_id: str, text: str):
        logging.info(f"Output: Spell={spell_id}, Text='{text}'")
        
        if Config.WEBHOOK_URL:
            try:
                loop = asyncio.get_event_loop()
                import requests
                payload = {"spell_id": spell_id, "text": text}
                # Run blocking request in thread
                await loop.run_in_executor(None, lambda: requests.post(Config.WEBHOOK_URL, json=payload, timeout=2.0))
            except Exception as e:
                logging.error(f"Failed to send webhook: {e}")
