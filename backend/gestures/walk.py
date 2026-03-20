import mediapipe as mp
import time
from pynput.keyboard import Controller, Key

# Initialize MediaPipe and set up video capture
mp_pose = mp.solutions.pose
keyboard = Controller()

# Parameters for upper body movement detection
SHOULDER_MOVEMENT_THRESHOLD = 0.01  # Minimum movement for detecting vertical bounce
FREQUENCY_THRESHOLD = 1.0  # Movements per second for running in place
movement_buffer = []  # Stores timestamps of significant shoulder movements

def detect_running_in_place_with_upper_body(landmarks,key_name):
    '''
    landmarks:
    key_name: the name of the key being pressed for this detection. For example: 'a', 'b', etc.
    
    '''
    global movement_buffer

    # Get the y-coordinates of both shoulders
    left_shoulder_y = landmarks[mp_pose.PoseLandmark.LEFT_SHOULDER.value].y
    right_shoulder_y = landmarks[mp_pose.PoseLandmark.RIGHT_SHOULDER.value].y
    avg_shoulder_y = (left_shoulder_y + right_shoulder_y) / 2  # Average y-position of shoulders
    
    # Use the average shoulder y-coordinate as reference
    current_time = time.time()
    
    # Check if there's a significant vertical bounce in the shoulder movement
    if movement_buffer and abs(avg_shoulder_y - movement_buffer[-1][0]) > SHOULDER_MOVEMENT_THRESHOLD:
        # Add the current timestamp to the buffer
        movement_buffer.append((avg_shoulder_y, current_time))
        
        # Keep only the movements from the last 1 second in the buffer
        movement_buffer = [movement for movement in movement_buffer if current_time - movement[1] <= 1.0]
        
        # Count movements in the buffer to determine frequency
        movement_frequency = len(movement_buffer)
        
        # Detect running in place if frequency exceeds threshold
        if movement_frequency >= FREQUENCY_THRESHOLD:
            keyboard.press(key_name)
            keyboard.release(key_name)
            print("Detected: Running in place using upper body")


    # Add the current shoulder position if buffer is empty (initialization)
    if not movement_buffer:
        movement_buffer.append((avg_shoulder_y, current_time))

