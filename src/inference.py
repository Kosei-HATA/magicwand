import logging
import torch
import numpy as np
from faster_whisper import WhisperModel
from src.config import Config
import concurrent.futures

class InferenceEngine:
    _instance = None
    
    def __new__(cls):
        if cls._instance is None:
            cls._instance = super(InferenceEngine, cls).__new__(cls)
            cls._instance._initialize()
        return cls._instance

    def _initialize(self):
        logging.info(f"Initializing InferenceEngine on {Config.DEVICE} with {Config.COMPUTE_TYPE}")
        
        # Load VAD
        # Silero VAD is quite lightweight, we can load it directly
        # Retry mechanism for network toughness
        import time
        max_retries = 3
        for attempt in range(max_retries):
            try:
                self.vad_model, utils = torch.hub.load(
                    repo_or_dir='snakers4/silero-vad',
                    model='silero_vad',
                    force_reload=False,
                    onnx=False
                )
                (self.get_speech_timestamps, _, self.read_audio, _, _) = utils
                break
            except Exception as e:
                logging.warning(f"Attempt {attempt+1}/{max_retries} failed to load VAD model: {e}")
                if attempt < max_retries - 1:
                    time.sleep(2) # Wait 2 seconds before retry
                else:
                    logging.error("Failed to load VAD model after retries.")
                    raise e
        self.vad_model.to(Config.DEVICE)
        
        # Load Whisper
        # Use small model effectively for real-time
        model_size = "small" 
        try:
            self.whisper_model = WhisperModel(
                model_size,
                device=Config.DEVICE,
                compute_type=Config.COMPUTE_TYPE
            )
        except Exception as e:
            logging.error(f"Failed to load WhisperModel: {e}")
            self.whisper_model = None

        self.executor = concurrent.futures.ThreadPoolExecutor(max_workers=1)
        self.language = "ja"
        self.task = "transcribe"

    def set_language(self, lang: str, task: str = "transcribe"):
        logging.info(f"Setting STT language to: {lang}, task: {task}")
        self.language = lang
        self.task = task

    def is_speech(self, audio_chunk: np.ndarray, sample_rate: int = 16000) -> bool:
        """
        Check if the audio chunk contains speech using VAD.
        audio_chunk expected to be float32 numpy array.
        """
        # Silero expects torch tensor
        # Ensure input is float32
        tensor = torch.from_numpy(audio_chunk).to(Config.DEVICE)
        
        # Get speech probability
        # VAD model returns a single probability for the chunk
        # But Silero's default usage is typically on a larger context or using get_speech_timestamps
        # Simple approach: model(x, sr) -> prob
        try:
            with torch.no_grad():
                prob = self.vad_model(tensor, sample_rate).item()
                return prob > 0.5
        except Exception as e:
            logging.error(f"VAD error: {e}")
            return False

    def transcribe(self, audio_data: np.ndarray, beam_size=2, initial_prompt=None):
        """
        Transcribe audio data using Whisper.
        This is a blocking operation, so we run it in an executor.
        """
        if self.whisper_model is None:
            logging.error("Whisper model not loaded.")
            return ""

        # Default prompt to guide the model towards spells
        if initial_prompt is None:
            initial_prompt = "Magic spells: Fireball, Protego, Heal, Shield."

        def _run_whisper():
            segments, info = self.whisper_model.transcribe(
                audio_data,
                beam_size=beam_size,
                language=self.language, # Use configured language
                task=self.task,         # Use configured task
                vad_filter=True,        # internal VAD of faster-whisper can also be used
                initial_prompt=initial_prompt,
                repetition_penalty=1.1,
                no_repeat_ngram_size=2
            )
            # Generator to list
            text = " ".join([segment.text for segment in segments])
            return text

        future = self.executor.submit(_run_whisper)
        return future
