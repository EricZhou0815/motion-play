from typing import Dict, List, Optional
from domains.gestures.types.gesture_types import Coordinate
from domains.gestures.utils.math_utils import calculate_distance, calculate_angle
from domains.gestures.config.gestures_config import config


class RecognitionService:
    def __init__(self):
        self.base_height = None
        self.movement_buffer = []

    def calculate_base_height(self, landmarks: Dict[str, Coordinate]) -> float:
        """Initial baseline calibration from shoulder average."""
        left_shoulder = landmarks.get("LEFT_SHOULDER")
        right_shoulder = landmarks.get("RIGHT_SHOULDER")
        if left_shoulder and right_shoulder:
            return (left_shoulder.y + right_shoulder.y) / 2
        return 0.0

    def detect_jump(self, landmarks: Dict[str, Coordinate], current_base_height: float) -> bool:
        """Logic for detecting a jump relative to the baseline."""
        left_shoulder = landmarks.get("LEFT_SHOULDER")
        right_shoulder = landmarks.get("RIGHT_SHOULDER")
        if not left_shoulder or not right_shoulder:
            return False
            
        avg_y = (left_shoulder.y + right_shoulder.y) / 2
        # Mediapipe Y increases downwards; jumping means Y decreases.
        jump_threshold = config.jump_movement_threshold_factor # 0.1
        return (current_base_height - avg_y) > jump_threshold

    def detect_arm_raised(self, landmarks: Dict[str, Coordinate], arm: str = "left") -> bool:
        """Logic for detecting if an arm is raised (e.g. angle > 60)."""
        if arm.lower() == "left":
            shoulder = landmarks.get("LEFT_SHOULDER")
            elbow = landmarks.get("LEFT_ELBOW")
            hip = landmarks.get("LEFT_HIP")
        else:
            shoulder = landmarks.get("RIGHT_SHOULDER")
            elbow = landmarks.get("RIGHT_ELBOW")
            hip = landmarks.get("RIGHT_HIP")
            
        if not shoulder or not elbow or not hip:
            return False
            
        # Calculation based on shoulder-elbow-hip angle
        angle = calculate_angle(elbow, shoulder, hip)
        return angle > config.arm_raise_angle_threshold

    def is_arm_horizontal(self, landmarks: Dict[str, Coordinate], arm: str = "left", tolerance: float = 0.05) -> bool:
        """Check if elbow and wrist are near shoulder Y level."""
        side = arm.upper()
        shoulder = landmarks.get(f"{side}_SHOULDER")
        elbow = landmarks.get(f"{side}_ELBOW")
        wrist = landmarks.get(f"{side}_WRIST")
        
        if not shoulder or not elbow or not wrist:
            return False
            
        return (abs(elbow.y - shoulder.y) < tolerance and 
                abs(wrist.y - shoulder.y) < tolerance)

    def calculate_mouse_position(self, landmark: Coordinate, screen_width: int, screen_height: int) -> tuple:
        """Scale a normalized coordinate to screen pixels."""
        return (int(landmark.x * screen_width), int(landmark.y * screen_height))

    def detect_walking_in_place(self, landmarks: Dict[str, Coordinate], current_time: float) -> bool:
        """Detect walking based on vertical shoulder oscillation frequency."""
        left_shoulder = landmarks.get("LEFT_SHOULDER")
        right_shoulder = landmarks.get("RIGHT_SHOULDER")
        if not left_shoulder or not right_shoulder:
            return False
            
        avg_y = (left_shoulder.y + right_shoulder.y) / 2
        
        # Check for vertical bounce compared to last buffered position
        if self.movement_buffer:
            last_y, last_time = self.movement_buffer[-1]
            if abs(avg_y - last_y) > config.walking_movement_threshold_factor:
                self.movement_buffer.append((avg_y, current_time))
        else:
            self.movement_buffer.append((avg_y, current_time))
            
        # Keep buffer to last 1.0 seconds
        self.movement_buffer = [m for m in self.movement_buffer if current_time - m[1] <= 1.0]
        
        # If we have 2+ oscillations in 1s, we are walking
        return len(self.movement_buffer) >= 2

    def detect_leaning(self, landmarks: Dict[str, Coordinate]) -> str:
        """Detect side lean (left/right) by comparing shoulder center vs hip center."""
        l_shoulder = landmarks.get("LEFT_SHOULDER")
        r_shoulder = landmarks.get("RIGHT_SHOULDER")
        l_hip = landmarks.get("LEFT_HIP")
        r_hip = landmarks.get("RIGHT_HIP")
        
        if not all([l_shoulder, r_shoulder, l_hip, r_hip]):
            return "neutral"
            
        shoulder_center_x = (l_shoulder.x + r_shoulder.x) / 2
        hip_center_x = (l_hip.x + r_hip.x) / 2
        
        lean_offset = shoulder_center_x - hip_center_x
        # 5% threshold for deadzone
        if lean_offset > 0.05:
            return "right"
        elif lean_offset < -0.05:
            return "left"
        return "neutral"

    def detect_step_back(self, landmarks: Dict[str, Coordinate], baseline_scale: float) -> bool:
        """Moving away from camera makes shoulder distance smaller."""
        l_shoulder = landmarks.get("LEFT_SHOULDER")
        r_shoulder = landmarks.get("RIGHT_SHOULDER")
        if not l_shoulder or not r_shoulder:
            return False
        
        current_scale = calculate_distance(l_shoulder, r_shoulder)
        # 15% decrease from baseline = moving away (S).
        return current_scale < baseline_scale * 0.85

    def is_both_arms_raised(self, landmarks: Dict[str, Coordinate]) -> bool:
        return self.detect_arm_raised(landmarks, "left") and self.detect_arm_raised(landmarks, "right")

    def is_both_arms_horizontal(self, landmarks: Dict[str, Coordinate]) -> bool:
        return self.is_arm_horizontal(landmarks, "left") and self.is_arm_horizontal(landmarks, "right")

    def match_gesture(self, live_landmarks: Dict[str, Coordinate], template: Dict[str, Coordinate], tolerance: float = 0.1) -> bool:

        """Template matching between live pose and recorded gesture."""
        for part, template_coord in template.items():
            live_coord = live_landmarks.get(part)
            if not live_coord:
                return False
            if calculate_distance(live_coord, template_coord) > tolerance:
                return False
        return True



