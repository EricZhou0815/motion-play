import cv2
import pyautogui
import threading
import json
import queue
import sys
import time
import base64
from providers.vision_provider import VisionProvider
from providers.input_provider import InputProvider
from domains.gestures.service.recognition_service import RecognitionService
from domains.gestures.types.gesture_types import GestureConfig

class CameraRuntime:
    def __init__(self, vision: VisionProvider, recognition: RecognitionService, input_prov: InputProvider, gesture_service: 'GestureService', username: str):
        self.vision = vision
        self.recognition = recognition
        self.input = input_prov
        self.gesture_service = gesture_service
        self.username = username
        self.screen_w, self.screen_h = pyautogui.size()
        self.base_height = None
        self.base_scale = None # Baseline shoulder width for S detection
        self.custom_gestures = []
        self.command_queue = queue.Queue()
        self.running = True

    def _listen_to_stdin(self):
        """Threaded listener for commands from Electron."""
        while self.running:
            line = sys.stdin.readline()
            if not line: break
            cmd = line.strip()
            if cmd:
                print(f"DEBUG: Python Engine received command: {cmd}")
                self.command_queue.put(cmd)

    def _process_remote_command(self, cmd_str, frame):
        """Handle JSON or string commands from UI."""
        try:
            if not cmd_str: return
            print(f"DEBUG: Processing command: {cmd_str}")
            
            if cmd_str.startswith("CAPTURE:"):
                parts = cmd_str.split(":")
                name = parts[1] if len(parts) > 1 else "NewGesture"
                key = parts[2] if len(parts) > 2 else "g"
                
                print(f"📸 UI Triggered Capture: {name} -> {key}")
                new_landmarks = self.vision.get_landmarks_snapshot(frame)
                if not new_landmarks:
                    print("⚠️ Capture Failed: No landmarks detected in current frame.")
                    return

                new_g = GestureConfig(
                    gesture_id=int(time.time()), # Use timestamp for unique ID
                    gesture_name=name,
                    keyboard_input=key,
                    landmarks=new_landmarks
                )
                self.gesture_service.add_gesture(self.username, new_g)
                self.custom_gestures.append(new_g)
                # Notify UI back via standard event protocol
                event_data = f"EVENT:GESTURE_SAVED:{json.dumps(new_g.model_dump(mode='json'))}"
                print(event_data)
        except Exception as e:
            print(f"ERROR: Failed to process remote command: {e}")

    def run(self):
        # Initial load of gestures from DB
        self.custom_gestures = self.gesture_service.list_all_gestures(self.username)
        print(f"📁 Loaded {len(self.custom_gestures)} custom gesture bindings.")

        # Start background listener for Electron commands
        threading.Thread(target=self._listen_to_stdin, daemon=True).start()

        cap = cv2.VideoCapture(0)
        print("🚀 WoW Immersive Engine Active. UI Connected.")

        while cap.isOpened() and self.running:
            ret, frame = cap.read()
            if not ret: break
            
            p_res, h_res = self.vision.process_frame(frame)
            p_land = self.vision.map_pose_landmarks(p_res)
            h_tip = self.vision.map_hand_landmarks(h_res)

            # --- STREAM FRAME & LANDMARKS TO UI ---
            if p_land:
                # 1. Landmarks (JSON)
                land_data = {k: {"x": v.x, "y": v.y} for k, v in p_land.items()}
                print(f"DATA:LANDMARKS:{json.dumps(land_data)}")
                
                # 2. Frame (Base64) - Draw landmarks on frame first
                self.vision.drawing.draw_landmarks(
                    frame, p_res.pose_landmarks, self.vision.mp_pose.POSE_CONNECTIONS
                )
                _, buffer = cv2.imencode('.jpg', frame, [cv2.IMWRITE_JPEG_QUALITY, 70])
                jpg_as_text = base64.b64encode(buffer).decode('utf-8')
                print(f"DATA:FRAME:{jpg_as_text}")

            # --- CHECK REMOTE COMMANDS ---
            try:
                while not self.command_queue.empty():
                    cmd = self.command_queue.get_nowait()
                    self._process_remote_command(cmd, frame)
            except queue.Empty:
                pass

            # 1. Calibration
            key = cv2.waitKey(1) & 0xFF
            if self.base_height is None or key == ord('c'):
                self.base_height = self.recognition.calculate_base_height(p_land)
                l = p_land.get("LEFT_SHOULDER")
                r = p_land.get("RIGHT_SHOULDER")
                if l and r:
                    from domains.gestures.utils.math_utils import calculate_distance
                    self.base_scale = calculate_distance(l, r)
                    print(f"📊 Baseline Calibrated: Height={self.base_height:.2f}, Scale={self.base_scale:.2f}")

            # 2. Movement Controls (W, S, A, D, Space)
            if p_land and self.base_height:
                # Dynamic matching from DB
                for g in self.custom_gestures:
                    if g.landmarks and self.recognition.match_gesture(p_land, g.landmarks):
                        self.input.press_key(g.keyboard_input)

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

            if key == ord('q'): break
            
        cap.release()
        self.running = False
