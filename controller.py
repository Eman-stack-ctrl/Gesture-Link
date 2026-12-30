from abc import ABC, abstractmethod

import numpy as np
import pyautogui

# No extra delay after each PyAutoGUI command
pyautogui.PAUSE = 0
# Moving the real mouse into a screen corner is an emergency stop
pyautogui.FAILSAFE = True


class Controller(ABC):
    """Rule-based agent and base class for all modes.

    It waits until a gesture is stable, looks up its action in a dictionary
    and then calls perform(). Each mode has its own dictionary and perform().
    """

    def __init__(self, settings):
        self.settings = settings
        self.gesture = "No Gesture"
        self.since = 0
        self.frames = 0
        # When did we last see a gesture that already did its action?
        self.last_seen = {}
        # Each child class fills these dictionaries
        self.actions = {}
        self.hold = {}

    def decide(self, gesture):
        """Look up the action. Gestures of the other mode give "none"."""
        return self.actions.get(gesture, "none")

    def choose(self, left, right, combined):
        """Pick the one gesture that controls the computer, and its hand."""
        if combined != "None":
            # Both hands together never count as a one-hand gesture
            if combined in self.actions:
                return combined, "Right"
            return "No Gesture", "Right"

        # Right hand first, then left hand
        for side, gesture in [("Right", right), ("Left", left)]:
            if gesture in self.actions:
                return gesture, side
        return "No Gesture", "Right"

    def update(self, left, right, combined, hands, frame_size, now):
        """Handle one frame. Returns the action to record, or "none"."""
        gesture, side = self.choose(left, right, combined)

        # Stability: count how long the gesture stays the same
        if gesture != self.gesture:
            self.gesture = gesture
            self.since = now
            self.frames = 0
        self.frames += 1

        action = self.decide(gesture)
        if action == "none":
            return "none"

        # Was this gesture already used, and never really taken away?
        still_held = now - self.last_seen.get(gesture, -100) < self.settings["cooldown"]
        stable = (self.frames >= self.settings["hold_frames"]
                  and now - self.since >= self.hold[gesture])

        if action == "move":
            # Only the cursor keeps working while the gesture is held
            if stable:
                self.last_seen[gesture] = now
                self.perform(action, hands[side], frame_size)
        elif still_held:
            self.last_seen[gesture] = now
        elif stable:
            self.last_seen[gesture] = now
            self.perform(action, hands[side], frame_size)

        # Report it once per hold, not on every frame
        if stable and not still_held:
            return action
        return "none"

    @abstractmethod
    def perform(self, action, points, frame_size):
        """Each mode must write its own version."""


class MouseController(Controller):
    """Mouse Mode."""

    def __init__(self, settings):
        super().__init__(settings)
        self.screen_width, self.screen_height = pyautogui.size()
        self.actions = {"Index Finger": "move",
                        "Pinch": "left click",
                        "Three Fingers": "scroll up",
                        "Four Fingers": "scroll down",
                        "Double Thumbs Up": "confirm"}
        # How many seconds each gesture must be steady
        self.hold = {"Index Finger": 0.15, "Pinch": 0.15, "Three Fingers": 0.35,
                     "Four Fingers": 0.35, "Double Thumbs Up": 0.6}

    def perform(self, action, points, frame_size):
        if action == "move":
            self.move_pointer(points, frame_size)
        elif action == "left click":
            pyautogui.click()
        elif action == "scroll up":
            pyautogui.scroll(self.settings["scroll_amount"])
        elif action == "scroll down":
            pyautogui.scroll(-self.settings["scroll_amount"])
        elif action == "confirm":
            pyautogui.press("enter")

    def move_pointer(self, points, frame_size):
        """Move the mouse to match the index fingertip."""
        # The hand can disappear or change shape while its label is still
        # smoothed. Then points is None and the cursor stays where it is.
        if points is None:
            return
        x, y = points[8]
        width, height = frame_size

        # The middle part of the picture covers the whole screen
        screen_x = np.interp(x, [width * 0.2, width * 0.8], [10, self.screen_width - 10])
        screen_y = np.interp(y, [height * 0.2, height * 0.8], [10, self.screen_height - 10])

        # Move only part of the way each time, to reduce shaking
        old_x, old_y = pyautogui.position()
        new_x = old_x + (screen_x - old_x) / self.settings["smoothing"]
        new_y = old_y + (screen_y - old_y) / self.settings["smoothing"]
        pyautogui.moveTo(round(float(new_x)), round(float(new_y)))


class PresentationController(Controller):
    """Presentation Mode."""

    def __init__(self, settings):
        super().__init__(settings)
        self.actions = {"Thumb Right": "next slide",
                        "Thumb Left": "previous slide",
                        "Thumbs Up": "start slideshow",
                        "Fist": "end slideshow"}
        # Thumbs Up and Fist are longer, because the hand passes through
        # these shapes on its way to or from a sideways thumb
        self.hold = {"Thumb Right": 0.35, "Thumb Left": 0.35, "Thumbs Up": 0.8, "Fist": 1.0}

    def perform(self, action, points, frame_size):
        if action == "next slide":
            pyautogui.press("right")
        elif action == "previous slide":
            pyautogui.press("left")
        elif action == "start slideshow":
            pyautogui.press("f5")
        elif action == "end slideshow":
            pyautogui.press("esc")
