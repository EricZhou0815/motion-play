import sys
from providers.vision_provider import VisionProvider
from providers.input_provider import InputProvider
from providers.auth_provider import AuthProvider
from domains.gestures.service.recognition_service import RecognitionService
from domains.gestures.service.gesture_service import GestureService
from domains.gestures.repo.sqlite_gesture_repo import SqliteGestureRepo
from domains.gestures.runtime.camera_runtime import CameraRuntime

def main():
    print("🌟 Starting Motion-Play Harness...")
    
    # Wiring / Dependency Injection
    vision = VisionProvider()
    input_prov = InputProvider()
    recognition = RecognitionService()
    auth = AuthProvider()
    
    # Persistence: Switched to SQLite per user request
    repo = SqliteGestureRepo("motion_play.db")
    gesture_service = GestureService(repo, auth)
    
    # Initialize the Runtime
    # Assume a default user 'player1' for local simplicity
    runtime = CameraRuntime(vision, recognition, input_prov, gesture_service, "player1")
    
    try:
        runtime.run()
    except KeyboardInterrupt:
        print("\n🛑 Shutting down...")
    except Exception as e:
        print(f"❌ Error during runtime: {e}")
        sys.exit(1)

if __name__ == "__main__":
    main()
