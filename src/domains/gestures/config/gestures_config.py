import os
from pydantic_settings import BaseSettings, SettingsConfigDict

class GesturesConfig(BaseSettings):
    model_config = SettingsConfigDict(env_file='.env', env_file_encoding='utf-8', extra='ignore')
    
    mongo_uri: str = "mongodb://localhost:27017" # Default local
    db_name: str = "gesture_app"
    gesture_limit: int = 25
    
    # Pose detection constants
    min_detection_confidence: float = 0.5
    min_tracking_confidence: float = 0.5
    
    # Movement thresholds (relative to base height)
    jump_movement_threshold_factor: float = 0.1
    walking_movement_threshold_factor: float = 0.04
    arm_raise_angle_threshold: float = 80.0



config = GesturesConfig()
