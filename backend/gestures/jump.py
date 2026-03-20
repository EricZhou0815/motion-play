import mediapipe as mp
import time
from pynput.keyboard import Controller, Key

# Initialize MediaPipe and set up video capture
mp_pose = mp.solutions.pose
keyboard = Controller()

# Parameters for jump detection
JUMP_MOVEMENT_THRESHOLD = 0.08  # Large upward movement threshold
JUMP_COOLDOWN = 1.0  # Minimum time between jumps (to prevent repeated triggers)
last_jump_time = 0  # Track the last jump time to avoid false positives

def detect_jump(landmarks,key_name):
    global last_jump_time

    # Get the y-coordinates of both shoulders and hips
    left_shoulder_y = landmarks[mp_pose.PoseLandmark.LEFT_SHOULDER.value].y
    right_shoulder_y = landmarks[mp_pose.PoseLandmark.RIGHT_SHOULDER.value].y
    left_hip_y = landmarks[mp_pose.PoseLandmark.LEFT_HIP.value].y
    right_hip_y = landmarks[mp_pose.PoseLandmark.RIGHT_HIP.value].y
    
    # Average y-coordinates for shoulders and hips
    avg_shoulder_y = (left_shoulder_y + right_shoulder_y) / 2
    avg_hip_y = (left_hip_y + right_hip_y) / 2

    # Calculate the time since the last detected jump
    current_time = time.time()
    time_since_last_jump = current_time - last_jump_time

    # Detect if there's a significant upward movement in both shoulders and hips
    if time_since_last_jump > JUMP_COOLDOWN and avg_shoulder_y < avg_hip_y - JUMP_MOVEMENT_THRESHOLD:
        # Register the jump
        keyboard.press(key_name)
        keyboard.release(key_name)
        print("Detected: Jump")
        last_jump_time = current_time  # Update last jump time to avoid repeated detections
