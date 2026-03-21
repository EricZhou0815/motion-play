import math
from typing import Dict
from domains.gestures.types.gesture_types import Coordinate

def calculate_distance(p1: Coordinate, p2: Coordinate) -> float:
    """Euclidean distance between two landmarks."""
    return math.sqrt((p1.x - p2.x)**2 + (p1.y - p2.y)**2)

def calculate_angle(a: Coordinate, b: Coordinate, c: Coordinate) -> float:
    """Angle at vertex B formed by line segments AB and BC."""
    ang = math.degrees(
        math.atan2(c.y-b.y, c.x-b.x) - math.atan2(a.y-b.y, a.x-b.x)
    )
    return ang + 360 if ang < 0 else ang

def calculate_relative_positions(landmarks: Dict[str, Coordinate], reference: Coordinate) -> Dict[str, Coordinate]:
    """Normalize body part positions relative to a reference (e.g. hip)."""
    return {
        name: Coordinate(x=c.x - reference.x, y=c.y - reference.y)
        for name, c in landmarks.items()
    }

def normalize_pose(landmarks: Dict[str, Coordinate]) -> Dict[str, Coordinate]:
    """
    Normalizes landmarks for scale-invariant and translation-invariant comparison.
    - Translation: Mid-shoulder is (0, 0).
    - Scale: Shoulder width is 1.0.
    """
    l_sh = landmarks.get("LEFT_SHOULDER")
    r_sh = landmarks.get("RIGHT_SHOULDER")

    if not l_sh or not r_sh:
        return landmarks # Fallback if shoulders missing
    
    # 1. Calculate Scale (Shoulder width)
    scale = calculate_distance(l_sh, r_sh)
    if scale <= 0: scale = 1.0 # Avoid div-by-zero

    # 2. Calculate Translation (Mid-shoulder)
    center_x = (l_sh.x + r_sh.x) / 2
    center_y = (l_sh.y + r_sh.y) / 2

    # 3. Apply transformation
    normalized = {}
    for name, coord in landmarks.items():
        normalized[name] = Coordinate(
            x=(coord.x - center_x) / scale,
            y=(coord.y - center_y) / scale
        )
    
    return normalized

def pose_to_vector(landmarks: Dict[str, Coordinate], parts: List[str] = None) -> List[float]:
    """
    Converts a normalized dictionary of landmarks into a flat vector.
    Used for high-speed O(1) similarity calculations.
    """
    if parts is None:
        parts = ["LEFT_SHOULDER", "RIGHT_SHOULDER", "LEFT_ELBOW", "RIGHT_ELBOW", 
                 "LEFT_WRIST", "RIGHT_WRIST", "LEFT_HIP", "RIGHT_HIP"]
    
    # Ensure landmarks are normalized before vectorizing
    norm = normalize_pose(landmarks)
    
    vector = []
    for part in parts:
        coord = norm.get(part)
        if coord:
            vector.extend([coord.x, coord.y])
        else:
            vector.extend([0.0, 0.0]) # Or some neutral value
    return vector

def calculate_mean_signature(vectors: List[List[float]]) -> List[float]:
    """Calculates the mathematical centroid (average) of multiple signature vectors."""
    if not vectors:
        return []
    
    num_vectors = len(vectors)
    vector_len = len(vectors[0])
    
    mean_vec = [0.0] * vector_len
    for vec in vectors:
        for i in range(vector_len):
            mean_vec[i] += vec[i]
            
    return [val / num_vectors for val in mean_vec]

def calculate_vector_distance(v1: List[float], v2: List[float]) -> float:
    """Euclidean distance between two flat signature vectors."""
    return math.sqrt(sum((a - b) ** 2 for a, b in zip(v1, v2)))
