# PRODUCT_SENSE.md — Product Context & Scope

> ⚠️ **AGENT: DO NOT PROCEED if this file contains `[REQUIRED]` placeholders.**
>
> This file is the primary defence against hallucinated scope. If the product context
> below is not filled in, you have no ground truth and will build the wrong thing.
> Surface this to the human and **stop** until it is complete.

---

## Mission Statement

**A motion-tracking desktop application that maps physical gestures to keyboard inputs, allowing users to control software and games through body movements.**

---

## Core Values (Priority Ordered)

1. **Latency < 50ms (Reliability)**: Gesture-to-key-input must feel instantaneous for gaming.
2. **Correctness (Accuracy)**: No "phantom" keypresses; gestures must be explicitly validated.
3. **Privacy**: Sensor data remains local; only hashed user data/configs touch the persistent DB.

---

## User Journeys (Critical Paths)

1. **Gesture Mapping**: User performs a physical gesture (e.g., Wave) → camera detects coordinates → system maps to "W" key → system triggers keypress in background.
2. **Profile Management**: User creates/edits a set of gesture-to-key mappings for a specific game/application.
3. **Real-time Monitoring**: User sees their current pose and the recognized gesture in real-time on the overlay.

---

## Critical Business Logic

- **Coordinate Recognition**: Gestures are defined as a set of relative start/end coordinates for body parts (e.g. `left_shoulder`, `left_elbow`). Recognition uses `mediapipe` skeletons.
- **Idempotent Triggering**: A single gesture must trigger a single key-down event unless it's a "hold" gesture.
- **User Limits**: Max 25 gestures per user profile to maintain performance.

---

## Edge Cases That Must Be Handled

| Situation                          | Required behaviour                                      |
|------------------------------------|---------------------------------------------------------|
| Poor lighting                      | System surfaces warning to user via UI overlay          |
| Fast motion (Blur)                 | System holds previous state for 50ms to prevent jitter  |
| Duplicate keybinds                 | Prevent saving if the same key is bound to two gestures |
| Background focus                   | Must trigger keypresses even when App is minimized      |
*   **Edge Cases:** Poor lighting, Fast motion, Duplicate keybinds, Background focus.
    *   **WoW Gaming Journey:** Immersive RPG control where leaning=steering, walking=forward, and arm-poses=combat rotations (1-6).
    *   **Low-latency requirement:** <50ms processing is non-negotiable for gaming responsiveness.

### Advanced Mechanics (High-Priority)
1.  **Leaning Interaction:** Horizontal offset between shoulder-center and hip-center.
2.  **Walking Oscillation:** High-frequency vertical Y-bounce of shoulders.
3.  **Step-Back Scale:** Decrease in landmark bounding-box size when moving away from sensors.

---

## Explicit Scope Constraints (What NOT to Build)

- ❌ No cloud-based video storage or processing (Local only)
- ❌ No multiplayer or shared gesture profiles
- ❌ No mobile-native (iOS/Android) implementations
- ❌ No payment gateway or subscriptions

---

## Approved Technology Decisions

| Concern              | Decision                         | Rationale                          |
|----------------------|----------------------------------|------------------------------------|
| Engine               | Python (mediapipe/opencv)        | Best libraries for pose estimation  |
| UI                   | Electron / React                 | Native desktop integration         |
| Database             | MongoDB                          | Flexibility for gesture schemas    |
| Auth                 | User/Pass (bcrypt)               | Basic local storage requirements   |

---

## Open Questions (Requiring Human Decision)

- [ ] *No open questions yet.*

