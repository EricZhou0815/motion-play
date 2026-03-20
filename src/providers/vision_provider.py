import cv2
import mediapipe as mp
from typing import Optional, Dict
from domains.gestures.types.gesture_types import Coordinate

class VisionProvider:
    def __init__(self, min_detection_confidence=0.7, min_tracking_confidence=0.7):
        self.mp_pose = mp.solutions.pose
        self.mp_hands = mp.solutions.hands
        self.pose = self.mp_pose.Pose(
            min_detection_confidence=min_detection_confidence,
            min_tracking_confidence=min_tracking_confidence
        )
        self.hands = self.mp_hands.Hands(
            min_detection_confidence=min_detection_confidence,
            min_tracking_confidence=min_tracking_confidence
        )
        self.drawing = mp.solutions.drawing_utils

    def process_frame(self, frame_bgr):
        """Processes a frame for both body and hand landmarks."""
        rgb = cv2.cvtColor(frame_bgr, cv2.COLOR_BGR2RGB)
        pose_results = self.pose.process(rgb)
        hands_results = self.hands.process(rgb)
        return pose_results, hands_results

    def map_pose_landmarks(self, results) -> Dict[str, Coordinate]:
        """Convert Mediapipe pose landmarks to our DTOs."""
        if not results.pose_landmarks:
            return {}
        
        # Mapping index to canonical names per MediaPipe
        landmarks = results.pose_landmarks.landmark
        return {
            "NOSE": Coordinate(x=landmarks[0].x, y=landmarks[0].y),
            "LEFT_SHOULDER": Coordinate(x=landmarks[11].x, y=landmarks[11].y),
            "RIGHT_SHOULDER": Coordinate(x=landmarks[12].x, y=landmarks[12].y),
            "LEFT_ELBOW": Coordinate(x=landmarks[13].x, y=landmarks[13].y),
            "RIGHT_ELBOW": Coordinate(x=landmarks[14].x, y=landmarks[14].y),
            "LEFT_WRIST": Coordinate(x=landmarks[15].x, y=landmarks[15].y),
            "RIGHT_WRIST": Coordinate(x=landmarks[16].x, y=landmarks[16].y),
            "LEFT_HIP": Coordinate(x=landmarks[23].x, y=landmarks[23].y),
            "RIGHT_HIP": Coordinate(x=landmarks[24].x, y=landmarks[24].y),
        }

    def map_hand_landmarks(self, results) -> Optional[Coordinate]:
        """Get index finger tip if hand detected."""
        if not results.multi_hand_landmarks:
            return None
        
        # Get the first hand's index finger tip
        hand = results.multi_hand_landmarks[0]
        tip = hand.landmark[self.mp_hands.HandLandmark.INDEX_FINGER_TIP]
        return Coordinate(x=tip.x, y=tip.y)

    def get_landmarks_snapshot(self, frame_bgr) -> Dict[str, Coordinate]:
        """Perform full analysis on a single frame and return pose landmarks."""
        p_res, _ = self.process_frame(frame_bgr)
        return self.map_pose_landmarks(p_res)
