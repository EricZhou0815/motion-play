import cv2
import mediapipe as mp
import time
from pynput.keyboard import Controller, Key

# Initialize MediaPipe and keyboard controller
mp_pose = mp.solutions.pose
pose = mp_pose.Pose()
keyboard = Controller()

# Parameters for movement detection with base height
BASE_HEIGHT_DURATION = 2.0  # Seconds to establish base height
base_height = None  # Stores the base shoulder height
base_height_time = time.time()  # Start time for capturing base height

# Parameters for jump detection
JUMP_MOVEMENT_THRESHOLD_FACTOR = 1.0  # Large upward movement threshold
JUMP_COOLDOWN = 1.0  # Minimum time between jumps
last_jump_time = 1.0  # Track the last jump time to avoid false positives

# Parameters for movement detection using shoulder distance as base
RUNNING_MOVEMENT_THRESHOLD_FACTOR = 0.6  # Larger movement for running
WALKING_MOVEMENT_THRESHOLD_FACTOR = 0.3  # Smaller movement for walking
RUNNING_FREQUENCY_THRESHOLD = 2.0  # Movements per second for running
WALKING_FREQUENCY_THRESHOLD = 1.0  # Movements per second for walking
movement_buffer = []

import math

# Function to calculate Euclidean distance between two landmarks
def calculate_distance(landmark1, landmark2):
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
        else:
            base_height = (base_height + avg_shoulder_y) / 2  # Averaging to smooth out variations
    return avg_shoulder_y


# Gesture detection functions
def detect_jump(landmarks, key_name):
    global last_jump_time

    left_shoulder = landmarks[mp_pose.PoseLandmark.LEFT_SHOULDER.value]
    right_shoulder = landmarks[mp_pose.PoseLandmark.RIGHT_SHOULDER.value]
    left_hip = landmarks[mp_pose.PoseLandmark.LEFT_HIP.value]
    right_hip = landmarks[mp_pose.PoseLandmark.RIGHT_HIP.value]
    
    # Calculate shoulder distance as the base for movement threshold
    shoulder_distance = calculate_distance(left_shoulder, right_shoulder)

    print(shoulder_distance)
    
    # Define a dynamic jump threshold based on shoulder distance
    dynamic_jump_threshold = shoulder_distance * JUMP_MOVEMENT_THRESHOLD_FACTOR  # Adjust this factor based on sensitivity

    # Average y-coordinates for shoulders and hips
    avg_shoulder_y = (left_shoulder.y + right_shoulder.y) / 2
    avg_hip_y = (left_hip.y + right_hip.y) / 2
    current_time = time.time()
    time_since_last_jump = current_time - last_jump_time

    # Detect jump based on dynamic threshold
    if time_since_last_jump > JUMP_COOLDOWN and avg_shoulder_y < avg_hip_y - dynamic_jump_threshold:
        keyboard.press(key_name)
        keyboard.release(key_name)
        print("Detected: Jump")
        last_jump_time = current_time
        return True
    return False

def detect_running_in_place(landmarks, key_name):
    """Detect running based on shoulder bounce and frequency."""
    global movement_buffer

    # Calculate shoulder distance as the baseline
    left_shoulder = landmarks[mp_pose.PoseLandmark.LEFT_SHOULDER.value]
    right_shoulder = landmarks[mp_pose.PoseLandmark.RIGHT_SHOULDER.value]
    shoulder_distance = calculate_distance(left_shoulder, right_shoulder)

    # Set dynamic thresholds based on shoulder distance
    dynamic_running_threshold = shoulder_distance * RUNNING_MOVEMENT_THRESHOLD_FACTOR

    # Average y-position of shoulders
    avg_shoulder_y = (left_shoulder.y + right_shoulder.y) / 2
    current_time = time.time()

    # Check for a significant vertical bounce
    if movement_buffer and abs(avg_shoulder_y - movement_buffer[-1][0]) > dynamic_running_threshold:
        movement_buffer.append((avg_shoulder_y, current_time))
        movement_buffer = [m for m in movement_buffer if current_time - m[1] <= 1.0]
        
        # Calculate the frequency of movements
        movement_frequency = len(movement_buffer)
        
        # Detect running based on frequency and movement threshold
        if movement_frequency >= RUNNING_FREQUENCY_THRESHOLD:
            keyboard.press(key_name)
            keyboard.release(key_name)
            print("Detected: Running in place")
            return True

    # Initialize buffer with current movement if empty
    if not movement_buffer:
        movement_buffer.append((avg_shoulder_y, current_time))
    return False

def detect_walking_in_place(landmarks, key_name):
    """Detect walking based on shoulder bounce and frequency."""
    global movement_buffer

    # Calculate shoulder distance as the baseline
    left_shoulder = landmarks[mp_pose.PoseLandmark.LEFT_SHOULDER.value]
    right_shoulder = landmarks[mp_pose.PoseLandmark.RIGHT_SHOULDER.value]
    shoulder_distance = calculate_distance(left_shoulder, right_shoulder)

    # Set dynamic thresholds based on shoulder distance
    dynamic_walking_threshold = shoulder_distance * WALKING_MOVEMENT_THRESHOLD_FACTOR

    # Average y-position of shoulders
    avg_shoulder_y = (left_shoulder.y + right_shoulder.y) / 2
    current_time = time.time()

    # Check for a small vertical bounce
    if movement_buffer and abs(avg_shoulder_y - movement_buffer[-1][0]) > dynamic_walking_threshold:
        movement_buffer.append((avg_shoulder_y, current_time))
        movement_buffer = [m for m in movement_buffer if current_time - m[1] <= 1.0]
        
        # Calculate the frequency of movements
        movement_frequency = len(movement_buffer)
        
        # Detect walking based on frequency and movement threshold
        if movement_frequency >= WALKING_FREQUENCY_THRESHOLD:
            keyboard.press(key_name)
            keyboard.release(key_name)
            print("Detected: Walking in place")
            return True

    # Initialize buffer with current movement if empty
    if not movement_buffer:
        movement_buffer.append((avg_shoulder_y, current_time))
    return False

# Main loop to process video frames and call detection functions
cap = cv2.VideoCapture(0)

while cap.isOpened():
    ret, frame = cap.read()
    if not ret:
        break

    frame_rgb = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
    result = pose.process(frame_rgb)
    
    if result.pose_landmarks:
        # Draw landmarks on the frame for visualization
        mp.solutions.drawing_utils.draw_landmarks(
            frame, result.pose_landmarks, mp_pose.POSE_CONNECTIONS)
        
        landmarks = result.pose_landmarks.landmark
        
        # Check for each gesture in order, and stop checking if one is detected
        if detect_jump(landmarks, Key.space):
            continue  # Skip other detections if jump is detected
        elif detect_running_in_place(landmarks, 'd'):
            continue  # Skip other detections if running is detected
        elif detect_walking_in_place(landmarks, 'a'):
            continue  # Skip other detections if walking is detected
    
    cv2.imshow('Gesture Detection', frame)
    
    if cv2.waitKey(10) & 0xFF == ord('q'):
        break

cap.release()
cv2.destroyAllWindows()
