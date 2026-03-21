import time
from collections import deque
from typing import Dict

class TelemetryProvider:
    """Provides lightweight performance monitoring and metrics."""
    
    def __init__(self, window_size: int = 30):
        self.processing_latencies = deque(maxlen=window_size)
        self.frame_timestamps = deque(maxlen=window_size)
    
    def start_processing(self) -> float:
        """Marks the start of a processing cycle."""
        return time.time()
    
    def record_latency(self, start_time: float):
        """Records the time it took to process a single frame."""
        self.processing_latencies.append(time.time() - start_time)
        self.frame_timestamps.append(time.time())
    
    def get_fps(self) -> float:
        """Calculates current Frames Per Second based on recorded timestamps."""
        if len(self.frame_timestamps) < 2:
            return 0.0
        
        duration = self.frame_timestamps[-1] - self.frame_timestamps[0]
        if duration <= 0:
            return 0.0
        
        return (len(self.frame_timestamps) - 1) / duration

    def get_avg_latency_ms(self) -> float:
        """Returns the average processing latency in milliseconds."""
        if not self.processing_latencies:
            return 0.0
        return (sum(self.processing_latencies) / len(self.processing_latencies)) * 1000

    def get_metrics(self) -> Dict[str, float]:
        """Returns a snapshot of current performance metrics."""
        return {
            "fps": self.get_fps(),
            "avg_latency_ms": self.get_avg_latency_ms()
        }
