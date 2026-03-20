import sys
from providers.vision_provider import VisionProvider
from providers.input_provider import InputProvider
from domains.gestures.service.recognition_service import RecognitionService
from domains.gestures.runtime.camera_runtime import CameraRuntime

def main():
    print("🌟 Starting Motion-Play Harness...")
    
    # Wiring / Dependency Injection
    vision = VisionProvider()
    input_prov = InputProvider()
    recognition = RecognitionService()
    
    # Initialize the Runtime
    runtime = CameraRuntime(vision, recognition, input_prov)
    
    try:
        runtime.run()
    except KeyboardInterrupt:
        print("\n🛑 Shutting down...")
    except Exception as e:
        print(f"❌ Error during runtime: {e}")
        sys.exit(1)

if __name__ == "__main__":
    main()
