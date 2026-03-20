from typing import List, Optional
from domains.gestures.types.gesture_types import UserDto, GestureConfig

class GestureRepo:
    """Interface/base class for gesture persistence."""
    def get_user(self, username: str) -> Optional[UserDto]:
        raise NotImplementedError()
    
    def upsert_user(self, user: UserDto) -> None:
        raise NotImplementedError()
    
    def add_gesture_to_user(self, username: str, gesture: GestureConfig) -> None:
        raise NotImplementedError()
    
    def delete_gesture_from_user(self, username: str, gesture_id: int) -> None:
        raise NotImplementedError()
    
    def update_gesture_in_user(self, username: str, gesture_id: int, update_fields: dict) -> None:
        raise NotImplementedError()

