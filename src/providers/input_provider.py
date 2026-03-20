from pynput.keyboard import Controller, Key
import pyautogui

class InputProvider:
    def __init__(self):
        self.keyboard = Controller()

    def press_key(self, key_name: str):
        """Simulate a key press."""
        if hasattr(Key, key_name):
            self.keyboard.press(getattr(Key, key_name))
            self.keyboard.release(getattr(Key, key_name))
        else:
            self.keyboard.press(key_name)
            self.keyboard.release(key_name)

    def mouse_move(self, x: int, y: int):
        pyautogui.moveTo(x, y)
