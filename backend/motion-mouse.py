import cv2
import mediapipe as mp
import pyautogui
import math

# Initialize MediaPipe Hands and OpenCV
mp_hands = mp.solutions.hands
mp_drawing = mp.solutions.drawing_utils
hands = mp_hands.Hands(min_detection_confidence=0.7, min_tracking_confidence=0.7)

# Set screen width and height
screen_width, screen_height = pyautogui.size()

# Capture video from the webcam
cap = cv2.VideoCapture(0)

# Deadzone distance threshold
deadzone_threshold = 30

# Initialize previous cursor position
prev_x, prev_y = None, None

def calculate_distance(x1, y1, x2, y2):
    return math.sqrt((x2 - x1) ** 2 + (y2 - y1) ** 2)

try:
    while True:
        # Read frame from the webcam
        success, frame = cap.read()
        if not success:
            break

        # Flip the frame horizontally for a mirror view
        frame = cv2.flip(frame, 1)
        h, w, _ = frame.shape

        # Convert the BGR frame to RGB for MediaPipe processing
        rgb_frame = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
        results = hands.process(rgb_frame)

        # Check if hand landmarks are detected
        if results.multi_hand_landmarks:
            for hand_landmarks in results.multi_hand_landmarks:
                # Draw hand landmarks on the frame (optional)
                mp_drawing.draw_landmarks(frame, hand_landmarks, mp_hands.HAND_CONNECTIONS)

                # Extract landmark coordinates for index finger tip
                index_finger = hand_landmarks.landmark[mp_hands.HandLandmark.INDEX_FINGER_TIP]
                cursor_x = int(index_finger.x * screen_width)
                cursor_y = int(index_finger.y * screen_height)

                # Only update cursor if movement exceeds the deadzone threshold
                if prev_x is None or calculate_distance(prev_x, prev_y, cursor_x, cursor_y) > deadzone_threshold:
                    pyautogui.moveTo(cursor_x, cursor_y)
                    prev_x, prev_y = cursor_x, cursor_y

        # Display the frame with landmarks
        cv2.imshow("Hand Mouse Control", frame)

        # Press 'q' to quit
        if cv2.waitKey(1) & 0xFF == ord('q'):
            break
finally:
    # Release resources
    cap.release()
    cv2.destroyAllWindows()
