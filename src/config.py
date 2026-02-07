import platform
import torch
import logging

class Config:
    SAMPLE_RATE = 16000
    CHANNELS = 1
    CHUNK_SIZE = 512  # VAD usually works well with 512 or 1024 samples
    
    # Device Detection
    SYSTEM = platform.system()
    try:
        if torch.cuda.is_available():
            DEVICE = "cuda"
            COMPUTE_TYPE = "float16"
        elif SYSTEM == "Darwin" and platform.processor() == "arm":
             # faster-whisper on Mac M-series often runs best on CPU with int8 quantization
             # or we could try to force "cpu" but specify higher precision if needed.
             # For now, let's default to cpu + int8 for compatibility/speed on M1/M2/M3
            DEVICE = "cpu"
            COMPUTE_TYPE = "int8"
        else:
            DEVICE = "cpu"
            COMPUTE_TYPE = "int8"
    except Exception as e:
        logging.warning(f"Error detecting device, defaulting to cpu: {e}")
        DEVICE = "cpu"
        COMPUTE_TYPE = "int8"

    # Queues
    AUDIO_QUEUE_MAX_SIZE = 1000
    
    # Output
    # Get from environment variable or default to None
    import os
    WEBHOOK_URL = os.getenv("WEBHOOK_URL", None)

    @classmethod
    def log_config(cls):
        logging.info(f"System: {cls.SYSTEM}")
        logging.info(f"Device: {cls.DEVICE}")
        logging.info(f"Compute Type: {cls.COMPUTE_TYPE}")
        logging.info(f"Sample Rate: {cls.SAMPLE_RATE}")
