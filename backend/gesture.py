import cv2
import mediapipe as mp
from pynput.keyboard import Controller, Key

# Initialize MediaPipe and keyboard controller
mp_pose = mp.solutions.pose
pose = mp_pose.Pose()
keyboard = Controller()

# Capture video from the webcam
cap = cv2.VideoCapture(0)

def detect_gesture(landmarks):
    left_hand = landmarks[mp_pose.PoseLandmark.LEFT_WRIST.value]
    right_hand = landmarks[mp_pose.PoseLandmark.RIGHT_WRIST.value]
    head = landmarks[mp_pose.PoseLandmark.NOSE.value]
    
    # Gesture 1: Left hand above head
    if left_hand.y < head.y and right_hand.y > head.y:
        keyboard.press('a')
        keyboard.release('a')
        print("Gesture Detected: Left hand above head (A)")

    # Gesture 2: Right hand above head
    elif right_hand.y < head.y and left_hand.y > head.y:
        keyboard.press('d')
        keyboard.release('d')
        print("Gesture Detected: Right hand above head (D)")

    # Gesture 3: Both hands above head
    elif left_hand.y < head.y and right_hand.y < head.y:
        keyboard.press('w')
        keyboard.release('w')
        print("Gesture Detected: Both hands above head (W)")

while cap.isOpened():
    ret, frame = cap.read()
    if not ret:
        break
    
    # Convert frame to RGB and process it with MediaPipe
    frame_rgb = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
    result = pose.process(frame_rgb)
    
    # Check if landmarks are detected
    if result.pose_landmarks:
        # Draw landmarks on the frame
        mp.solutions.drawing_utils.draw_landmarks(
            frame, result.pose_landmarks, mp_pose.POSE_CONNECTIONS)
        
        # Call gesture detection function
        detect_gesture(result.pose_landmarks.landmark)
    
    # Show the frame
    cv2.imshow('Gesture Recognition', frame)
    
    # Exit loop on 'q' key press
    if cv2.waitKey(10) & 0xFF == ord('q'):
        break

# Release resources
cap.release()
cv2.destroyAllWindows()
