# GestureLink: Hand Gesture Based Computer Control

Control a computer with hand gestures and a camera, instead of only a mouse and keyboard.
Semester project, COMP-212L Programming for AI Lab.

## Install

You need Windows 10 or 11 and **Python 3.10, 3.11 or 3.12** (MediaPipe 0.10.21 does not support Python 3.13).
Open a terminal in this folder and run:

```
pip install -r requirements.txt
```

## Run the desktop application (Tkinter)

```
python main.py
```

After the first install you can also double-click `Start GestureLink.bat`. Loading takes a few seconds.

1. Choose a camera on the Dashboard. **Built-in Laptop Camera** is the default.
2. Choose **Mouse** or **Presentation** mode. You can change it at any time.
3. The camera turns on by itself and waits. Show **two open palms** to start (or press **Start control**), then use a gesture. The window shows the gesture and the last action.
4. Show **one open palm** to stop (pause). The camera stays on, and two open palms resume control.
   After a start, lower both hands first.
5. Press **Stop control** (or **Emergency stop**, on every page) to end recognition and turn the camera off.

| Page | What it shows |
| --- | --- |
| Dashboard | Live camera, current gesture, mode, camera and recent activity |
| Gesture Controls | All gestures of both modes. The one you are showing lights up |
| Event History | The records of `data/gestures.csv`, with search and filters |
| Settings | Camera numbers, steadiness, cooldown, cursor smoothing and scroll amount |
| About | A short description of the project |
| Statistics | Matplotlib graphs of gesture usage and mode usage |

The window can be minimized, maximized and resized. In a narrow window the menu shows only icons.
**Compact view** is a small window that stays on top of other programs, for example during a presentation.
The line above the gesture name fills up while you hold a gesture. The action happens when it is full.

## Run the statistics webpage (Django)

Open a second terminal in this folder and run:

```
python web/manage.py runserver
```

Then open http://127.0.0.1:8000 in a browser. The page reads `data/gestures.csv`, so refresh it to see new records.
It is empty until you have used some gestures. Press Ctrl + C in the terminal to stop it.
Django may print a message about "unapplied migrations"; this project has no database, so ignore it.

## Gestures

| Mouse Mode | Action |
| --- | --- |
| Index finger only | Move the cursor |
| Thumb and index finger touching (Pinch) | Left click |
| Three fingers (index, middle, ring) | Scroll up |
| Four fingers, thumb folded | Scroll down |
| Both hands thumbs up | Confirm / OK (Enter) |

| Presentation Mode | Action |
| --- | --- |
| Thumb pointing right, other fingers folded | Next slide |
| Thumb pointing left, other fingers folded | Previous slide |
| One hand thumbs up | Start the slideshow (F5) |
| Closed fist | End the slideshow (Esc) |

- Each action happens **once** each time you show the gesture. To repeat it, change or lower your hand for half a second. Only the cursor moves all the time.
- Hold the fist for one second and thumbs up for almost one second. They are slower on purpose, because the hand passes through these shapes when you turn your thumb.
- Right and left are the directions **you** point to. The picture works like a mirror.
- Thumbs down and two fingers do nothing. Open palms only control the start and pause, in both modes: two open palms start or resume, one open palm stops (pauses).
- For slides: open the presentation in PowerPoint and click on it once, so that PowerPoint receives the keys.
- Moving the real mouse into a screen corner also stops GestureLink the next time a gesture acts (PyAutoGUI fail-safe).

## Cameras

If **External Webcam** is selected but not connected, or it is unplugged, GestureLink continues with the built-in camera.
The distance at which hands are recognized depends on the camera, its position and the light.

Windows gives each camera a number, normally 0 for the laptop camera and 1 for a webcam. If the wrong camera opens, change the camera numbers on the **Settings** page.

## Settings (`data/settings.json`)

The Settings page changes these values for you. Changes work at once, also while control is active.

| Name | Meaning |
| --- | --- |
| `mode`, `camera` | Your last choices in the window |
| `builtin_camera`, `external_camera` | Camera numbers |
| `hold_frames` | Frames a gesture must stay the same |
| `cooldown` | Seconds a gesture must be gone before it works again |
| `smoothing` | Larger = steadier but slower cursor |
| `scroll_amount` | Size of one scroll step (120 = one wheel notch on Windows; use about 5 on Linux) |

A missing or damaged file is replaced by the default values.

## Where each part of the proposal is

| Proposal | Where in the code |
| --- | --- |
| **Feature 1**: camera (OpenCV) | `camera.py`: `Camera` |
| Hand points (MediaPipe) | `hand_detector.py`: `HandDetector` |
| Loop that reads frames | `app_window.py`: `update_frame()`, `process_frame()` |
| Finger positions (NumPy) | `gesture_recognizer.py`: `distance()`, `fingers_up()` |
| **Feature 2**: if-else rules | `gesture_recognizer.py`: `recognize()`, `thumb_direction()` |
| Start and pause with open palms | `palm_switch.py`: `PalmSwitch`, `gesture_recognizer.py`: `is_open_palm()` |
| Dictionary from gesture to action | `controller.py`: `self.actions`, `decide()` |
| **Feature 3**: abstract base class | `controller.py`: `Controller(ABC)`, `perform()` |
| Inheritance and polymorphism | `MouseController`, `PresentationController` |
| Move, click, scroll and keys (PyAutoGUI) | `controller.py`: `move_pointer()`, `perform()` |
| **Feature 4**: CSV and JSON files | `data_storage.py`, `data/` |
| Tuples | Hand points `(x, y)` in `hand_detector.py`, `save_record()` |
| Sets | `used_gestures` in `app_window.py`, `unique` in `analysis.py` |
| Try-except | `camera.py`, `app_window.py`, `data_storage.py`, `analysis.py` |
| **Feature 5**: Pandas and NumPy | `analysis.py`: `clean_data()`, `get_statistics()` |
| Matplotlib graphs | `analysis.py`: `make_graph()` |
| **Feature 6**: Tkinter window | `app_window.py` (started by `main.py`), `pages.py`, `theme.py` |
| Splash screen while the libraries load | `splash.py`: `Splash` |
| Inheritance and polymorphism in the window | `pages.py`: `Page` and its six child classes |
| Django statistics page | `web/` |

## How the parts connect

```
main.py > splash.py > app_window.py (Tkinter) > pages.py > theme.py
              |
camera.py > hand_detector.py > gesture_recognizer.py > controller.py > PyAutoGUI
              |
      data_storage.py > data/gestures.csv > analysis.py > web/ (Django)
```

## Tests

`python tests.py` checks the gesture rules, both modes, the camera errors, the files and the statistics.
It uses a pretend mouse and keyboard, so nothing on your computer is controlled.
