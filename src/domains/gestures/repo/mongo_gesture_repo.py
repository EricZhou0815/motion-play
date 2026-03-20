from pymongo import MongoClient
from typing import Optional
from domains.gestures.types.gesture_types import UserDto, GestureConfig
from domains.gestures.repo.gesture_repo import GestureRepo
from domains.gestures.config.gestures_config import config

class MongoGestureRepo(GestureRepo):
    def __init__(self, mongo_uri: str, db_name: str):
        self.client = MongoClient(mongo_uri)
        self.db = self.client[db_name]
        self.users = self.db['users']

    def get_user(self, username: str) -> Optional[UserDto]:
        user_doc = self.users.find_one({"username": username})
        if not user_doc:
            return None
        # Boundary validation via Pydantic
        return UserDto(**user_doc)

    def upsert_user(self, user: UserDto) -> None:
        self.users.update_one(
            {"username": user.username},
            {"$set": user.model_dump()},
            upsert=True
        )

    def add_gesture_to_user(self, username: str, gesture: GestureConfig) -> None:
        # Atomic push per B1 Golden Principle
        self.users.update_one(
            {"username": username},
            {"$push": {"gestures": gesture.model_dump()}}
        )

    def delete_gesture_from_user(self, username: str, gesture_id: int) -> None:
        # Atomic pull
        self.users.update_one(
            {"username": username},
            {"$pull": {"gestures": {"gesture_id": gesture_id}}}
        )

    def update_gesture_in_user(self, username: str, gesture_id: int, update_fields: dict) -> None:
        """Atomically update a nested gesture by prefixing fields with gestures.$."""
        prefixed_updates = {f"gestures.$.{k}": v for k, v in update_fields.items()}
        self.users.update_one(
            {"username": username, "gestures.gesture_id": gesture_id},
            {"$set": prefixed_updates}
        )

