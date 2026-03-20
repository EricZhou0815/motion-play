import cv2
import mediapipe as mp
import time
import math
from pynput.keyboard import Controller, Key

# Initialize MediaPipe and keyboard controller
mp_pose = mp.solutions.pose
pose = mp_pose.Pose()
keyboard = Controller()


# Parameters for movement detection with base height
BASE_HEIGHT_DURATION = 2.0  # Seconds to establish base height
base_height = None  # Stores the base shoulder height
base_height_time = time.time()  # Start time for capturing base height

RUNNING_MOVEMENT_THRESHOLD_FACTOR = 0.08
WALKING_MOVEMENT_THRESHOLD_FACTOR = 0.04
JUMP_MOVEMENT_THRESHOLD_FACTOR = 0.1  # Higher threshold for jumps

ARM_RAISE_ANGLE_THRESHOD = 60 # arm raise angle 

movement_buffer = []  # Buffer for movement data



# Helper funcions

def calculate_distance(landmark1, landmark2):
    """Calculate Euclidean distance between two landmarks."""
    return math.sqrt((landmark1.x - landmark2.x) ** 2 + (landmark1.y - landmark2.y) ** 2)

def calculate_base_height(landmarks):
    """Calculate and update the base height using shoulder average during initialization."""
    global base_height, base_height_time

    # Get shoulder y-coordinates
    left_shoulder_y = landmarks[mp_pose.PoseLandmark.LEFT_SHOULDER.value].y
    right_shoulder_y = landmarks[mp_pose.PoseLandmark.RIGHT_SHOULDER.value].y
    avg_shoulder_y = (left_shoulder_y + right_shoulder_y) / 2

    # Update base height within initial duration
    if time.time() - base_height_time <= BASE_HEIGHT_DURATION:
        if base_height is None:
            base_height = avg_shoulder_y
            print("base_height setup done")
        else:
            base_height = (base_height + avg_shoulder_y) / 2  # Averaging to smooth out variations
    return avg_shoulder_y

def calculate_angle(a, b, c):
    """Calculate the angle between three points a, b, and c."""
    # Convert landmark positions to vectors
    ab = (a.x - b.x, a.y - b.y)
    bc = (c.x - b.x, c.y - b.y)
    
    # Calculate dot product and magnitude of vectors
    dot_product = ab[0] * bc[0] + ab[1] * bc[1]
    magnitude_ab = math.sqrt(ab[0] ** 2 + ab[1] ** 2)
    magnitude_bc = math.sqrt(bc[0] ** 2 + bc[1] ** 2)
    
    # Calculate the angle in radians, then convert to degrees
    angle_rad = math.acos(dot_product / (magnitude_ab * magnitude_bc))
    angle_deg = math.degrees(angle_rad)
    
    return angle_deg


def is_arm_horizontal_by_y_level(landmarks, arm="left", tolerance=0.05):
    """Check if the arm(s) is approximately horizontal by comparing y-coordinates with the shoulder."""
    
    def check_arm(shoulder, elbow, wrist):
        """Helper function to check if an arm's elbow and wrist are near the shoulder y-level."""
        lower_bound = shoulder.y - tolerance
        upper_bound = shoulder.y + tolerance
        return lower_bound <= elbow.y <= upper_bound and lower_bound <= wrist.y <= upper_bound

    if arm == "left":
        shoulder = landmarks[mp_pose.PoseLandmark.LEFT_SHOULDER.value]
        elbow = landmarks[mp_pose.PoseLandmark.LEFT_ELBOW.value]
        wrist = landmarks[mp_pose.PoseLandmark.LEFT_WRIST.value]
        if check_arm(shoulder, elbow, wrist):
            print("Left arm is at horizontal level by y-coordinate.")
            return True

    elif arm == "right":
        shoulder = landmarks[mp_pose.PoseLandmark.RIGHT_SHOULDER.value]
        elbow = landmarks[mp_pose.PoseLandmark.RIGHT_ELBOW.value]
        wrist = landmarks[mp_pose.PoseLandmark.RIGHT_WRIST.value]
        if check_arm(shoulder, elbow, wrist):
            print("Right arm is at horizontal level by y-coordinate.")
            return True

    elif arm == "both":
        # Check both arms
        left_shoulder = landmarks[mp_pose.PoseLandmark.LEFT_SHOULDER.value]
        left_elbow = landmarks[mp_pose.PoseLandmark.LEFT_ELBOW.value]
        left_wrist = landmarks[mp_pose.PoseLandmark.LEFT_WRIST.value]
        right_shoulder = landmarks[mp_pose.PoseLandmark.RIGHT_SHOULDER.value]
        right_elbow = landmarks[mp_pose.PoseLandmark.RIGHT_ELBOW.value]
        right_wrist = landmarks[mp_pose.PoseLandmark.RIGHT_WRIST.value]

        if check_arm(left_shoulder, left_elbow, left_wrist) and check_arm(right_shoulder, right_elbow, right_wrist):
            print("Both arms are at horizontal level by y-coordinate.")
            return True

    return False



# Detection functions

def detect_jump(landmarks, key_name):
    """Detect jump based on upward movement from base height."""
    global base_height

    if base_height is None:
        return False  # Skip detection until base height is established

    left_shoulder_y = landmarks[mp_pose.PoseLandmark.LEFT_SHOULDER.value].y
    right_shoulder_y = landmarks[mp_pose.PoseLandmark.RIGHT_SHOULDER.value].y
    avg_shoulder_y = (left_shoulder_y + right_shoulder_y) / 2

    jump_threshold = base_height - (base_height * JUMP_MOVEMENT_THRESHOLD_FACTOR)

    if avg_shoulder_y < jump_threshold:  # Check for jump
        keyboard.press(key_name)
        keyboard.release(key_name)
        print("Detected: Jump")
        return True
    return False

def detect_running_in_place(landmarks, key_name):
    """Detect running based on bounce from base height and frequency."""
    global base_height, movement_buffer

    if base_height is None:
        return False  # Skip detection until base height is established

    left_shoulder_y = landmarks[mp_pose.PoseLandmark.LEFT_SHOULDER.value].y
    right_shoulder_y = landmarks[mp_pose.PoseLandmark.RIGHT_SHOULDER.value].y
    avg_shoulder_y = (left_shoulder_y + right_shoulder_y) / 2

    running_threshold = base_height * RUNNING_MOVEMENT_THRESHOLD_FACTOR
    current_time = time.time()

    if abs(avg_shoulder_y - base_height) > running_threshold:
        movement_buffer.append(current_time)
        movement_buffer = [t for t in movement_buffer if current_time - t <= 1.0]
        if len(movement_buffer) >= 2.0:  # Running frequency threshold
            keyboard.press(key_name)
            keyboard.release(key_name)
            print("Detected: Running in place")
            return True
    return False

def detect_walking_in_place(landmarks, key_name):
    """Detect walking based on smaller bounce from base height and lower frequency."""
    global base_height, movement_buffer

    if base_height is None:
        return False  # Skip detection until base height is established

    left_shoulder_y = landmarks[mp_pose.PoseLandmark.LEFT_SHOULDER.value].y
    right_shoulder_y = landmarks[mp_pose.PoseLandmark.RIGHT_SHOULDER.value].y
    avg_shoulder_y = (left_shoulder_y + right_shoulder_y) / 2

    walking_threshold = base_height * WALKING_MOVEMENT_THRESHOLD_FACTOR
    current_time = time.time()

    if abs(avg_shoulder_y - base_height) > walking_threshold:
        movement_buffer.append(current_time)
        movement_buffer = [t for t in movement_buffer if current_time - t <= 1.0]
        if len(movement_buffer) >= 1.0:  # Walking frequency threshold
            keyboard.press(key_name)
            keyboard.release(key_name)
            print("Detected: Walking in place")
            return True
    return False


def detect_left_arm_raised(landmarks, key_name):
    """Detect if the left arm is raised above the head (angle > 60 degrees)."""
    # Get landmarks for the left shoulder, elbow, and wrist
    left_shoulder = landmarks[mp_pose.PoseLandmark.LEFT_SHOULDER.value]
    left_elbow = landmarks[mp_pose.PoseLandmark.LEFT_ELBOW.value]
    left_wrist = landmarks[mp_pose.PoseLandmark.LEFT_WRIST.value]
    
    # Calculate the angle of the left arm
    angle = calculate_angle(left_shoulder, left_elbow, left_wrist)
    
    # Check if the angle is greater than the threshold
    if angle > ARM_RAISE_ANGLE_THRESHOD:
        keyboard.press(key_name)
        keyboard.release(key_name)
        print("Detected: Left Arm Raised (angle > 60 degrees)")
        return True
    return False

def detect_right_arm_raised(landmarks, key_name):
    """Detect if the right arm is raised above the head (angle > 60 degrees)."""
    # Get landmarks for the right shoulder, elbow, and wrist
    right_shoulder = landmarks[mp_pose.PoseLandmark.RIGHT_SHOULDER.value]
    right_elbow = landmarks[mp_pose.PoseLandmark.RIGHT_ELBOW.value]
    right_wrist = landmarks[mp_pose.PoseLandmark.RIGHT_WRIST.value]
    
    # Calculate the angle of the right arm
    angle = calculate_angle(right_shoulder, right_elbow, right_wrist)
    
    # Check if the angle is greater than the threshold
    if angle > ARM_RAISE_ANGLE_THRESHOD:
        keyboard.press(key_name)
        keyboard.release(key_name)
        print("Detected: Right Arm Raised (angle > 60 degrees)")
        return True
    return False


def detect_both_arms_raised(landmarks, key_name):
    """Detect if both arms are raised above the head (angles > 60 degrees)."""
    # Get landmarks for the left and right shoulders, elbows, and wrists
    left_shoulder = landmarks[mp_pose.PoseLandmark.LEFT_SHOULDER.value]
    left_elbow = landmarks[mp_pose.PoseLandmark.LEFT_ELBOW.value]
    left_wrist = landmarks[mp_pose.PoseLandmark.LEFT_WRIST.value]
    
    right_shoulder = landmarks[mp_pose.PoseLandmark.RIGHT_SHOULDER.value]
    right_elbow = landmarks[mp_pose.PoseLandmark.RIGHT_ELBOW.value]
    right_wrist = landmarks[mp_pose.PoseLandmark.RIGHT_WRIST.value]
    
    # Calculate angles for both arms
    left_angle = calculate_angle(left_shoulder, left_elbow, left_wrist)
    right_angle = calculate_angle(right_shoulder, right_elbow, right_wrist)
    
    # Check if both angles are greater than the threshold
    if left_angle > ARM_RAISE_ANGLE_THRESHOD and right_angle > ARM_RAISE_ANGLE_THRESHOD:
        keyboard.press(key_name)
        keyboard.release(key_name)
        print("Detected: Both Arms Raised (angles > 60 degrees)")
        return True
    return False


'''
Sections to allow user to define their own gestures

'''

# Define a function to calculate relative positions of joints
def calculate_relative_positions(landmarks, reference_point):
    """Calculate the relative position of each joint to a reference point."""
    relative_positions = {}
    ref_x, ref_y = landmarks[reference_point].x, landmarks[reference_point].y
    
    for landmark in mp_pose.PoseLandmark:
        joint = landmark.name
        joint_x = landmarks[landmark.value].x
        joint_y = landmarks[landmark.value].y
        # Calculate relative position
        relative_positions[joint] = (joint_x - ref_x, joint_y - ref_y)
    
    return relative_positions

# Function to record a gesture position (starting or ending)
def record_position(landmarks, reference_point=mp_pose.PoseLandmark.LEFT_HIP.value):
    """Record the relative positions of joints for a single pose."""
    return calculate_relative_positions(landmarks, reference_point)

# Function to define a new gesture with starting and ending positions
def define_gesture(landmarks_start, landmarks_end):
    """Define a gesture by capturing its start and end positions."""
    # Choose a reference point like the hip to calculate relative positions
    reference_point = mp_pose.PoseLandmark.LEFT_HIP.value
    
    # Capture relative positions for starting and ending states
    start_position = record_position(landmarks_start, reference_point)
    end_position = record_position(landmarks_end, reference_point)
    
    # Store gesture template as a dictionary
    gesture_template = {
        "start_position": start_position,
        "end_position": end_position
    }
    
    return gesture_template

# Function to match live positions with a gesture template
def match_gesture(live_landmarks, gesture_template, tolerance=0.1):
    """Check if the live pose matches the defined gesture template within a tolerance."""
    # Use the same reference point for consistency
    reference_point = mp_pose.PoseLandmark.LEFT_HIP.value
    live_position = record_position(live_landmarks, reference_point)
    
    # Compare each joint's position in live_position with start_position and end_position in the template
    match_start = all(
        math.isclose(live_position[joint][0], gesture_template["start_position"][joint][0], abs_tol=tolerance) and
        math.isclose(live_position[joint][1], gesture_template["start_position"][joint][1], abs_tol=tolerance)
        for joint in live_position
    )
    
    match_end = all(
        math.isclose(live_position[joint][0], gesture_template["end_position"][joint][0], abs_tol=tolerance) and
        math.isclose(live_position[joint][1], gesture_template["end_position"][joint][1], abs_tol=tolerance)
        for joint in live_position
    )
    
    # Return True if either start or end matches within tolerance
    return match_start or match_end


'''
Sections to start the camera for detection

'''

# Main loop
cap = cv2.VideoCapture(0)

while cap.isOpened():
    ret, frame = cap.read()
    if not ret:
        break

    frame_rgb = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
    result = pose.process(frame_rgb)
    
    if result.pose_landmarks:
        mp.solutions.drawing_utils.draw_landmarks(
            frame, result.pose_landmarks, mp_pose.POSE_CONNECTIONS)
        
        landmarks = result.pose_landmarks.landmark
        
        # Update or calculate base height
        avg_shoulder_y = calculate_base_height(landmarks)

        # Only perform detections once the base height is set
        if time.time() - base_height_time > BASE_HEIGHT_DURATION:
            if is_arm_horizontal_by_y_level(landmarks, arm="both", tolerance=0.05):
                detect_both_arms_raised(landmarks, 'b')  # Both arms raised
                continue 
            elif is_arm_horizontal_by_y_level(landmarks, arm="left", tolerance=0.05):
                detect_left_arm_raised(landmarks, 'j') # Left arm raise
                continue
            elif is_arm_horizontal_by_y_level(landmarks, arm="right", tolerance=0.05):
                detect_right_arm_raised(landmarks, 'k') # Right arm raise
                continue
            elif detect_jump(landmarks, Key.space):
                continue
            elif detect_running_in_place(landmarks, 'd'):
                continue
            elif detect_walking_in_place(landmarks, 'a'):
                continue

    cv2.imshow('Gesture Detection', frame)
    
    if cv2.waitKey(10) & 0xFF == ord('q'):
        break

cap.release()
cv2.destroyAllWindows()
