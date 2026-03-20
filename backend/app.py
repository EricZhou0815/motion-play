import os
import bcrypt
from pymongo import MongoClient
from datetime import datetime
from dotenv import load_dotenv

# Load environment variables
load_dotenv()
MONGO_URI = os.getenv("MONGO_URI")

# Initialize MongoDB Client
client = MongoClient(MONGO_URI)
db = client['gesture_app']
users_collection = db['users']

# Helper function to hash passwords
def hash_password(password):
    return bcrypt.hashpw(password.encode('utf-8'), bcrypt.gensalt())

# Helper function to verify passwords
def check_password(password, hashed):
    return bcrypt.checkpw(password.encode('utf-8'), hashed)

### User Management Functions

def register_user(username, password):
    """Registers a new user with a hashed password."""
    if users_collection.find_one({"username": username}):
        return "Username already exists. Please choose another."

    user = {
        "username": username,
        "password_hash": hash_password(password),
        "created_at": datetime.utcnow(),
        "gestures": []  # Initialize an empty list for storing gestures
    }
    users_collection.insert_one(user)
    return "User registered successfully!"

def login_user(username, password):
    """Logs in a user by verifying the username and password."""
    user = users_collection.find_one({"username": username})
    if not user:
        return "User does not exist."

    if not check_password(password, user["password_hash"]):
        return "Incorrect password."
    
    return "Login successful!"

### Gesture Management Functions

def add_gesture(username, gesture_id, gesture_name, keyboard_input, start_position, end_position):
    """Adds a new gesture configuration for the user."""
    user = users_collection.find_one({"username": username})
    if not user:
        return "User not found."

    # Check if the gesture ID already exists and if gesture limit is not exceeded
    if any(gesture["gesture_id"] == gesture_id for gesture in user["gestures"]):
        return f"Gesture {gesture_id} already exists for {username}."

    if len(user["gestures"]) >= 25:
        return "Gesture limit of 25 reached. Cannot add more gestures."

    # Create the gesture configuration
    gesture = {
        "gesture_id": gesture_id,
        "gesture_name": gesture_name,
        "keyboard_input": keyboard_input,
        "start_position": start_position,
        "end_position": end_position,
        "created_at": datetime.utcnow(),
        "updated_at": datetime.utcnow()
    }

    # Add the gesture to the user's gesture list
    users_collection.update_one(
        {"username": username},
        {"$push": {"gestures": gesture}}
    )
    return f"Gesture {gesture_id} added for {username}."

def get_gesture(username, gesture_id):
    """Retrieves a specific gesture for a user."""
    user = users_collection.find_one({"username": username})
    if not user:
        return "User not found."
    
    gesture = next((gesture for gesture in user["gestures"] if gesture["gesture_id"] == gesture_id), None)
    return gesture or f"Gesture {gesture_id} not found for user."

def list_all_gestures(username):
    """Lists all gestures for a specific user."""
    user = users_collection.find_one({"username": username}, {"gestures": 1, "_id": 0})
    if not user:
        return "User not found."

    return user["gestures"]

def update_gesture(username, gesture_id, keyboard_input=None, start_position=None, end_position=None):
    """Updates a specific gesture for a user."""
    user = users_collection.find_one({"username": username})
    if not user:
        return "User not found."

    gesture_index = next((i for i, gesture in enumerate(user["gestures"]) if gesture["gesture_id"] == gesture_id), None)
    if gesture_index is None:
        return f"Gesture {gesture_id} not found for user."

    # Build update fields
    update_fields = {}
    if keyboard_input:
        update_fields["gestures.$.keyboard_input"] = keyboard_input
    if start_position:
        update_fields["gestures.$.start_position"] = start_position
    if end_position:
        update_fields["gestures.$.end_position"] = end_position
    update_fields["gestures.$.updated_at"] = datetime.utcnow()

    # Update the gesture
    users_collection.update_one(
        {"username": username, "gestures.gesture_id": gesture_id},
        {"$set": update_fields}
    )
    return f"Gesture {gesture_id} updated for {username}."

def delete_gesture(username, gesture_id):
    """Deletes a specific gesture for a user."""
    user = users_collection.find_one({"username": username})
    if not user:
        return "User not found."
    
    # Delete gesture with the specified gesture_id
    users_collection.update_one(
        {"username": username},
        {"$pull": {"gestures": {"gesture_id": gesture_id}}}
    )
    return f"Gesture {gesture_id} deleted for {username}."

### Example Usage

# Register a new user
print(register_user("john_doe", "password123"))

# Login user
print(login_user("john_doe", "password123"))

# Add a new gesture
start_position = {"left_shoulder": {"x": 0.5, "y": 0.4}, "left_elbow": {"x": 0.6, "y": 0.5}}
end_position = {"left_shoulder": {"x": 0.5, "y": 0.4}, "left_elbow": {"x": 0.4, "y": 0.6}}
print(add_gesture("john_doe", 1, "Wave", "W", start_position, end_position))

# Get a specific gesture
print(get_gesture("john_doe", 1))

# List all gestures for a user
print(list_all_gestures("john_doe"))

# Update an existing gesture
print(update_gesture("john_doe", 1, keyboard_input="S"))

# Delete a gesture
print(delete_gesture("john_doe", 1))
