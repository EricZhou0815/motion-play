from typing import List, Optional
from domains.gestures.types.gesture_types import UserDto, GestureConfig
from domains.gestures.repo.gesture_repo import GestureRepo
from domains.gestures.config.gestures_config import config
from providers.auth_provider import AuthProvider

class GestureService:
    def __init__(self, repo: GestureRepo, auth: AuthProvider):
        self.repo = repo
        self.auth = auth
    
    def register_user(self, username: str, email: str, password_raw: str) -> str:
        """Logic for user registration."""
        if self.repo.get_user(username):
            return "Username already exists. Please choose another."
        
        if hasattr(self.repo, 'get_user_by_email') and self.repo.get_user_by_email(email):
            return "Email already registered. Please login."

        user = UserDto(
            username=username,
            email=email,
            password_hash=self.auth.hash_password(password_raw),
            gestures=[]
        )
        self.repo.upsert_user(user)
        return "User registered successfully!"

    def login_user(self, username_or_email: str, password_raw: str) -> str:
        """Logs in a user by verifying the username/email and password."""
        # Check username first
        user = self.repo.get_user(username_or_email)
        
        # Then check email if username didn't match
        if not user and hasattr(self.repo, 'get_user_by_email'):
            user = self.repo.get_user_by_email(username_or_email)

        if not user:
            return "User does not exist."

        if not self.auth.check_password(password_raw, user.password_hash):
            return "Incorrect password."
        
        return f"Login successful!:{user.username}"
    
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

    def get_gesture(self, username: str, gesture_id: int) -> Optional[GestureConfig]:
        user = self.repo.get_user(username)
        if not user:
            return None
        return next((g for g in user.gestures if g.gesture_id == gesture_id), None)

    def list_all_gestures(self, username: str) -> List[GestureConfig]:
        user = self.repo.get_user(username)
        return user.gestures if user else []

    def update_gesture(self, username: str, gesture_id: int, update_fields: dict) -> str:
        # Atomic update logic moved to Repo
        self.repo.update_gesture_in_user(username, gesture_id, update_fields)
        return f"Gesture {gesture_id} updated."

    def delete_gesture(self, username: str, gesture_id: int) -> str:
        self.repo.delete_gesture_from_user(username, gesture_id)
        return f"Gesture {gesture_id} deleted."

