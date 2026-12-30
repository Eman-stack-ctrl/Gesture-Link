import numpy as np


class GestureRecognizer:
    """Decides the gesture using simple if-else rules.

    Every point is a tuple (x, y). In a picture, y is smaller higher up.
    Point numbers: 0 wrist, 4 thumb tip, 8 index tip, 12 middle tip,
    16 ring tip, 20 little tip.
    """

    def __init__(self):
        self.reset()

    def distance(self, point1, point2):
        # Distance between two points
        return np.linalg.norm(np.array(point1) - np.array(point2))

    def thumb_up(self, points, palm):
        """1 means open, 0 means folded, None means not clear."""
        # An open tip (4) is away from the index base (5) and little base (17)
        away = self.distance(points[4], points[5])
        outward = self.distance(points[4], points[17]) > self.distance(points[3], points[17])

        if outward and away > palm * 0.55:
            return 1
        elif not outward or away < palm * 0.45:
            return 0
        else:
            return None

    def fingers_up(self, points):
        """Return [index, middle, ring, little], with 1, 0 or None like the thumb."""
        fingers = []

        # Compare the distance of the tip and the middle joint from the wrist (0)
        for tip, joint in [(8, 6), (12, 10), (16, 14), (20, 18)]:
            ratio = self.distance(points[tip], points[0]) / max(self.distance(points[joint], points[0]), 1)
            if ratio > 1.15:
                fingers.append(1)
            elif ratio < 1.0:
                fingers.append(0)
            else:
                fingers.append(None)

        return fingers

    def is_pinch(self, points, palm, fingers):
        """True when the thumb tip touches the index tip."""
        touching = self.distance(points[4], points[8]) < palm * 0.35
        # In a closed fist these two tips are also close. A pinch is different:
        # the index tip is away from the palm, or another finger is raised.
        index_out = self.distance(points[8], points[0]) > self.distance(points[5], points[0])
        other_raised = 1 in fingers[1:]
        return bool(touching and (index_out or other_raised))

    def thumb_direction(self, points):
        """All other fingers are folded. Where does the thumb point?"""
        # From the thumb base (2) to the thumb tip (4)
        x = points[4][0] - points[2][0]
        y = points[4][1] - points[2][1]

        # A slanted thumb is not clear, so it is no gesture
        if abs(x) > abs(y) * 1.5:
            if x > 0:
                return "Thumb Right"
            else:
                return "Thumb Left"
        elif abs(y) > abs(x) * 1.5 and y < 0:
            return "Thumbs Up"
        else:
            return "No Gesture"

    def recognize(self, points):
        """Return the gesture of ONE hand."""
        if points is None or len(points) == 0:
            return "Not Detected"

        # The palm length makes the rules work both near and far from the camera
        palm = max(self.distance(points[0], points[9]), 1)

        thumb = self.thumb_up(points, palm)
        fingers = self.fingers_up(points)

        if self.is_pinch(points, palm, fingers):
            return "Pinch"
        elif fingers == [0, 0, 0, 0]:
            if thumb == 1:
                return self.thumb_direction(points)
            elif thumb == 0:
                return "Fist"
        elif fingers == [1, 0, 0, 0]:
            # Almost a pinch: wait, so the cursor does not move just before a click
            if self.distance(points[4], points[8]) > palm * 0.5:
                return "Index Finger"
        elif fingers == [1, 1, 1, 0]:
            return "Three Fingers"
        elif fingers == [1, 1, 1, 1] and thumb == 0:
            return "Four Fingers"

        return "No Gesture"

    def is_open_palm(self, points):
        """True when all five fingers are open. Used only to start and pause."""
        if points is None or len(points) == 0:
            return False
        palm = max(self.distance(points[0], points[9]), 1)
        fingers = self.fingers_up(points)
        return (fingers == [1, 1, 1, 1] and self.thumb_up(points, palm) == 1
                and not self.is_pinch(points, palm, fingers))

    def combine(self, left, right):
        """Return "Double Thumbs Up" if both hands show it, else "None"."""
        if left == "Thumbs Up" and right == "Thumbs Up":
            return "Double Thumbs Up"
        return "None"

    def smooth(self, side, gesture):
        """Change the label only when 3 of the last 5 frames agree."""
        recent = self.recent[side]
        recent.append(gesture)
        del recent[:-5]
        if recent.count(gesture) >= 3:
            self.shown[side] = gesture
        return self.shown[side]

    def reset(self):
        self.recent = {"Left": [], "Right": []}
        self.shown = {"Left": "Not Detected", "Right": "Not Detected"}
