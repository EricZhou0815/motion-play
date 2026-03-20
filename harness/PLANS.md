# PLANS.md — Execution Milestones (Lightweight)

This file is for **small, ephemeral plans** (< 1 day of agent work).
For complex, multi-day or cross-domain work, create a dedicated plan file in `docs/exec-plans/active/`.

## Current Goal
Harness the existing `gestures` domain by moving logic from `backend/app.py` into a structured `src/domains/gestures` layer stack.

**Instructions for the Autonomous Agent:**
Execute these steps progressively. Do not micro-manage the implementation—use your best judgment within the explicit boundaries bound by `DESIGN.md` and `GOLDEN_PRINCIPLES.md`. 
Update this file with `- [x]` when a milestone is completed, and actively keep the "Decision Log" up to date!

---

### Milestones

* [x] **Step 1: Scaffold the Environment & Harness**
  * Updated `PRODUCT_SENSE.md` with mission and scope. [2024-03-21]
  * Identified core domain: `gestures`.

* [ ] **Step 2: Scaffold Gestures Domain**
  * Created `src/domains/gestures/{types,config,repo}`. [2024-03-21]
  * Defined `GestureConfig` and `UserDto` in `types/`.
  * Created `GestureRepo` interface stub.


* [ ] **Step 3: Implement The Testing Harness (Red-Zone)**
  * Create `tests/domains/gestures/gesture_service_test.py`.
  * Define failing tests for gesture mapping and validation.

* [ ] **Step 4: Refactor Business Logic**
  * Move registration and gesture management from `app.py` to `GestureService`.
  * Ensure atomic operations per `GOLDEN_PRINCIPLES.md`.

* [ ] **Step 5: Verify & Close Loop**
  * Run `check_imports.py`.
  * Verify all tests pass.

---

### Decision Log
- **2024-03-21**: Project initialized. `PRODUCT_SENSE.md` was empty; derived mission from existing `backend/` and `frontend/` code. Identified Python/Mediapipe as the core engine.
- **2024-03-21**: Decided to use `src/domains/` as the root for the new architecture to separate refined domain logic from legacy entry points.

