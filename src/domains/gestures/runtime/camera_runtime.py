import cv2
import pyautogui
from providers.vision_provider import VisionProvider
from providers.input_provider import InputProvider
from domains.gestures.service.recognition_service import RecognitionService

class CameraRuntime:
    def __init__(self, vision: VisionProvider, recognition: RecognitionService, input_prov: InputProvider):
        self.vision = vision
        self.recognition = recognition
        self.input = input_prov
        self.screen_w, self.screen_h = pyautogui.size()
        self.base_height = None
        self.base_scale = None # Baseline shoulder width for S detection

    def run(self):
        cap = cv2.VideoCapture(0)
        import time
        print("🚀 WoW Immersive Engine Active. Press 'q' to quit.")

        while cap.isOpened():
            ret, frame = cap.read()
            if not ret: break
            
            p_res, h_res = self.vision.process_frame(frame)
            p_land = self.vision.map_pose_landmarks(p_res)
            h_tip = self.vision.map_hand_landmarks(h_res)

            # 1. Calibration
            if self.base_height is None or cv2.waitKey(1) & 0xFF == ord('c'):
                self.base_height = self.recognition.calculate_base_height(p_land)
                l = p_land.get("LEFT_SHOULDER")
                r = p_land.get("RIGHT_SHOULDER")
                if l and r:
                    from src.domains.gestures.utils.math_utils import calculate_distance
                    self.base_scale = calculate_distance(l, r)
                    print(f"📊 Baseline Calibrated: Height={self.base_height:.2f}, Scale={self.base_scale:.2f}")

            # 2. Movement Controls (W, S, A, D, Space)
            if p_land and self.base_height:
                # Steering (A/D)
                lean = self.recognition.detect_leaning(p_land)
                if lean == "left": self.input.press_key('a')
                elif lean == "right": self.input.press_key('d')

                # Vertical (Space/Forward/Backward)
                if self.recognition.detect_jump(p_land, self.base_height):
                    self.input.press_key('space')
                elif self.recognition.detect_walking_in_place(p_land, time.time()):
                    self.input.press_key('w')
                elif self.base_scale and self.recognition.detect_step_back(p_land, self.base_scale):
                    self.input.press_key('s')

                # 3. Combat Rotation (1-6)
                if self.recognition.is_both_arms_raised(p_land): self.input.press_key('3')
                elif self.recognition.detect_arm_raised(p_land, "left"): self.input.press_key('1')
                elif self.recognition.detect_arm_raised(p_land, "right"): self.input.press_key('2')
                
                if self.recognition.is_both_arms_horizontal(p_land): self.input.press_key('6')
                elif self.recognition.is_arm_horizontal(p_land, "left"): self.input.press_key('4')
                elif self.recognition.is_arm_horizontal(p_land, "right"): self.input.press_key('5')

            # Mouse Cursor (Hand tip)
            if h_tip:
                cx, cy = self.recognition.calculate_mouse_position(h_tip, self.screen_w, self.screen_h)
                self.input.mouse_move(cx, cy)

            self.vision.drawing.draw_landmarks(frame, p_res.pose_landmarks, self.vision.mp_pose.POSE_CONNECTIONS)
            cv2.imshow('WoW Immersive Controller', frame)
            if cv2.waitKey(10) & 0xFF == ord('q'): break
        cap.release()
        cv2.destroyAllWindows()

