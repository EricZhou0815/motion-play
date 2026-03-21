import sys

def main():
    # 🛠 CLI / One-shot commands (Fast DB access without starting Vision/Camera)
    if len(sys.argv) > 1:
        cmd = sys.argv[1]
        
        # 📂 Shared setup for Light Commands (Auth, CRUD)
        from domains.gestures.service.gesture_service import GestureService
        from domains.gestures.repo.sqlite_gesture_repo import SqliteGestureRepo
        from providers.auth_provider import AuthProvider
        
        auth = AuthProvider()
        repo = SqliteGestureRepo("motion_play.db")
        gesture_service = GestureService(repo, auth)

        if cmd == "list" and len(sys.argv) >= 3:
            import json
            target_user = sys.argv[2]
            gestures = gesture_service.list_all_gestures(target_user)
            print(f"DATA:GESTURES:{json.dumps([g.model_dump(mode='json') for g in gestures])}", flush=True)
            sys.exit(0)
            
        elif cmd == "update" and len(sys.argv) >= 4:
            target_user = sys.argv[2]
            gid = int(sys.argv[3])
            updates = {}
            if len(sys.argv) >= 5 and sys.argv[4] != "null":
                updates["keyboard_input"] = sys.argv[4]
            if len(sys.argv) >= 6 and sys.argv[5] != "null":
                updates["gesture_name"] = sys.argv[5]
            if len(sys.argv) >= 7 and sys.argv[6] != "null":
                updates["sensitivity"] = float(sys.argv[6])
            
            gesture_service.update_gesture(target_user, gid, updates)
            print(f"✅ Gesture {gid} updated.", flush=True)
            sys.exit(0)
            
        elif cmd == "delete" and len(sys.argv) >= 4:
            target_user = sys.argv[2]
            gid = int(sys.argv[3])
            gesture_service.delete_gesture(target_user, gid)
            print(f"✅ Gesture {gid} deleted.", flush=True)
            sys.exit(0)

        elif cmd == "login" and len(sys.argv) >= 4:
            user_or_email = sys.argv[2]
            pwd = sys.argv[3]
            res = gesture_service.login_user(user_or_email, pwd)
            if "Login successful!" in res:
                actual_user = res.split(":")[1]
                print(f"SUCCESS:AUTH:{actual_user}", flush=True)
            else:
                print(f"ERROR:AUTH:{res}", flush=True)
            sys.exit(0)

        elif cmd == "register" and len(sys.argv) >= 5:
            user = sys.argv[2]
            email = sys.argv[3]
            pwd = sys.argv[4]
            res = gesture_service.register_user(user, email, pwd)
            if "registered successfully!" in res:
                print(f"SUCCESS:AUTH:{user}", flush=True)
            else:
                print(f"ERROR:AUTH:{res}", flush=True)
            sys.exit(0)
            
        elif cmd == "run" and len(sys.argv) >= 3:
            # 🚀 Heavy Engine Startup (Full Vision Import)
            from providers.vision_provider import VisionProvider
            from providers.input_provider import InputProvider
            from providers.telemetry_provider import TelemetryProvider
            from domains.gestures.service.recognition_service import RecognitionService
            from domains.gestures.runtime.camera_runtime import CameraRuntime
            
            target_user = sys.argv[2]
            vision = VisionProvider()
            input_prov = InputProvider()
            telemetry = TelemetryProvider()
            recognition = RecognitionService()
            
            print(f"🌟 Starting Motion-Play Harness for user: {target_user}...")
            runtime = CameraRuntime(vision, recognition, input_prov, gesture_service, telemetry, target_user)
            try:
                runtime.run()
            except KeyboardInterrupt:
                print("\n🛑 Shutting down...")
            except Exception as e:
                print(f"❌ Error during runtime: {e}")
                sys.exit(1)
            sys.exit(0)

    # 🚀 Default Runtime (Legacy Fallback)
    from providers.vision_provider import VisionProvider
    from providers.input_provider import InputProvider
    from providers.telemetry_provider import TelemetryProvider
    from domains.gestures.service.recognition_service import RecognitionService
    from domains.gestures.runtime.camera_runtime import CameraRuntime
    from domains.gestures.service.gesture_service import GestureService
    from domains.gestures.repo.sqlite_gesture_repo import SqliteGestureRepo
    from providers.auth_provider import AuthProvider

    vision = VisionProvider()
    input_prov = InputProvider()
    telemetry = TelemetryProvider()
    recognition = RecognitionService()
    auth = AuthProvider()
    repo = SqliteGestureRepo("motion_play.db")
    gesture_service = GestureService(repo, auth)

    print("🌟 Starting DEFAULT Motion-Play Harness...")
    runtime = CameraRuntime(vision, recognition, input_prov, gesture_service, telemetry, "player1")
    
    try:
        runtime.run()
    except KeyboardInterrupt:
        print("\n🛑 Shutting down...")
    except Exception as e:
        print(f"❌ Error during runtime: {e}")
        sys.exit(1)

if __name__ == "__main__":
    main()
