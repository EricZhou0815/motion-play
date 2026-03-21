from datetime import datetime
from typing import Dict, List, Optional, Any
from pydantic import BaseModel, Field

class Coordinate(BaseModel):
    x: float
    y: float

class GestureConfig(BaseModel):
    gesture_id: int
    gesture_name: str
    keyboard_input: str
    description: Optional[str] = None
    start_position: Optional[Dict[str, Coordinate]] = None
    end_position: Optional[Dict[str, Coordinate]] = None
    landmarks: Optional[Dict[str, Coordinate]] = None
    reference_signature: Optional[List[float]] = None
    confidence_threshold: float = 0.8 # Baseline from calibration
    sensitivity: float = 0.5 # User-configurable multiplier (0.0 to 1.0)
    rules: Optional[Dict[str, Any]] = None # e.g. {"require_arm_raised": True, "min_angle": 120}
    created_at: datetime = Field(default_factory=datetime.utcnow)
    updated_at: datetime = Field(default_factory=datetime.utcnow)

class UserDto(BaseModel):
    username: str
    email: Optional[str] = None
    password_hash: bytes
    created_at: datetime = Field(default_factory=datetime.utcnow)
    gestures: List[GestureConfig] = []
