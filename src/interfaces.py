from abc import ABC, abstractmethod
import asyncio

class AudioSource(ABC):
    """
    Abstract Interface for Audio Sources (Producers)
    """
    def __init__(self, queue: asyncio.Queue):
        self.queue = queue
        self.running = False

    @abstractmethod
    async def start(self):
        """Start capturing/receiving audio."""
        pass

    @abstractmethod
    async def stop(self):
        """Stop capturing/receiving audio."""
        pass
