import cv2
import pyautogui
import threading
import json
import queue
import sys
import time
import base64
import traceback
from typing import List, Dict, Optional
from providers.vision_provider import VisionProvider
from providers.input_provider import InputProvider
from providers.telemetry_provider import TelemetryProvider
from domains.gestures.service.recognition_service import RecognitionService
from domains.gestures.types.gesture_types import GestureConfig

class CameraRuntime:
    def __init__(self, vision: VisionProvider, recognition: RecognitionService, input_prov: InputProvider, gesture_service: 'GestureService', telemetry: TelemetryProvider, username: str):
        self.vision = vision
        self.recognition = recognition
        self.input = input_prov
        self.gesture_service = gesture_service
        self.telemetry = telemetry
        self.username = username
        
        # UI & System State
        self.screen_w, self.screen_h = pyautogui.size()
        self.running = threading.Event()
        self.real_input_enabled = True
        self.last_press_time = {} # Debounce map
        
        # Baseline / Calibration
        self.base_height = None
        self.base_scale = None
        self.custom_gestures: List[GestureConfig] = []
        
        # Thread-safe Pipelines
        self.frame_queue = queue.Queue(maxsize=1)  # Only keep the absolute latest frame
        self.command_queue = queue.Queue()
        self.ui_event_queue = queue.Queue() # Landmark/Status events to UI
        
        # Smart Buffer State
        from domains.gestures.service.gesture_analyzer import GestureAnalyzer
        self.gesture_analyzer = GestureAnalyzer()
        self.is_recording = False
        self.record_buffer = []
        self.record_name = ""
        self.record_key = ""


    def _listen_to_stdin(self):
        """Threaded listener for commands from Electron."""
        print("DEBUG: Stdin listener started.", file=sys.stderr)
        while self.running.is_set():
            line = sys.stdin.readline()
            if not line: 
                self.running.clear()
                break
            cmd = line.strip()
            if cmd:
                self.command_queue.put(cmd)

    def _capture_loop(self):
        """Dedicated thread for high-speed camera acquisition."""
        cap = cv2.VideoCapture(0)
        if not cap.isOpened():
            print("ERROR: Could not open camera.")
            self.running.clear()
            return

        print("DEBUG: Capture loop started.", file=sys.stderr)
        while self.running.is_set():
            ret, frame = cap.read()
            if not ret:
                print("WARNING: Failed to read frame from camera.")
                continue
            
            # Frame Dropping logic: Always ensure processing sees the freshest data
            try:
                # Clear existing frame to make room for newest
                if not self.frame_queue.empty():
                    self.frame_queue.get_nowait()
                self.frame_queue.put_nowait(frame)
            except queue.Full:
                pass
        
        cap.release()
        print("DEBUG: Capture loop terminated.", file=sys.stderr)

    def _process_remote_command(self, cmd_str: str, current_frame):
        """Handle JSON or string commands from UI."""
        try:
            if cmd_str.startswith("RECORD_START:"):
                parts = cmd_str.split(":")
                self.record_name = parts[1] if len(parts) > 1 else "NewGesture"
                self.record_key = parts[2] if len(parts) > 2 else "g"
                self.record_buffer = [] # Reset buffer
                self.is_recording = True
                print(f"DEBUG: Smart Buffer Recording STARTED for {self.record_name}", file=sys.stderr)

            elif cmd_str == "RECORD_STOP":
                self.is_recording = False
                print(f"DEBUG: Smart Buffer Recording STOPPED. Captured {len(self.record_buffer)} frames.", file=sys.stderr)
                
                # Auto-analyze buffer to find the best gesture representation
                new_g = self.gesture_analyzer.process_buffer(self.record_buffer, self.record_name, self.record_key)
                if new_g:
                    self.gesture_service.add_gesture(self.username, new_g)
                    self.custom_gestures.append(new_g)
                    # Notify UI of success
                    print(f"EVENT:GESTURE_SAVED:{json.dumps(new_g.model_dump(mode='json'))}", flush=True)
                else:
                    print("DATA:ERROR:Failed to analyze recording. Please try again.")

            elif cmd_str.startswith("CAPTURE:"):
                # Legacy single-frame capture
                parts = cmd_str.split(":")
                name = parts[1] if len(parts) > 1 else "NewGesture"
                key = parts[2] if len(parts) > 2 else "g"
                
                new_landmarks = self.vision.get_landmarks_snapshot(current_frame)
                if not new_landmarks:
                    print("DATA:ERROR:No landmarks detected for capture.")
                    return

                new_g = GestureConfig(
                    gesture_id=int(time.time()),
                    gesture_name=name,
                    keyboard_input=key,
                    landmarks=new_landmarks
                )
                self.gesture_service.add_gesture(self.username, new_g)
                self.custom_gestures.append(new_g)
                # Success notification
                print(f"EVENT:GESTURE_SAVED:{json.dumps(new_g.model_dump(mode='json'))}", flush=True)
            
            elif cmd_str.startswith("TOGGLE_INPUT:"):
                state = cmd_str.split(":")[1]
                self.real_input_enabled = (state == "ON")
                print(f"DEBUG: Real Input Mode: {'ENABLED' if self.real_input_enabled else 'DISABLED'}", file=sys.stderr)
            
            elif cmd_str == "QUIT":
                self.running.clear()
        except Exception as e:
            print(f"ERROR: Command processing failed: {e}", file=sys.stderr)

    def _processing_loop(self):
        """Heart of the engine: runs Vision & Recognition."""
        print("DEBUG: Processing loop started.", file=sys.stderr)
        last_metrics_time = time.time()
        
        while self.running.is_set():
            try:
                frame = self.frame_queue.get(timeout=1.0)
                
                # Start tracking performance
                proc_start = self.telemetry.start_processing()
                
                # 1. Vision Analysis (Pose & Hands)
                p_res, h_res = self.vision.process_frame(frame)
                p_land = self.vision.map_pose_landmarks(p_res)
                h_tip = self.vision.map_hand_landmarks(h_res)

                # 2. UI Updates (Landmarks & Frame)
                if p_land:
                    if self.is_recording:
                        self.record_buffer.append(p_land) # Feed temporal buffer
                        
                    land_data = {k: {"x": v.x, "y": v.y} for k, v in p_land.items()}
                    print(f"DATA:LANDMARKS:{json.dumps(land_data)}", flush=True)
                    
                    # Draw for UI preview
                    self.vision.drawing.draw_landmarks(
                        frame, p_res.pose_landmarks, self.vision.mp_pose.POSE_CONNECTIONS
                    )
                    _, buffer = cv2.imencode('.jpg', frame, [cv2.IMWRITE_JPEG_QUALITY, 70])
                    jpg_as_text = base64.b64encode(buffer).decode('utf-8')
                    print(f"DATA:FRAME:{jpg_as_text}", flush=True)

                # 3. Recognition & Input Control
                if p_land:
                    # Calibration on demand
                    if self.base_height is None:
                        self.base_height = self.recognition.calculate_base_height(p_land)
                        l, r = p_land.get("LEFT_SHOULDER"), p_land.get("RIGHT_SHOULDER")
                        if l and r:
                            from domains.gestures.utils.math_utils import calculate_distance
                            self.base_scale = calculate_distance(l, r)

                    # Dynamic matching
                    for g in self.custom_gestures:
                        if self.recognition.match_gesture(p_land, g):
                            self._trigger_input(g.keyboard_input)

                    # Hardcoded Core Controls
                    lean = self.recognition.detect_leaning(p_land)
                    if lean == "left": self._trigger_input('a', 0.1)
                    elif lean == "right": self._trigger_input('d', 0.1)

                    if self.recognition.detect_jump(p_land, self.base_height):
                        self._trigger_input('space')
                    elif self.recognition.detect_walking_in_place(p_land, time.time()):
                        self._trigger_input('w', 0.2)
                    elif self.base_scale and self.recognition.detect_step_back(p_land, self.base_scale):
                        self._trigger_input('s', 0.2)

                    # Combat Rotation
                    if self.recognition.is_both_arms_raised(p_land): self._trigger_input('3')
                    elif self.recognition.detect_arm_raised(p_land, "left"): self._trigger_input('1')
                    elif self.recognition.detect_arm_raised(p_land, "right"): self._trigger_input('2')

                # Mouse (Hand)
                if h_tip:
                    mx, my = self.recognition.calculate_mouse_position(h_tip, self.screen_w, self.screen_h)
                    if self.real_input_enabled:
                        self.input.mouse_move(mx, my)

                # Record metrics
                self.telemetry.record_latency(proc_start)
                
                # Periodically send metrics to UI
                if time.time() - last_metrics_time > 1.0:
                    metrics = self.telemetry.get_metrics()
                    print(f"DATA:METRICS:{json.dumps(metrics)}", flush=True)
                    last_metrics_time = time.time()

                # 4. Handle pending commands
                while not self.command_queue.empty():
                    cmd = self.command_queue.get_nowait()
                    self._process_remote_command(cmd, frame)

            except queue.Empty:
                continue
            except Exception as e:
                print(f"ERROR in processing loop: {e}", file=sys.stderr)
                traceback.print_exc()

    def run(self):
        """Starts the multi-threaded orchestration."""
        self.custom_gestures = self.gesture_service.list_all_gestures(self.username)
        print(f"📁 Loaded {len(self.custom_gestures)} custom gesture bindings.", file=sys.stderr)

        self.running.set()
        
        threads = [
            threading.Thread(target=self._capture_loop, daemon=True),
            threading.Thread(target=self._processing_loop, daemon=True),
            threading.Thread(target=self._listen_to_stdin, daemon=True)
        ]

        for t in threads: t.start()

        print("🚀 WOW Scalable Engine Active. Pipelines Running.", flush=True)

        try:
            while self.running.is_set():
                time.sleep(0.1)
        except KeyboardInterrupt:
            print("\n🛑 Interrupted by user.", file=sys.stderr)
        finally:
            self.running.clear()
            for t in threads:
                if t.is_alive(): t.join(timeout=1.0)
            print("👋 Engine Shutdown Complete.", file=sys.stderr)

    def _trigger_input(self, key_name: str, cooldown: float = 0.5):
        """Handles debounced input and state notification."""
        now = time.time()
        if key_name in self.last_press_time and (now - self.last_press_time[key_name]) < cooldown:
            return

        print(f"DATA:INPUT_EVENT:{key_name}", flush=True)
        self.last_press_time[key_name] = now

        if self.real_input_enabled:
            self.input.press_key(key_name)
