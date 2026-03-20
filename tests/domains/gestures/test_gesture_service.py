import pytest
from unittest.mock import MagicMock
from datetime import datetime
from domains.gestures.service.gesture_service import GestureService
from domains.gestures.types.gesture_types import UserDto, GestureConfig, Coordinate
from domains.gestures.config.gestures_config import config

@pytest.fixture
def mock_repo():
    return MagicMock()

@pytest.fixture
def mock_auth():
    return MagicMock()

@pytest.fixture
def gesture_service(mock_repo, mock_auth):
    return GestureService(repo=mock_repo, auth=mock_auth)


@pytest.fixture
def sample_gesture():
    return GestureConfig(
        gesture_id=1,
        gesture_name="Wave",
        keyboard_input="W",
        start_position={"left_hand": Coordinate(x=0.1, y=0.2)},
        end_position={"left_hand": Coordinate(x=0.3, y=0.4)},
        landmarks={"LEFT_WRIST": Coordinate(x=0.5, y=0.6)}
    )

def test_add_screenshot_gesture_success(gesture_service, mock_repo):
    # Setup
    username = "test_user"
    user = UserDto(username=username, password_hash=b"hash", gestures=[])
    mock_repo.get_user.return_value = user
    
    screenshot_gesture = GestureConfig(
        gesture_id=2,
        gesture_name="Snapshot",
        keyboard_input="S",
        landmarks={"NOSE": Coordinate(x=0.5, y=0.5)}
    )
    
    # Act
    result = gesture_service.add_gesture(username, screenshot_gesture)
    
    # Assert
    assert result == f"Gesture {screenshot_gesture.gesture_id} added."
    mock_repo.add_gesture_to_user.assert_called_once_with(username, screenshot_gesture)

def test_add_gesture_success(gesture_service, mock_repo, sample_gesture):
    # Setup
    username = "test_user"
    user = UserDto(username=username, password_hash=b"hash", gestures=[])
    mock_repo.get_user.return_value = user
    
    # Act
    result = gesture_service.add_gesture(username, sample_gesture)
    
    # Assert
    assert result == f"Gesture {sample_gesture.gesture_id} added."
    mock_repo.add_gesture_to_user.assert_called_once_with(username, sample_gesture)

def test_add_gesture_user_not_found(gesture_service, mock_repo, sample_gesture):
    # Setup
    username = "unknown_user"
    mock_repo.get_user.return_value = None
    
    # Act
    result = gesture_service.add_gesture(username, sample_gesture)
    
    # Assert
    assert f"User {username} not found" in result
    mock_repo.add_gesture_to_user.assert_not_called()

def test_add_gesture_limit_reached(gesture_service, mock_repo, sample_gesture):
    # Setup
    username = "test_user"
    # Fill gestures to the limit
    gestures = [sample_gesture.model_copy(update={"gesture_id": i}) for i in range(config.gesture_limit)]
    user = UserDto(username=username, password_hash=b"hash", gestures=gestures)
    mock_repo.get_user.return_value = user
    
    # Act
    new_gesture = sample_gesture.model_copy(update={"gesture_id": 999})
    result = gesture_service.add_gesture(username, new_gesture)
    
    # Assert
    assert f"limit of {config.gesture_limit} reached" in result
    mock_repo.add_gesture_to_user.assert_not_called()

def test_add_gesture_duplicate_id(gesture_service, mock_repo, sample_gesture):
    # Setup
    username = "test_user"
    user = UserDto(username=username, password_hash=b"hash", gestures=[sample_gesture])
    mock_repo.get_user.return_value = user
    
    # Act
    result = gesture_service.add_gesture(username, sample_gesture)
    
    # Assert
    assert f"Gesture {sample_gesture.gesture_id} already exists" in result
    mock_repo.add_gesture_to_user.assert_not_called()
