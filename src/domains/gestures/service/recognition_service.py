from typing import Dict, List, Optional, Any
from domains.gestures.types.gesture_types import Coordinate
from domains.gestures.utils.math_utils import calculate_distance, calculate_angle, normalize_pose, pose_to_vector, calculate_vector_distance
from domains.gestures.config.gestures_config import config


class RecognitionService:
    def __init__(self):
        self.base_height = None
        self.movement_buffer = []

    def calculate_base_height(self, landmarks: Dict[str, Coordinate]) -> float:
        """Initial baseline calibration from shoulder average."""
        # Using raw Y for calibration is OK, but let's normalize for stability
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
        jump_threshold = config.jump_movement_threshold_factor # 0.1
        return (current_base_height - avg_y) > jump_threshold

    def detect_arm_raised(self, landmarks: Dict[str, Coordinate], arm: str = "left") -> bool:
        """Rule-based: angle check (Scale/Translation invariant)."""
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
            
        angle = calculate_angle(elbow, shoulder, hip)
        return angle > config.arm_raise_angle_threshold

    def is_arm_horizontal(self, landmarks: Dict[str, Coordinate], arm: str = "left", tolerance: float = 0.15) -> bool:
        """Rule-based: checks if elbow/wrist are at shoulder level in NORMALIZED space."""
        norm = normalize_pose(landmarks)
        side = arm.upper()
        shoulder = norm.get(f"{side}_SHOULDER")
        elbow = norm.get(f"{side}_ELBOW")
        wrist = norm.get(f"{side}_WRIST")
        
        if not shoulder or not elbow or not wrist:
            return False
            
        # In normalized space, shoulder is near (0,0). Horizontal means elbow.y and wrist.y are ~0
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
        
        if self.movement_buffer:
            last_y, last_time = self.movement_buffer[-1]
            if abs(avg_y - last_y) > config.walking_movement_threshold_factor:
                self.movement_buffer.append((avg_y, current_time))
        else:
            self.movement_buffer.append((avg_y, current_time))
            
        self.movement_buffer = [m for m in self.movement_buffer if current_time - m[1] <= 1.0]
        return len(self.movement_buffer) >= 2

    def detect_leaning(self, landmarks: Dict[str, Coordinate]) -> str:
        """Side lean detection using normalized horizontal offset."""
        norm = normalize_pose(landmarks)
        l_sh = norm.get("LEFT_SHOULDER")
        r_sh = norm.get("RIGHT_SHOULDER")
        l_hip = norm.get("LEFT_HIP")
        r_hip = norm.get("RIGHT_HIP")
        
        if not all([l_sh, r_sh, l_hip, r_hip]):
            return "neutral"
            
        sh_center_x = (l_sh.x + r_sh.x) / 2
        hip_center_x = (l_hip.x + r_hip.x) / 2
        
        lean_offset = sh_center_x - hip_center_x
        # 0.1 normalized offset is significant
        if lean_offset > 0.1: return "right"
        elif lean_offset < -0.1: return "left"
        return "neutral"

    def detect_step_back(self, landmarks: Dict[str, Coordinate], baseline_scale: float) -> bool:
        """Raw distance check for depth (harder to normalize, needs baseline)."""
        l_sh = landmarks.get("LEFT_SHOULDER")
        r_sh = landmarks.get("RIGHT_SHOULDER")
        if not l_sh or not r_sh:
            return False
        
        current_scale = calculate_distance(l_sh, r_sh)
        return current_scale < baseline_scale * 0.85

    def is_both_arms_raised(self, landmarks: Dict[str, Coordinate]) -> bool:
        return self.detect_arm_raised(landmarks, "left") and self.detect_arm_raised(landmarks, "right")

    def is_both_arms_horizontal(self, landmarks: Dict[str, Coordinate]) -> bool:
        return self.is_arm_horizontal(landmarks, "left") and self.is_arm_horizontal(landmarks, "right")

    def match_gesture(self, live_landmarks: Dict[str, Coordinate], gesture: 'GestureConfig', tolerance: float = 0.2) -> bool:
        """
        Hybrid matching: prioritized high-speed Signature-Vector matching.
        """
        # 1. High-Speed Signature Vector Check (The "WoW" Path)
        if gesture.reference_signature:
            curr_vec = pose_to_vector(live_landmarks)
            dist = calculate_vector_distance(curr_vec, gesture.reference_signature)
            
            # Convert distance to a 0-1 confidence score
            confidence = 1.0 - (dist / 2.0)
            
            # Sensitivity Tuning: 
            # 0.5 is neutral. 1.0 is 10% stricter, 0.0 is 10% looser.
            sensitivity_offset = (gesture.sensitivity - 0.5) * 0.2
            effective_threshold = gesture.confidence_threshold + sensitivity_offset
            
            return confidence >= effective_threshold

        # 2. Rule evaluation (Legacy fallback)
        if gesture.rules:
            if not self.evaluate_rules(live_landmarks, gesture.rules):
                return False
        
        # 3. Simple pose snapshot comparison (Legacy fallback)
        if gesture.landmarks:
            norm_live = normalize_pose(live_landmarks)
            return self._legacy_snapshot_match(norm_live, gesture.landmarks, tolerance)
        
        return False

    def _legacy_snapshot_match(self, norm_live, template_landmarks, tolerance):
        # Kept for backward compatibility with 1-shot uncalibrated captures
        norm_template = normalize_pose(template_landmarks)
        error_sum = 0
        count = 0
        for part, template_coord in norm_template.items():
            live_coord = norm_live.get(part)
            if not live_coord: continue
            dist = calculate_distance(live_coord, template_coord)
            error_sum += dist
            count += 1
        return (error_sum / count) <= tolerance if count > 0 else False

    def evaluate_rules(self, landmarks: Dict[str, Coordinate], rules: Dict[str, Any]) -> bool:
        """Evaluates a dictionary of logical movement rules."""
        for rule, val in rules.items():
            if rule == "require_arm_raised":
                side = val if isinstance(val, str) else "left"
                if not self.detect_arm_raised(landmarks, side): return False
            
            elif rule == "require_both_arms_raised":
                if not self.is_both_arms_raised(landmarks): return False
            
            elif rule == "min_shoulder_width":
                # Ensure user is close enough to camera
                l_sh, r_sh = landmarks.get("LEFT_SHOULDER"), landmarks.get("RIGHT_SHOULDER")
                if not l_sh or not r_sh or calculate_distance(l_sh, r_sh) < val: return False
                
            elif rule == "leaning":
                if self.detect_leaning(landmarks) != val: return False
        
        return True



