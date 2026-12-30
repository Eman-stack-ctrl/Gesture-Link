import csv
import json
import os
from datetime import datetime

# Folder where our data files are kept
DATA_FOLDER = os.path.join(os.path.dirname(os.path.abspath(__file__)), "data")
CSV_FILE = os.path.join(DATA_FOLDER, "gestures.csv")
SETTINGS_FILE = os.path.join(DATA_FOLDER, "settings.json")
COLUMNS = ["time", "gesture", "mode", "action", "x", "y"]

DEFAULTS = {
    "mode": "Mouse",             # "Mouse" or "Presentation"
    "camera": "Built-in",        # "Built-in" or "External"
    "builtin_camera": 0,         # OpenCV number of the laptop camera
    "external_camera": 1,        # OpenCV number of the USB webcam
    "hold_frames": 3,            # frames a gesture must stay the same
    "cooldown": 0.5,             # seconds a gesture must be gone before it works again
    "smoothing": 3,              # larger = steadier but slower cursor
    "scroll_amount": 480,        # one scroll step (120 = one wheel notch on Windows)
}


def is_valid(name, value):
    """Check one value from settings.json."""
    if name == "mode":
        return value in ("Mouse", "Presentation")
    if name == "camera":
        return value in ("Built-in", "External")
    # The rest are numbers. In Python, True and False also count as numbers.
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        return False
    if name in ("builtin_camera", "external_camera"):
        return isinstance(value, int) and value >= 0
    if name == "scroll_amount":
        return isinstance(value, int) and value > 0
    if name == "cooldown":
        return 0 <= value <= 10
    return 1 <= value <= 30


def load_settings():
    """Read settings from JSON. Use defaults if there is a problem."""
    settings = dict(DEFAULTS)

    try:
        with open(SETTINGS_FILE, "r", encoding="utf-8") as file:
            saved = json.load(file)
        for name in DEFAULTS:
            if name in saved and is_valid(name, saved[name]):
                settings[name] = saved[name]
    except FileNotFoundError:
        save_settings(settings)
    except (ValueError, TypeError, OSError):
        print("settings.json cannot be read, using default settings")

    return settings


def save_settings(settings):
    try:
        os.makedirs(DATA_FOLDER, exist_ok=True)
        with open(SETTINGS_FILE, "w", encoding="utf-8") as file:
            json.dump(settings, file, indent=4)
    except OSError:
        print("Could not save settings.json")


def save_record(gesture, mode, action, point):
    """Add one gesture record to the CSV file. Returns False if it failed."""
    try:
        os.makedirs(DATA_FOLDER, exist_ok=True)
        new_file = not os.path.exists(CSV_FILE) or os.path.getsize(CSV_FILE) == 0

        with open(CSV_FILE, "a", newline="", encoding="utf-8") as file:
            writer = csv.writer(file)

            # Write the headings once
            if new_file:
                writer.writerow(COLUMNS)

            # Milliseconds are kept, so two real records are never identical
            time = datetime.now().isoformat(sep=" ", timespec="milliseconds")
            x, y = point
            writer.writerow([time, gesture, mode, action, x, y])
        return True
    except OSError:
        # For example, the file is open in Excel
        return False
