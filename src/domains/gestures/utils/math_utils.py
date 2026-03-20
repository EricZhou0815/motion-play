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
