"""Run with: python tests.py   (PyAutoGUI is fake, nothing real is controlled)"""
import json
import os
import sys
import tempfile
import unittest
from unittest import mock

import numpy as np

fake = mock.MagicMock()
fake.size.return_value = (1920, 1080)
sys.modules["pyautogui"] = fake

import analysis
import camera
import data_storage
from controller import Controller, MouseController, PresentationController
from gesture_recognizer import GestureRecognizer
from palm_switch import PalmSwitch


def hand(fingers, thumb_tip=(300, 310)):
    """Make 21 pretend hand points. The normal thumb tip is folded."""
    points = [(300, 400)] * 21
    points[2] = (270, 350)
    points[3] = (260, 330)
    points[4] = thumb_tip
    points[5] = (270, 300)
    points[9] = (300, 290)
    points[17] = (360, 300)
    for i in range(4):
        points[6 + i * 4] = (270 + i * 30, 280)
        points[8 + i * 4] = (270 + i * 30, 180 if fingers[i] else 340)
    return points


def pinch(others):
    points = hand([1, others, others, others], (240, 270))
    points[8] = (245, 262)
    return points


def mirror(points):
    return [(600 - x, y) for x, y in points]


SAMPLES = {"Index Finger": hand([1, 0, 0, 0]),
           "Pinch": pinch(1),
           "Three Fingers": hand([1, 1, 1, 0]),
           "Four Fingers": hand([1, 1, 1, 1]),
           "Thumbs Up": hand([0, 0, 0, 0], (250, 200)),
           "Thumb Left": hand([0, 0, 0, 0], (150, 340)),
           "Thumb Right": mirror(hand([0, 0, 0, 0], (150, 340))),
           "Fist": hand([0, 0, 0, 0])}


class RecognizerTests(unittest.TestCase):
    def setUp(self):
        self.r = GestureRecognizer()

    def test_every_gesture(self):
        for name, points in SAMPLES.items():
            self.assertEqual(self.r.recognize(points), name)
        self.assertEqual(self.r.recognize(pinch(0)), "Pinch")
        self.assertEqual(self.r.recognize(None), "Not Detected")

    def test_other_shapes_are_no_gesture(self):
        shapes = {"thumbs down": hand([0, 0, 0, 0], (250, 480)),
                  "slanted thumb": hand([0, 0, 0, 0], (180, 260)),
                  "open palm": hand([1, 1, 1, 1], (190, 300)),
                  "two fingers": hand([1, 1, 0, 0])}
        for name, points in shapes.items():
            self.assertEqual(self.r.recognize(points), "No Gesture", name)

    def test_sideways_thumb_needs_folded_index_finger(self):
        for name in ("Thumb Left", "Thumb Right"):
            points = list(SAMPLES[name])
            points[8] = (points[8][0], 180)  # raise the index finger
            self.assertNotIn(self.r.recognize(points), ("Thumb Left", "Thumb Right"))

    def test_double_thumbs_up_needs_both_hands(self):
        self.assertEqual(self.r.combine("Thumbs Up", "Thumbs Up"), "Double Thumbs Up")
        self.assertEqual(self.r.combine("Thumbs Up", "Not Detected"), "None")

    def test_smoothing_ignores_one_wrong_frame(self):
        for i in range(3):
            self.r.smooth("Left", "Fist")
        self.assertEqual(self.r.smooth("Left", "Pinch"), "Fist")


class PalmSwitchTests(unittest.TestCase):
    def setUp(self):
        self.now = 100.0

    def show(self, switch, palms, seconds=1.5):
        """Show a number of open palms for some seconds. Returns the changes."""
        changes = []
        for i in range(round(seconds * 20)):
            self.now += 0.05
            change = switch.update(palms, self.now)
            if change != "none":
                changes.append(change)
        return changes

    def test_only_an_open_palm_counts(self):
        r = GestureRecognizer()
        self.assertTrue(r.is_open_palm(hand([1, 1, 1, 1], (190, 300))))
        self.assertFalse(r.is_open_palm(None))
        for name, points in SAMPLES.items():
            self.assertFalse(r.is_open_palm(points), name)

    def test_two_palms_start_and_one_palm_pauses(self):
        switch = PalmSwitch(False)
        self.assertEqual(self.show(switch, 1), [])
        self.assertEqual(self.show(switch, 2), ["start"])
        self.assertEqual(self.show(switch, 2), [])
        self.show(switch, 0)
        self.assertEqual(self.show(switch, 1), ["pause"])
        self.assertEqual(self.show(switch, 2), ["start"])

    def test_lowering_one_hand_after_the_start_does_not_pause(self):
        switch = PalmSwitch(False)
        self.assertEqual(self.show(switch, 2), ["start"])
        self.assertEqual(self.show(switch, 1, seconds=3), [])
        self.show(switch, 0)
        self.assertEqual(self.show(switch, 1), ["pause"])

    def test_short_palm_does_nothing(self):
        self.assertEqual(self.show(PalmSwitch(True), 1, seconds=0.5), [])
        self.assertEqual(self.show(PalmSwitch(False), 2, seconds=0.4), [])


class ControllerTests(unittest.TestCase):
    def setUp(self):
        fake.reset_mock()
        fake.position.return_value = (500, 500)
        self.now = 100.0

    def show(self, c, right, left="Not Detected", seconds=1.5):
        """Show the same gestures for some seconds. Returns the reported actions."""
        combined = GestureRecognizer().combine(left, right)
        points = [(300, 200)] * 21
        actions = []
        for i in range(round(seconds * 20)):
            self.now += 0.05
            action = c.update(left, right, combined, {"Left": points, "Right": points},
                              (640, 480), self.now)
            if action != "none":
                actions.append(action)
        return actions

    def make(self, kind):
        return kind(dict(data_storage.DEFAULTS))

    def keys(self):
        return [call.args[0] for call in fake.press.call_args_list]

    def test_controller_is_abstract(self):
        self.assertRaises(TypeError, Controller, {})

    def test_mouse_mode_actions(self):
        c = self.make(MouseController)
        self.assertEqual(self.show(c, "Index Finger"), ["move"])
        self.assertGreater(fake.moveTo.call_count, 10)  # moves on every frame
        self.assertEqual(self.show(c, "Pinch"), ["left click"])
        fake.click.assert_called_once_with()
        self.assertEqual(self.show(c, "Three Fingers"), ["scroll up"])
        self.assertEqual(self.show(c, "Four Fingers"), ["scroll down"])
        self.assertEqual([call.args[0] for call in fake.scroll.call_args_list], [480, -480])
        self.assertEqual(self.show(c, "Thumbs Up", "Thumbs Up"), ["confirm"])
        self.assertEqual(self.keys(), ["enter"])

    def test_presentation_mode_actions(self):
        c = self.make(PresentationController)
        for name in ("Thumbs Up", "Thumb Right", "Thumb Left", "Fist"):
            self.show(c, name)
        self.assertEqual(self.keys(), ["f5", "right", "left", "esc"])

    def test_modes_do_not_mix(self):
        mouse, slides = self.make(MouseController), self.make(PresentationController)
        for name in ("Thumb Right", "Thumb Left", "Thumbs Up", "Fist"):
            self.assertEqual(self.show(mouse, name), [])
        for name in ("Index Finger", "Pinch", "Three Fingers", "Four Fingers"):
            self.assertEqual(self.show(slides, name), [])
        self.assertEqual(self.show(slides, "Thumbs Up", "Thumbs Up"), [])
        for command in (fake.press, fake.click, fake.scroll, fake.moveTo):
            command.assert_not_called()

    def test_holding_does_not_repeat(self):
        self.assertEqual(self.show(self.make(MouseController), "Pinch", seconds=10), ["left click"])
        self.assertEqual(self.show(self.make(MouseController), "Three Fingers", seconds=10), ["scroll up"])
        self.assertEqual(self.show(self.make(PresentationController), "Thumb Right", seconds=10), ["next slide"])

    def test_short_flicker_does_not_click_twice(self):
        c = self.make(MouseController)
        self.show(c, "Pinch")
        self.show(c, "No Gesture", seconds=0.2)
        self.assertEqual(self.show(c, "Pinch"), [])
        self.show(c, "No Gesture", seconds=0.7)
        self.assertEqual(self.show(c, "Pinch"), ["left click"])

    def test_too_short_gesture_does_nothing(self):
        c = self.make(PresentationController)
        self.assertEqual(self.show(c, "Fist", seconds=0.6), [])
        self.assertEqual(self.show(c, "Thumbs Up", seconds=0.5), [])

    def test_left_hand_works_too(self):
        self.assertEqual(self.show(self.make(MouseController), "Not Detected", "Pinch"), ["left click"])


class CameraTests(unittest.TestCase):
    def test_missing_camera(self):
        with mock.patch("camera.cv2.VideoCapture") as video:
            video.return_value.isOpened.return_value = False
            self.assertRaises(camera.CameraError, camera.Camera, 5)
            video.return_value.release.assert_called_once()

    def test_picture_is_mirrored(self):
        picture = np.zeros((2, 4, 3), np.uint8)
        picture[:, 0] = 255  # white on the left
        with mock.patch("camera.cv2.VideoCapture") as video:
            video.return_value.read.return_value = (True, picture)
            frame = camera.Camera().read_frame()
        self.assertEqual((frame[0, 0, 0], frame[0, 3, 0]), (0, 255))


class FileTests(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.csv = os.path.join(folder.name, "gestures.csv")
        self.json = os.path.join(folder.name, "settings.json")
        for target, value in [("data_storage.DATA_FOLDER", folder.name), ("data_storage.CSV_FILE", self.csv),
                              ("data_storage.SETTINGS_FILE", self.json), ("analysis.CSV_FILE", self.csv),
                              ("analysis.GRAPH_FILE", os.path.join(folder.name, "graph.png"))]:
            patcher = mock.patch(target, value)
            patcher.start()
            self.addCleanup(patcher.stop)

    def test_settings(self):
        self.assertEqual(data_storage.load_settings(), data_storage.DEFAULTS)  # missing file
        settings = dict(data_storage.DEFAULTS, mode="Presentation", camera="External")
        data_storage.save_settings(settings)
        self.assertEqual(data_storage.load_settings(), settings)

    def test_damaged_settings(self):
        with mock.patch("builtins.print"):
            for text in ("{broken", "[1, 2]", "5", json.dumps({"mode": "Voice", "smoothing": 0, "camera": 3})):
                with open(self.json, "w") as file:
                    file.write(text)
                self.assertEqual(data_storage.load_settings(), data_storage.DEFAULTS)

    def test_statistics_from_saved_records(self):
        for x, gesture, action in [(1, "Pinch", "left click"), (2, "Pinch", "left click"), (3, "Index Finger", "move")]:
            self.assertTrue(data_storage.save_record(gesture, "Mouse", action, (x, 20)))
        with open(self.csv, "a") as file:
            file.write("not a time,Fist,Mouse,x,1,2\n2026-01-01 10:00:00,,Mouse,x,1,2\n1,2,3,4,5,6,7,8,9\n")
            file.write("2026-01-01 10:00:00, thumb right ,Presentation,next slide,1,2\n" * 2)
        result = analysis.get_statistics()
        self.assertEqual(result["total"], 4)
        self.assertEqual(result["unique"], ["Index Finger", "Pinch", "Thumb Right"])
        self.assertEqual(result["rows"][0], ("Pinch", 2, 50.0))
        self.assertEqual(result["modes"], {"Mouse": 3, "Presentation": 1})
        self.assertTrue(analysis.make_graph(result))
        self.assertGreater(os.path.getsize(analysis.GRAPH_FILE), 1000)

    def test_missing_and_empty_csv(self):
        self.assertEqual(analysis.get_statistics()["total"], 0)
        open(self.csv, "w").close()
        self.assertEqual(analysis.get_statistics()["total"], 0)
        self.assertFalse(analysis.make_graph(analysis.get_statistics()))

    def test_csv_that_cannot_be_written(self):
        with mock.patch("builtins.open", side_effect=PermissionError):
            self.assertFalse(data_storage.save_record("Pinch", "Mouse", "left click", (1, 2)))


if __name__ == "__main__":
    unittest.main()
