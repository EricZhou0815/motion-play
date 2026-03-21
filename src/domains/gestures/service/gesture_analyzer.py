import time
import statistics
from typing import List, Dict, Optional
from domains.gestures.types.gesture_types import Coordinate, GestureConfig
from domains.gestures.utils.math_utils import pose_to_vector, calculate_mean_signature, calculate_vector_distance

class GestureAnalyzer:
    """
    Analyzes a temporal buffer of gesture frames to automatically classify
    and extract optimal GestureConfigs (e.g., jump apexes vs smooth static averages).
    """

    def process_buffer(self, buffer: List[Dict[str, Coordinate]], name: str, key: str) -> Optional[GestureConfig]:
        """Analyzes a sliding window of landmarks to auto-classify and return a GestureConfig."""
        if not buffer or len(buffer) < 5:
            # Need a minimum number of frames to perform statistical analysis
            print("WARNING: Buffer too small for analysis.")
            return None
        
        # 1. Torso Trajectory Analysis (Jump Detection)
        shoulder_y_values = []
        for frame in buffer:
            l_sh = frame.get("LEFT_SHOULDER")
            r_sh = frame.get("RIGHT_SHOULDER")
            if l_sh and r_sh:
                # Calculate the Y coordinate of the mid-shoulder point
                shoulder_y_values.append((l_sh.y + r_sh.y) / 2)
        
        # Ensure we have consistent tracking throughout the buffer
        if len(shoulder_y_values) == len(buffer):
            # Calculate variance to see if they moved vertically
            variance_y = statistics.variance(shoulder_y_values) if len(shoulder_y_values) > 1 else 0.0
            
            # High variance on Y axis indicates a jump or crouch
            if variance_y > 0.005: 
                # Find the apex (minimum Y, since Mediapipe 0 is at the top)
                min_y = min(shoulder_y_values)
                apex_index = shoulder_y_values.index(min_y)
                apex_frame = buffer[apex_index]
                
                print("🧠 Analyzer: Parabolic Trajectory Detected -> Auto-classifying as JUMP.")
                return GestureConfig(
                    gesture_id=int(time.time()),
                    gesture_name=name,
                    keyboard_input=key,
                    landmarks=apex_frame,
                    rules={"require_jump": True}
                )

        # 2. Stable Pose Extraction (Default)
        # If not a jump, trim the noisy start/end of the recording and average the rest
        start_idx = int(len(buffer) * 0.2)
        end_idx = int(len(buffer) * 0.8)
        middle_frames = buffer[start_idx:end_idx]
        
        if not middle_frames:
            middle_frames = buffer # Fallback if buffer is extremely short

        avg_landmarks = self._average_frames(middle_frames)
        print("🧠 Analyzer: Low Variance Detected -> Auto-classifying as STATIC POSE (Smoothed).")
        return GestureConfig(
            gesture_id=int(time.time()),
            gesture_name=name,
            keyboard_input=key,
            landmarks=avg_landmarks
        )

    def _average_frames(self, frames: List[Dict[str, Coordinate]]) -> Dict[str, Coordinate]:
        """Calculates the mathematical mean position for each landmark across multiple frames."""
        summed = {}
        counts = {}
        for frame in frames:
            for part, coord in frame.items():
                if part not in summed:
                    summed[part] = [0.0, 0.0]
                    counts[part] = 0
                summed[part][0] += coord.x
                summed[part][1] += coord.y
                counts[part] += 1
                
        averaged = {}
        for part in summed:
            if counts[part] > 0:
                averaged[part] = Coordinate(
                    x=summed[part][0] / counts[part],
                    y=summed[part][1] / counts[part]
                )
        return averaged

    def calibrate_from_samples(self, samples: List[Dict[str, Coordinate]], name: str, key: str) -> Optional[GestureConfig]:
        """
        Takes 3-5 stable frames (samples), averages them to create a master signature,
        and calculates a self-tuning confidence threshold based on user consistency.
        """
        if not samples or len(samples) < 1:
            return None

        # 1. Convert all samples to normalized signature vectors
        vectors = [pose_to_vector(s) for s in samples]

        # 2. Calculate the "Centroid" (Master Signature)
        master_signature = calculate_mean_signature(vectors)

        # 3. Calculate "Consistency Score" (Standard Deviation of samples from mean)
        consistency_error = self._calculate_consistency_error(vectors, master_signature)
        
        # 4. Auto-tune the threshold: 
        # Base threshold is 0.2 (dist). We add a penalty if the user was inconsistent.
        # WoW requirement: We want tight matches for high-speed reliability.
        tuned_threshold = 0.85 - (consistency_error * 2) 
        tuned_threshold = max(0.65, min(0.95, tuned_threshold)) # Clamp to sane range

        print(f"🧠 Calibrator: Created Master Signature for '{name}'. Accuracy Factor: {1.0 - consistency_error:.2f}")

        return GestureConfig(
            gesture_id=int(time.time()),
            gesture_name=name,
            keyboard_input=key,
            landmarks=samples[0], # Keep one for visualization
            reference_signature=master_signature,
            confidence_threshold=tuned_threshold
        )

    def _calculate_consistency_error(self, vectors: List[List[float]], mean_vector: List[float]) -> float:
        """Calculates average deviation of samples from the mean signature."""
        if not vectors: return 0.0
        
        total_error = sum(calculate_vector_distance(v, mean_vector) for v in vectors)
        return total_error / len(vectors)
