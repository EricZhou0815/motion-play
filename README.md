# 🎮 Motion Play: Immersive AI Gesture Controller

Motion Play is a cutting-edge **Human-Interface Engine** that transforms your body's physical movements into real-time PC inputs. Using Computer Vision (MediaPipe) and a high-performance Python-to-Electron bridge, it allows you to play games, navigate your PC, and trigger custom automation entirely through gestures.

![Motion Play Screenshot](https://images.unsplash.com/photo-1614850523296-e8c0a0c4f8b1?auto=format&fit=crop&q=80&w=1200)

---

## ✨ Key Features

*   **⚡ Full-Body Recognition**: Integrated **MediaPipe V2** for sub-millisecond skeletal tracking.
*   **🥋 Built-in Combat Moves**:
    *   **Jump** → `Space`
    *   **Lean Left/Right** → `A` / `D` (Steering)
    *   **Walking in Place** → `W` (Forward movement)
    *   **Arm Raised (L/R)** → Trigger keys `1` & `2`
    *   **Step Back** → `S` (Reverse)
*   **📸 Dynamic Capture**: Record and save your own unique poses to the local SQLite database.
*   **🎹 Intelligent Input Toggle**:
    *   **Real Keyboard**: The engine acts as a physical HID device, sending keystrokes to your OS.
    *   **Display Mode (Safe)**: Visual feedback only in the UI—see what *would* have been pressed without affecting your PC.
*   **🌀 Interactive HUD**: Premium Electron-based interface with live skeletal overlays and input "Echo" feedback.
*   **🛑 Graceful Lifecycle**: Integrated Power control that safely brings down both the UI and the Camera hardware.

---

## 🛠 Tech Stack

*   **Backend**: Python 3.11+, MediaPipe, OpenCV, SQLite, Pydantic.
*   **Frontend**: Electron, React 18, Vite, Lucide Icons.
*   **Engineering**: Harness Standard Architecture (Layered Domain Design).

---

## 🚀 Getting Started

### 1. Prerequisites
Ensure you have **Python 3.11+** and **Node.js** installed.

### 2. Python Engine Setup
Install the core vision and input dependencies:
```bash
pip install -r requirements.txt
```

### 3. UI Setup
Install the Node dependencies for the Electron interface:
```bash
cd ui
npm install
```

### 4. Run the Application
Start the full development environment (Vite + Electron + Python Sidecar):
```bash
cd ui
npm run electron:dev
```

---

## 🕹 Usage Guide

1.  **Calibration**: 
    When the engine starts, stand in view of the camera. Click **RE-CALIBRATE** to set your baseline height and skeletal proportions. This is critical for accurate jump and walking detection.
2.  **Safety First (Input Toggle)**:
    Use the **Real Keyboard** toggle in the sidebar. When first testing gestures, keep this **OFF** to avoid accidental keystrokes in other applications.
3.  **Input Echo**:
    When a gesture is detected, a high-visibility holographic "Echo" of the key will appear in the center of the viewport.

---

## 🛡 Engineering Standard (The Harness)

This project is built using the **Harness Engineering** principles, making it highly optimized for AI-assisted development and architectural integrity.

*   **Layered Design**: `Types → Config → Repo → Service → Runtime → UI`.
*   **Architectural Linter**: 
    ```bash
    python3 scripts/lint/check_imports.py --root .
    ```
*   **Test Suite**: Verify recognition logic and repository CRUD operations:
    ```bash
    PYTHONPATH=src pytest tests/
    ```
*   **Context Maps**: Read `harness/AGENTS.md` to understand the codebase structure.

---

## 📄 License
MIT © Eric Zhou
