from typing import List, Optional
from ..types.gesture_types import UserDto, GestureConfig
from ..repo.gesture_repo import GestureRepo
from ..config.gestures_config import config

class GestureService:
    def __init__(self, repo: GestureRepo):
        self.repo = repo
    
    def register_user(self, username: str, password_raw: str) -> str:
        """Logic for user registration."""
        # TODO: Move hashing logic here (per GOLDEN_PRINCIPLES.md, keep Service as logic owner)
        raise NotImplementedError()
    
    def add_gesture(self, username: str, gesture: GestureConfig) -> str:
        """Logic for adding a gesture with validation."""
        user = self.repo.get_user(username)
        if not user:
            return f"User {username} not found."
        
        if len(user.gestures) >= config.gesture_limit:
            return f"Gesture limit of {config.gesture_limit} reached."
        
        # ID check
        if any(g.gesture_id == gesture.gesture_id for g in user.gestures):
            return f"Gesture {gesture.gesture_id} already exists."
            
        self.repo.add_gesture_to_user(username, gesture)
        return f"Gesture {gesture.gesture_id} added."
