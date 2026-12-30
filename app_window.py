"""The Tkinter window. It also connects the camera, recognizer and controller.

The look is in theme.py and the pages are in pages.py.
"""
import time
import tkinter as tk
from tkinter import ttk

import pyautogui

import theme
from camera import Camera, CameraError
from data_storage import load_settings, save_record, save_settings
from gesture_recognizer import GestureRecognizer
from hand_detector import HandDetector
from palm_switch import PalmSwitch
from pages import (CAMERAS, CONTROLLERS, AboutPage, Dashboard, GesturePage, HistoryPage, SettingsPage,
                   StatisticsPage, action_name, read_events)
from theme import BACK, DIM, GREEN, LINE, ORANGE, RED, SIDE, SOFT, label, px, set_text

SAVE_ERROR = "The record was not saved. Close gestures.csv in Excel."
READY = "Press Start control to use your gestures."
ACTIVE = "Your gestures control this computer. Show one open palm to pause."
PAUSED = "Show two open palms to start. The camera is on, but nothing is controlled."

# Page name -> (text in the menu, class). The icon has the same name as the page.
PAGES = {"dashboard": ("Dashboard", Dashboard), "gestures": ("Gesture Controls", GesturePage),
         "history": ("Event History", HistoryPage), "settings": ("Settings", SettingsPage),
         "about": ("About", AboutPage), "statistics": ("Statistics", StatisticsPage)}


class AppWindow:
    def __init__(self, root):
        # The window is already open and shows the splash screen (splash.py)
        self.root = root
        self.settings = load_settings()
        self.recognizer = GestureRecognizer()
        self.camera = None
        self.detector = None
        self.controller = None
        self.switch = PalmSwitch(False)
        self.running = False
        self.used_gestures = set()
        # The newest actions for the Dashboard: (time, gesture, action)
        self.recent = [(event[0].strftime("%d %b"), event[1], event[2]) for event in read_events()[:Dashboard.RECENT]]

        self.root.protocol("WM_DELETE_WINDOW", self.close)

        self.mode = tk.StringVar(value=self.settings["mode"])
        self.camera_name = tk.StringVar()
        self.select_camera_name(self.settings["camera"])
        self.page = tk.StringVar(value="dashboard")
        self.compact = False
        self.narrow = False
        self.state = "Inactive"
        self.camera_text = ("Off", DIM)

        self.make_widgets()
        self.show_stopped(READY)
        self.open_page("dashboard")
        self.resized()

    # ---- Building the window ----

    def make_widgets(self):
        self.root.columnconfigure(1, weight=1)
        self.root.rowconfigure(0, weight=1)
        self.make_sidebar()
        self.make_status_bar()

        # All pages are in the same place, and only one is visible
        self.area = tk.Frame(self.root, bg=BACK)
        self.area.grid(row=0, column=1, sticky="nsew", padx=px(28), pady=px(22))
        self.pages = {name: PAGES[name][1](self.area, self) for name in PAGES}
        self.dashboard = self.pages["dashboard"]

        self.root.bind("<Configure>", self.resized)
        self.root.bind_all("<MouseWheel>", lambda event: self.pages[self.page.get()].wheel(event))
        self.root.bind_all("<Button-1>", self.clicked)

    def make_sidebar(self):
        self.sidebar = tk.Frame(self.root, bg=SIDE, width=px(236))
        self.sidebar.grid(row=0, column=0, sticky="ns")
        self.sidebar.pack_propagate(False)
        tk.Frame(self.sidebar, bg=LINE, width=1).pack(side="right", fill="y")
        inside = tk.Frame(self.sidebar, bg=SIDE)
        inside.pack(fill="both", expand=True, padx=(px(10), px(9)), pady=px(14))

        self.brand = label(inside, "  GestureLink", 18, kind="heading", image=theme.logo(28), compound="left")
        self.brand.pack(anchor="w", padx=px(8), pady=(px(4), px(20)))

        self.menu = []
        for name in PAGES:
            picture = (theme.icon(name), "selected", theme.icon(name, ORANGE))
            item = ttk.Radiobutton(inside, text="  " + PAGES[name][0], value=name, variable=self.page, takefocus=0,
                                   command=self.show_page, image=picture, compound="left",
                                   style="Nav.TRadiobutton", cursor="hand2")
            item.pack(fill="x", pady=1)
            self.menu.append(item)

        self.stop_all = theme.button(inside, "Emergency stop", self.stop, "SideDanger", "warning")
        self.stop_all.pack(side="bottom", fill="x", ipady=px(4), pady=(px(10), 0))
        exit_button = theme.button(inside, " Exit", self.close, "Quiet", "exit")
        exit_button.pack(side="bottom", fill="x")
        compact_button = theme.button(inside, " Compact view", lambda: self.set_compact(True), "Quiet", "compact")
        compact_button.pack(side="bottom", fill="x")
        self.menu += [compact_button, exit_button, self.stop_all]

    def make_status_bar(self):
        self.status_bar = tk.Frame(self.root, bg=SIDE, height=px(30))
        self.status_bar.grid(row=1, column=0, columnspan=2, sticky="ew")
        self.status_bar.pack_propagate(False)
        tk.Frame(self.status_bar, bg=LINE, height=1).pack(fill="x")
        self.status = {}
        for name in ("camera", "control", "mode"):
            self.status[name] = label(self.status_bar, "", 13, SOFT, compound="left")
            self.status[name].pack(side="left", padx=(px(20), 0))
        self.status_message = label(self.status_bar, "", 13, SOFT, anchor="w")
        self.status_message.pack(side="right", padx=px(20))

    # ---- Window size ----

    def resized(self, event=None):
        if event is not None and event.widget is not self.root:
            return
        # In a narrow window the menu shows only its icons
        narrow = self.root.winfo_width() < px(1100)
        if narrow != self.narrow:
            self.narrow = narrow
            self.sidebar.configure(width=px(64 if narrow else 236))
            self.brand.configure(compound="none" if narrow else "left")
            for item in self.menu:
                item.configure(compound="image" if narrow else "left")

    def set_compact(self, compact):
        """Switch between the full window and a small one that stays on top."""
        if compact == self.compact:
            return
        self.compact = compact
        if compact:
            self.old_state = self.root.state()
            self.root.state("normal")
            self.root.update()
            self.old_place = self.root.geometry()
            self.old_minimum = self.root.minsize()
            self.page.set("dashboard")
            self.show_page()
            self.sidebar.grid_remove()
            self.status_bar.grid_remove()
            self.area.grid(padx=px(8), pady=px(8))
            self.dashboard.set_compact(True)
            width, height = px(380), px(410)
            self.root.minsize(px(300), px(300))
            # Bottom right corner, above the taskbar
            self.root.geometry("%dx%d+%d+%d" % (width, height, self.root.winfo_screenwidth() - width - px(24),
                                                self.root.winfo_screenheight() - height - px(90)))
        else:
            self.dashboard.set_compact(False)
            self.area.grid(padx=px(28), pady=px(22))
            self.sidebar.grid()
            self.status_bar.grid()
            # The small window can be maximized too
            self.root.state("normal")
            self.root.minsize(*self.old_minimum)
            self.root.geometry(self.old_place)
            self.root.state(self.old_state)
        self.root.attributes("-topmost", compact)

    # ---- Pages ----

    def open_page(self, name):
        self.page.set(name)
        self.show_page()

    def show_page(self):
        for name in self.pages:
            if name == self.page.get():
                self.pages[name].opened()
                self.pages[name].pack(fill="both", expand=True)
            else:
                self.pages[name].pack_forget()
        self.show_message(self.message)

    def clicked(self, event):
        # Leave the search field when the user clicks somewhere else
        if event.widget not in (self.pages["history"].search, self.pages["history"].hint):
            self.root.focus_set()

    # ---- Showing the status ----

    def show_message(self, text):
        self.message = text
        set_text(self.dashboard.message, text)
        # On the other pages the status bar shows it
        hidden = self.page.get() == "dashboard" or text in (READY, ACTIVE, PAUSED)
        set_text(self.status_message, "" if hidden else text)

    def show_state(self, state=None, camera=None):
        """Update everything that depends on the state, the camera or the mode."""
        self.state = state or self.state
        self.camera_text = camera or self.camera_text
        text, color = self.camera_text
        self.dashboard.show_state(self.state, text, color)
        self.stop_all.state(["!disabled" if self.state in ("Active", "Paused") else "disabled"])

        self.status["camera"].configure(text="Camera " + text[0].lower() + text[1:], image=theme.dot(color))
        color = {"Active": GREEN, "Paused": ORANGE, "Starting": ORANGE, "Stopped": RED}.get(self.state, DIM)
        self.status["control"].configure(text="Control " + self.state.lower(), image=theme.dot(color))
        self.status["mode"].configure(text=self.mode.get() + " mode")

    def show_stopped(self, message):
        self.show_state("Inactive", ("Off", DIM))
        self.dashboard.show_guide()
        self.dashboard.show_empty("Camera is off", "Press Start control, then show a gesture to the camera.")
        self.dashboard.show_gesture("No gesture", "Control is off", "Not Detected", "Not Detected", 0)
        self.pages["gestures"].show_gesture(None)
        self.show_message(message)

    def show_live(self, frame, left, right):
        """Show the newest camera picture and what was recognized in it."""
        if self.page.get() == "gestures":
            palm = {1: "Open Palm", 2: "Two Open Palms"}.get(self.switch.palms)
            self.pages["gestures"].show_gesture(palm or (self.controller.gesture if self.switch.active else None))
        if self.page.get() != "dashboard":
            return
        gesture = self.controller.gesture
        action = self.controller.decide(gesture)
        progress = self.progress()
        if self.switch.palms > 0:
            gesture = "Open Palm" if self.switch.palms == 1 else "Two Open Palms"
            text = "Control is active" if self.switch.active else "Control is paused"
            progress = self.switch.progress(time.monotonic())
        elif not self.switch.active:
            gesture, text, progress = "Paused", "Show two open palms to start", 0
        elif action != "none":
            text = action_name(action)
        elif left == right == "Not Detected":
            gesture, text = "No hand", "Show your hand to the camera"
        else:
            gesture, text = "No gesture", "Hold a gesture of " + self.mode.get() + " mode"
        self.dashboard.show_gesture(gesture, text, left, right, progress)
        self.dashboard.show_picture(frame)

    def progress(self):
        """How long the gesture is held, from 0 to 1. At 1 the action happens."""
        c = self.controller
        if c.gesture not in c.hold:
            return 0
        return min(c.frames / self.settings["hold_frames"],
                   (time.monotonic() - c.since) / c.hold[c.gesture], 1)

    # ---- Camera selection ----

    def select_camera_name(self, value):
        for name in CAMERAS:
            if CAMERAS[name] == value:
                self.camera_name.set(name)

    def open_camera(self):
        """Open the chosen camera. Returns a message for the user, or ""."""
        message = ""
        if CAMERAS[self.camera_name.get()] == "External":
            try:
                self.camera = Camera(self.settings["external_camera"])
            except CameraError:
                # Continue with the laptop camera
                self.select_camera_name("Built-in")
                message = "External webcam is not connected. Using the built-in laptop camera."
        if self.camera is None:
            self.camera = Camera(self.settings["builtin_camera"])

        self.show_state(camera=("On (" + CAMERAS[self.camera_name.get()] + ")", GREEN))
        return message

    def close_camera(self):
        if self.camera is not None:
            self.camera.release()
            self.camera = None

    def change_camera(self, event=None):
        self.dashboard.camera_list.selection_clear()
        self.root.focus_set()
        if self.running:
            self.reopen_camera("")
        else:
            self.save_choices()

    def reopen_camera(self, reason):
        """Change the camera while gesture recognition is running."""
        self.close_camera()
        self.recognizer.reset()
        try:
            message = self.open_camera()
        except CameraError as error:
            self.stop_with_error(error)
            return
        self.save_choices()
        self.show_message(reason or message or "Camera changed")

    # ---- Start, stop, mode and settings ----

    def save_choices(self):
        self.settings["mode"] = self.mode.get()
        self.settings["camera"] = CAMERAS[self.camera_name.get()]
        save_settings(self.settings)

    def change_settings(self, values):
        """Use the values of the Settings page. Returns False if they were not saved."""
        key = "external_camera" if CAMERAS[self.camera_name.get()] == "External" else "builtin_camera"
        new_camera = values[key] != self.settings[key]
        # The controller uses the same dictionary, so it works with the new values at once
        self.settings.update(values)
        self.save_choices()
        saved = load_settings() == self.settings
        if self.running and new_camera:
            self.reopen_camera("")
        return saved

    def start_controller(self):
        """Create the object for the selected mode. Old gestures are forgotten."""
        self.controller = CONTROLLERS[self.mode.get()](self.settings)
        self.recognizer.reset()

    def start(self, active=True):
        """Turn the camera on. With active=False it waits for two open palms."""
        if self.running:
            # Do not start twice, but the Start button also resumes
            if active and not self.switch.active:
                self.switch = PalmSwitch(True)
                self.set_active(True)
            return

        self.show_state("Starting", ("Starting", ORANGE))
        self.dashboard.show_empty("Starting the camera", "This can take a few seconds.")
        self.show_message("Opening the camera.")
        self.root.update_idletasks()
        try:
            message = self.open_camera()
            self.detector = HandDetector()
        except Exception as error:
            self.stop_with_error(error)
            return

        self.save_choices()
        self.running = True
        self.used_gestures = set()
        self.start_controller()
        self.switch = PalmSwitch(active)
        self.show_state("Active" if active else "Paused")
        self.show_message(message or (ACTIVE if active else PAUSED))
        self.update_frame()

    def set_active(self, active):
        """Resume or pause. The camera stays on, so it can see the next palm."""
        self.start_controller()
        self.show_state("Active" if active else "Paused")
        self.show_message(ACTIVE if active else PAUSED)

    def stop(self):
        # No more actions happen after this
        self.running = False
        self.controller = None
        self.close_camera()
        if self.detector is not None:
            self.detector.close()
            self.detector = None

        message = READY
        if self.used_gestures:
            message = "Gestures used: " + ", ".join(sorted(self.used_gestures))
        self.show_stopped(message)

    def stop_with_error(self, error):
        self.stop()
        if isinstance(error, CameraError):
            self.show_state("Stopped", ("Not available", RED))
            self.show_message(str(error) + ". Close other programs that use the camera, "
                                           "check the Windows camera permission and press Start control.")
        else:
            self.show_state("Stopped")
            self.show_message("Error: " + str(error))

    def change_mode(self):
        self.save_choices()
        if self.running:
            self.start_controller()
        self.show_state()
        self.dashboard.show_guide()
        if self.page.get() == "gestures":
            self.pages["gestures"].opened()

    # ---- Camera loop ----

    def update_frame(self):
        """Handle one camera frame, then ask Tkinter to call this again."""
        if not self.running:
            return

        try:
            self.process_frame()
        except pyautogui.FailSafeException:
            self.stop()
            self.show_state("Stopped")
            self.show_message("Stopped, because the mouse is in a screen corner. "
                              "Move it away and press Start control.")
        except CameraError as error:
            if CAMERAS[self.camera_name.get()] == "External":
                # The webcam was unplugged, so continue with the laptop camera
                self.select_camera_name("Built-in")
                self.reopen_camera("External webcam was disconnected. Using the built-in laptop camera.")
            else:
                self.stop_with_error(error)
        except Exception as error:
            self.stop_with_error(error)

        # Run again after 10 milliseconds, so the buttons keep working
        if self.running:
            self.root.after(10, self.update_frame)

    def process_frame(self):
        frame = self.camera.read_frame()
        hands = self.detector.find_hands(frame)
        height, width = frame.shape[:2]

        # Each hand is recognized on its own, then the pair
        labels = {}
        palms = 0
        for side in hands:
            points = hands[side]
            gesture = self.recognizer.recognize(points)
            # A hand that is partly outside the picture is not guessed
            if points and not all(0 <= x < width and 0 <= y < height for x, y in points):
                gesture = "No Gesture"
            elif self.recognizer.is_open_palm(points):
                palms += 1
                gesture = "Open Palm"
            labels[side] = self.recognizer.smooth(side, gesture)
            # Stop the cursor at once when the finger changes shape
            if gesture != "Index Finger":
                hands[side] = None
        combined = self.recognizer.combine(labels["Left"], labels["Right"])

        # Two open palms start, one open palm pauses. While paused, nothing is controlled.
        change = self.switch.update(palms, time.monotonic())
        if change != "none":
            self.set_active(change == "start")
        if change != "none" or not self.switch.active:
            self.show_live(frame, labels["Left"], labels["Right"])
            return

        action = self.controller.update(labels["Left"], labels["Right"], combined, hands,
                                        (width, height), time.monotonic())
        if action != "none":
            self.record(action)
        self.show_live(frame, labels["Left"], labels["Right"])

    def record(self, action):
        gesture = self.controller.gesture
        self.used_gestures.add(gesture)
        set_text(self.dashboard.facts["Last action"], action_name(action), ORANGE)
        self.recent = [(time.strftime("%H:%M:%S"), gesture, action)] + self.recent[:Dashboard.RECENT - 1]
        self.dashboard.show_recent()
        if save_record(gesture, self.mode.get(), action, tuple(pyautogui.position())):
            if self.message == SAVE_ERROR:
                self.show_message(ACTIVE)
        else:
            self.show_message(SAVE_ERROR)

    def close(self):
        self.stop()
        self.root.destroy()

    def run(self):
        # Turn the camera on by itself, so two open palms are enough to start
        self.root.after(500, lambda: self.start(active=False))
        self.root.mainloop()
