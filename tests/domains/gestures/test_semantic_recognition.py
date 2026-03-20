import pytest
from domains.gestures.service.recognition_service import RecognitionService
from domains.gestures.types.gesture_types import Coordinate

@pytest.fixture
def recognition_service():
    return RecognitionService()

def test_detect_jump_logic(recognition_service):
    # Setup baseline Calibration
    base_height = 0.5 # Normal standing height
    
    # Jump scenario (shoulder average moves up significantly to Y=0.3)
    # Mediapipe Y increases downwards: 0.5 -> 0.3 means moving UP.
    jump_pose = {
        "LEFT_SHOULDER": Coordinate(x=0.4, y=0.3),
        "RIGHT_SHOULDER": Coordinate(x=0.6, y=0.3)
    }
    
    # Non-jump scenario (only small movement to Y=0.45)
    stay_pose = {
        "LEFT_SHOULDER": Coordinate(x=0.4, y=0.45),
        "RIGHT_SHOULDER": Coordinate(x=0.6, y=0.45)
    }
    
    # Detect jump using logical threshold 0.1
    assert recognition_service.detect_jump(jump_pose, base_height) is True
    assert recognition_service.detect_jump(stay_pose, base_height) is False

def test_detect_arm_raised(recognition_service):
    # Arm raised: Elbow, Shoulder, Hip angle > 60
    # Setup pose where elbow is far from hip in angle (e.g. at shoulder level)
    raised_pose = {
        "LEFT_ELBOW": Coordinate(x=0.2, y=0.5), # Outwards
        "LEFT_SHOULDER": Coordinate(x=0.4, y=0.5),
        "LEFT_HIP": Coordinate(x=0.4, y=0.8)
    }
    # This forms a 90 degree angle (elbow-shoulder-hip)
    assert recognition_service.detect_arm_raised(raised_pose, arm="left") is True

    # Arm lowered: all in same vertical line
    lowered_pose = {
        "LEFT_ELBOW": Coordinate(x=0.4, y=0.6),
        "LEFT_SHOULDER": Coordinate(x=0.4, y=0.5),
        "LEFT_HIP": Coordinate(x=0.4, y=0.8)
    }
    # This forms a 0 or 180 degree angle
    assert recognition_service.detect_arm_raised(lowered_pose, arm="left") is False

def test_match_gesture_template(recognition_service):
    template = {
        "wrist": Coordinate(x=0.1, y=0.2),
        "elbow": Coordinate(x=0.3, y=0.4)
    }
    
    # Matching pose within 0.1 tolerance
    match_pose = {
        "wrist": Coordinate(x=0.12, y=0.22), # distance ~0.02
        "elbow": Coordinate(x=0.3, y=0.4)
    }
    
    # Divergent pose
    fail_pose = {
        "wrist": Coordinate(x=0.5, y=0.5),
        "elbow": Coordinate(x=0.3, y=0.4)
    }
    
    assert recognition_service.match_gesture(match_pose, template) is True
    assert recognition_service.match_gesture(fail_pose, template) is False

def test_detect_walking_logic(recognition_service):
    # Setup initial state
    t0 = 1000.0
    landmarks_a = {"LEFT_SHOULDER": Coordinate(x=0.4, y=0.5), "RIGHT_SHOULDER": Coordinate(x=0.6, y=0.5)}
    
    # 1. First movement (start buffer)
    assert recognition_service.detect_walking_in_place(landmarks_a, t0) is False
    
    # 2. Second movement (large vertical bounce at t0.2)
    landmarks_b = {"LEFT_SHOULDER": Coordinate(x=0.4, y=0.6), "RIGHT_SHOULDER": Coordinate(x=0.6, y=0.6)}
    assert recognition_service.detect_walking_in_place(landmarks_b, t0 + 0.2) is True
    
    # 3. Time out (check buffer pruning at t1.5)
    assert recognition_service.detect_walking_in_place(landmarks_b, t0 + 1.5) is False

def test_detect_leaning_logic(recognition_service):
    # Lean Right (Shoulder center X > Hip center X)
    right_lean = {
        "LEFT_SHOULDER": Coordinate(x=0.5, y=0.4), "RIGHT_SHOULDER": Coordinate(x=0.7, y=0.4), # Center = 0.6
        "LEFT_HIP": Coordinate(x=0.4, y=0.8), "RIGHT_HIP": Coordinate(x=0.6, y=0.8) # Center = 0.5
    }
    assert recognition_service.detect_leaning(right_lean) == "right"
    
    # Neutral
    neutral = {
        "LEFT_SHOULDER": Coordinate(x=0.4, y=0.4), "RIGHT_SHOULDER": Coordinate(x=0.6, y=0.4), # Center = 0.5
        "LEFT_HIP": Coordinate(x=0.4, y=0.8), "RIGHT_HIP": Coordinate(x=0.6, y=0.8) # Center = 0.5
    }
    assert recognition_service.detect_leaning(neutral) == "neutral"

def test_detect_jump_missing_landmarks(recognition_service):

    # Missing landmarks should not cause crash but return False
    empty_pose = {}
    assert recognition_service.detect_jump(empty_pose, 0.5) is False
