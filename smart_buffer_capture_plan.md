Implementation Plan: Smart Buffer Auto-Classification for Gesture Capture
This document outlines the architectural strategy for shifting the burden of gesture classification (e.g., "Is this a jump?" or "Is this a static pose?") from the user to the engine itself.

1. The Core Architecture: The Sliding Temporal Buffer
Instead of capturing a single snapshot when the user clicks "Record," the 
CameraRuntime
 will enter a RecordingState and capture a continuous window of frames.

Buffer Size: ~60-90 frames (2-3 seconds of data).
Data Structure: A chronological list of un-normalized PoseLandmarks along with their timestamps.
Goal: Provide enough temporal context for a new analysis module to determine what the user was doing.
2. The Auto-Classification Pipeline (BufferAnalyzer)
Once the recording window closes, the buffer is passed to a new service (e.g., BufferAnalysisService). This service runs three primary statistical checks:

Phase A: Torso Trajectory Analysis (The "Jump" Detector)
The system calculates the variance of the Mid-Shoulder Y-Coordinate over the 3-second buffer.

Condition: High variance + Parabolic shape (Y value decreases then increases).
Action: Automatically tags the gesture as a Jump.
Extraction Method: Discards the rest of the buffer. Finds the frame with the minimum Y value (The Apex) and sets that single frame as the Golden Signature. Automatically injects {"require_jump": True} into the GestureConfig.rules.
Phase B: Limb Variance Analysis (Static vs. Action)
If it is not a jump, the system checks the variance of the distal landmarks (wrists, ankles).

Condition: High variance (limbs are moving significantly).
Action: Tags the gesture as a Dynamic Action (e.g., a punch or swipe).
Extraction Method: Extracts the first frame of high variance as the start_position and the last frame as the end_position for sequence-based matching in the future.
Phase C: Stable Pose Extraction (The Default)
If both torso and limbs show low variance, the system classifies it as a static pose.

Method: Trims the first 20% and last 20% of the buffer (to remove the user stepping into/out of the pose) and calculates the Mathematical Mean of the remaining frames. This creates a clean, jitter-free Golden Signature.
3. Required Code Changes
A. New Service: GestureAnalyzer
This service will take a list of Dict[str, Coordinate] and output a fully formed 
GestureConfig
, completely auto-classified.

B. Update 
CameraRuntime
 State Machine
The runtime needs to transition from returning a single frame on CAPTURE to entering a non-blocking "recording" mode that collects frames over time.

User sends CMD: RECORD_START
Engine pushes frames to record_buffer.
User sends CMD: RECORD_STOP (or after 3 seconds).
Engine calls GestureAnalyzer.process(record_buffer) and returns the resulting 
GestureConfig
.
4. Development Phases
Phase 1: Implement the buffer collection in 
CameraRuntime
.
Phase 2: Build the GestureAnalyzer with just the Stable Pose Extraction (Averaging). This is an immediate upgrade over the single-frame snapshot.
Phase 3: Add the Torso Trajectory Analysis to auto-detect apex jumps.
Phase 4: Add the dynamic sequence extraction for complex actions.
