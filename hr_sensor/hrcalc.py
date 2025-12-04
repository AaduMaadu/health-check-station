import numpy as np
from scipy.signal import butter, filtfilt, find_peaks
import time

class HeartRateMonitor:
    """Heart rate monitor with bandpass filtering and robust peak detection."""

    def __init__(self, sample_rate=100, window_size=300):
        self.sample_rate = sample_rate
        self.window_size = window_size
        self.samples = []
        self.timestamps = []

    def add_sample(self, sample):
        """Add a new sample with timestamp."""
        timestamp = time.monotonic_ns() / 1_000_000  # ms
        self.samples.append(sample)
        self.timestamps.append(timestamp)

        # Keep buffer size under control
        if len(self.samples) > self.window_size:
            self.samples.pop(0)
            self.timestamps.pop(0)

    def calculate_heart_rate(self):
        """Calculate HR in BPM using bandpass filter + peak detection."""
        if len(self.samples) < self.window_size // 2:
            return None

        # Convert to numpy
        sig = np.array(self.samples)

        # --- Bandpass filter (0.5–5 Hz = 30–300 BPM) ---
        b, a = butter(2, [0.5/(self.sample_rate/2), 5/(self.sample_rate/2)], btype='band')
        filtered = filtfilt(b, a, sig)

        # --- Peak detection ---
        # Require at least 0.4s between peaks (~150 BPM max)
        min_distance = int(self.sample_rate * 0.4)
        peaks, _ = find_peaks(filtered, distance=min_distance, prominence=np.std(filtered)*0.5)

        if len(peaks) < 2:
            return None

        # Compute intervals between peaks
        intervals = np.diff(peaks) / self.sample_rate  # seconds
        avg_interval = np.mean(intervals)
        hr_bpm = 60 / avg_interval

        # Clamp to physiological range
        if 60 <= hr_bpm <= 180:
            return hr_bpm
        return None
