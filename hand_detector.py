import cv2
import mediapipe as mp


class HandDetector:
    """Finds the 21 hand points using MediaPipe."""

    def __init__(self):
        self.mp_hands = mp.solutions.hands
        self.drawer = mp.solutions.drawing_utils

        # Detect up to two hands
        self.hands = self.mp_hands.Hands(max_num_hands=2,
                                         min_detection_confidence=0.5,
                                         min_tracking_confidence=0.5)

    def find_hands(self, frame):
        """Return {"Left": points, "Right": points}. None means not detected."""
        rgb = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
        results = self.hands.process(rgb)
        hands = {"Left": None, "Right": None}

        if results.multi_hand_landmarks is None:
            return hands

        height, width, channels = frame.shape
        found = []

        for i in range(len(results.multi_hand_landmarks)):
            hand = results.multi_hand_landmarks[i]
            info = results.multi_handedness[i].classification[0]
            self.drawer.draw_landmarks(frame, hand, self.mp_hands.HAND_CONNECTIONS)

            points = []
            for landmark in hand.landmark:
                points.append((int(landmark.x * width), int(landmark.y * height)))

            found.append((info.label, points))
            cv2.putText(frame, info.label + " hand", points[0], cv2.FONT_HERSHEY_SIMPLEX,
                        0.7, (0, 255, 255), 2)

        # If both got the same label, use their positions on the screen
        if len(found) == 2 and found[0][0] == found[1][0]:
            first, second = found[0][1], found[1][1]
            if first[0][0] > second[0][0]:
                first, second = second, first
            found = [("Left", first), ("Right", second)]

        for side, points in found:
            hands[side] = points

        return hands

    def close(self):
        self.hands.close()
