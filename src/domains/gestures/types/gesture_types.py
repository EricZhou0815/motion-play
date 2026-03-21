from datetime import datetime
from typing import Dict, List, Optional
from pydantic import BaseModel, Field

class Coordinate(BaseModel):
    x: float
    y: float

class GestureConfig(BaseModel):
    gesture_id: int
    gesture_name: str
    keyboard_input: str
    start_position: Optional[Dict[str, Coordinate]] = None
    end_position: Optional[Dict[str, Coordinate]] = None
    landmarks: Optional[Dict[str, Coordinate]] = None
    created_at: datetime = Field(default_factory=datetime.utcnow)
    updated_at: datetime = Field(default_factory=datetime.utcnow)

class UserDto(BaseModel):
    username: str
    email: Optional[str] = None
    password_hash: bytes
    created_at: datetime = Field(default_factory=datetime.utcnow)
    gestures: List[GestureConfig] = []
