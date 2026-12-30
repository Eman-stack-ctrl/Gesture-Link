"""The pages of the window. They only show things; app_window.py does the work."""
import tkinter as tk
from tkinter import ttk

import cv2

import theme
from analysis import GRAPH_FILE, clean_data, get_statistics, make_graph, read_data
from controller import MouseController, PresentationController
from data_storage import CSV_FILE, DEFAULTS
from palm_switch import PalmSwitch
from theme import BACK, DIM, GLOW, GREEN, LINE, ORANGE, PANEL, PINK, SIDE, SOFT, STAGE, TEXT, label, px, set_text

CONTROLLERS = {"Mouse": MouseController, "Presentation": PresentationController}
# Names in the camera list -> value saved in settings.json
CAMERAS = {"Built-in Laptop Camera": "Built-in", "External Webcam": "External"}

# Action names of controller.py -> (words for the user, key that is pressed)
ACTIONS = {"move": ("Move the cursor", ""), "left click": ("Left click", ""),
           "scroll up": ("Scroll up", ""), "scroll down": ("Scroll down", ""),
           "confirm": ("Confirm / OK", "Enter"), "next slide": ("Next slide", "Right arrow"),
           "previous slide": ("Previous slide", "Left arrow"),
           "start slideshow": ("Start the slideshow", "F5"), "end slideshow": ("End the slideshow", "Esc")}

HOW = {"Index Finger": "Only the index finger up", "Pinch": "Thumb and index finger touching",
       "Three Fingers": "Index, middle and ring fingers up", "Four Fingers": "Four fingers up, thumb folded",
       "Double Thumbs Up": "Thumbs up with both hands", "Thumb Right": "Thumb points right, fingers folded",
       "Thumb Left": "Thumb points left, fingers folded", "Thumbs Up": "One hand, thumb pointing up",
       "Fist": "All fingers folded"}

# Start and pause gestures of palm_switch.py: (gesture, how, operation, palms)
PALMS = [("Open Palm", "One hand, all five fingers open", "Stop (pause) control", 1),
         ("Two Open Palms", "Both hands, all fingers open", "Start / resume control", 2)]


def action_name(action):
    return ACTIONS.get(action, (str(action).capitalize(), ""))[0]


def read_events():
    """All saved records, newest first: (time, gesture, action, mode, x, y)."""
    data = clean_data(read_data(CSV_FILE)).sort_values("time", ascending=False, kind="stable")
    return list(data[["time", "gesture", "action", "mode", "x", "y"]].itertuples(index=False, name=None))


class Page(tk.Frame):
    """Base class: every page has a title and can be refreshed when it opens."""
    title = ""

    def __init__(self, parent, app):
        super().__init__(parent, bg=BACK)
        self.app = app
        self.heading = label(self, self.title, 24, kind="heading")
        self.build()

    def build(self):
        raise NotImplementedError

    def opened(self):
        pass

    def wheel(self, event):
        pass


# ---- Dashboard ----

class Dashboard(Page):
    title = "Dashboard"
    RECENT = 8

    def build(self):
        self.columnconfigure(0, weight=1)
        self.rowconfigure(1, weight=1)
        self.heading.grid(row=0, column=0, columnspan=2, sticky="w", pady=(0, px(16)))

        # The border of the stage is the 1 pixel that its content leaves free
        self.stage = tk.Frame(self, bg=LINE)
        self.stage.grid(row=1, column=0, sticky="nsew")
        self.build_picture()
        self.build_readout()
        self.build_buttons()
        self.build_rail()

    def build_picture(self):
        self.picture_box = tk.Frame(self.stage, bg=STAGE)
        self.picture_box.pack(fill="both", expand=True, padx=1, pady=(1, 0))
        self.picture_label = tk.Label(self.picture_box, bg="#0f0f0f", bd=0, padx=0, pady=0)

        # Shown while the camera is off: the gestures of the chosen mode
        self.empty = tk.Frame(self.picture_box, bg=STAGE)
        self.empty.place(relx=0.5, rely=0.5, anchor="center")
        self.guide = tk.Frame(self.empty, bg=STAGE)
        self.empty_title = label(self.empty, "Camera is off", 20, kind="heading")
        self.empty_title.pack()
        self.empty_text = label(self.empty, "", paint=SOFT, justify="center")
        self.empty_text.pack(pady=(px(6), 0))
        self.picture_box.bind("<Configure>", self.fit_guide)

    def build_readout(self):
        # The orange line grows while a gesture is held long enough
        track = tk.Frame(self.stage, bg=LINE, height=px(3))
        track.pack(fill="x", padx=1)
        self.hold_line = tk.Frame(track, bg=ORANGE)

        self.readout = tk.Frame(self.stage, bg=PANEL, height=px(78))
        self.readout.pack(fill="x", padx=1, pady=(0, 1))
        self.readout.pack_propagate(False)
        self.hand_label = tk.Label(self.readout, bg=PANEL, bd=0)
        self.hand_label.pack(side="left", padx=(px(18), 0))
        self.sides = tk.Frame(self.readout, bg=PANEL)
        self.sides.pack(side="right", padx=px(18))
        self.side_values = {}
        for column, side in enumerate(["Left", "Right"]):
            self.sides.columnconfigure(column, minsize=px(118))
            label(self.sides, side + " hand", 13, SOFT).grid(row=0, column=column, sticky="w")
            self.side_values[side] = label(self.sides, "", kind="bold")
            self.side_values[side].grid(row=1, column=column, sticky="w")
        words = tk.Frame(self.readout, bg=PANEL)
        words.pack(side="left", padx=px(12))
        self.gesture_label = label(words, "", 21, kind="heading")
        self.gesture_label.pack(anchor="w")
        self.action_label = label(words, "", paint=SOFT)
        self.action_label.pack(anchor="w")

    def build_buttons(self):
        self.buttons = tk.Frame(self, bg=BACK)
        self.buttons.grid(row=2, column=0, sticky="ew", pady=(px(16), 0))
        self.start_button = theme.button(self.buttons, "Start control", self.app.start, "Primary", "play")
        self.start_button.pack(side="left")
        self.stop_button = theme.button(self.buttons, "Stop control", self.app.stop, "Plain", "stop")
        self.stop_button.pack(side="left", padx=px(10))

        # Buttons of the compact view. Only one of start and stop is visible.
        self.small_buttons = tk.Frame(self, bg=BACK)
        self.small_start = theme.button(self.small_buttons, "Start", self.app.start, "Primary", "play")
        self.small_stop = theme.button(self.small_buttons, "Stop", self.app.stop, "Danger", "stop")
        theme.button(self.small_buttons, "Full view", lambda: self.app.set_compact(False)).pack(side="right")

    def build_rail(self):
        self.rail = tk.Frame(self, bg=BACK, width=px(300))
        self.rail.grid(row=1, column=1, rowspan=2, sticky="ns", padx=(px(28), 0))
        self.rail.pack_propagate(False)

        label(self.rail, "Gesture control", 14, SOFT, "bold").pack(anchor="w")
        self.state_label = label(self.rail, "Inactive", 34, kind="heading")
        self.state_label.pack(anchor="w")
        # Always space for two lines, so the controls below do not jump
        words = tk.Frame(self.rail, bg=BACK)
        words.rowconfigure(0, minsize=px(44))
        words.pack(anchor="w", pady=(px(4), px(12)))
        self.message = label(words, "", paint=SOFT, wraplength=px(296))
        self.message.grid(sticky="nw")

        theme.Segments(self.rail, list(CONTROLLERS), self.app.mode, self.app.change_mode).pack(fill="x")
        self.camera_list = ttk.Combobox(self.rail, textvariable=self.app.camera_name, values=list(CAMERAS),
                                        state="readonly", takefocus=0, font=theme.font(15), cursor="hand2")
        self.camera_list.bind("<<ComboboxSelected>>", self.app.change_camera)
        self.camera_list.pack(fill="x", pady=(px(10), px(14)))

        facts = tk.Frame(self.rail, bg=BACK)
        facts.pack(fill="x")
        facts.columnconfigure(1, weight=1)
        self.facts = {}
        for row, name in enumerate(["Camera", "Mode", "Last action"]):
            label(facts, name, paint=SOFT).grid(row=row, column=0, sticky="w", pady=px(3))
            self.facts[name] = label(facts, "", kind="bold")
            self.facts[name].grid(row=row, column=1, sticky="e")
        self.facts["Last action"].configure(text="None yet")
        self.facts["Camera"].configure(compound="left")

        theme.line(self.rail).pack(fill="x", pady=px(16))
        label(self.rail, "Recent activity", 14, SOFT, "bold").pack(anchor="w", pady=(0, px(6)))
        link = label(self.rail, "View event history", paint=ORANGE, kind="bold", cursor="hand2")
        link.bind("<Button-1>", lambda event: self.app.open_page("history"))
        link.pack(side="bottom", anchor="w", pady=(px(8), 0))
        self.recent = tk.Frame(self.rail, bg=BACK)
        self.recent.pack(fill="both", expand=True)
        self.recent.pack_propagate(False)
        self.recent.bind("<Configure>", lambda event: self.show_recent())

    # ---- Showing things ----

    def show_guide(self):
        """The gestures of the chosen mode, as a reminder while the camera is off."""
        for child in self.guide.winfo_children():
            child.destroy()
        actions = CONTROLLERS[self.app.mode.get()](self.app.settings).actions
        for column, gesture in enumerate(actions):
            box = tk.Frame(self.guide, bg=STAGE)
            box.grid(row=0, column=column)
            box.columnconfigure(0, minsize=px(118))
            box.rowconfigure(0, minsize=px(84))
            tk.Label(box, image=theme.hand(gesture, 84), bg=STAGE, bd=0).grid(row=0)
            label(box, gesture, 13, kind="bold").grid(row=1, pady=(px(10), 0))
            label(box, action_name(actions[gesture]), 12, SOFT).grid(row=2)

    def fit_guide(self, event):
        # A small picture has no room for the gesture guide
        if event.width > self.guide.winfo_reqwidth() + px(8) and event.height > px(270):
            self.guide.pack(pady=(0, px(26)), before=self.empty_title)
        else:
            self.guide.pack_forget()
        self.empty_text.configure(wraplength=min(event.width - px(24), px(420)))

    def show_picture(self, frame):
        """Fit the camera picture in the free space and show it."""
        height, width = frame.shape[:2]
        room = self.picture_box.winfo_width(), self.picture_box.winfo_height()
        zoom = max(min(room[0] / width, room[1] / height), 0.05)
        frame = cv2.resize(frame, (int(width * zoom), int(height * zoom)))
        # Tkinter can read the PPM format. Keep self.picture, or Python deletes it.
        self.picture = tk.PhotoImage(master=self, data=cv2.imencode(".ppm", frame)[1].tobytes())
        self.picture_label.configure(image=self.picture)
        if not self.picture_label.winfo_manager():
            self.picture_label.place(relwidth=1, relheight=1)
            self.picture_label.lift()

    def show_empty(self, title, text):
        self.picture_label.place_forget()
        set_text(self.empty_title, title)
        set_text(self.empty_text, text)

    def show_gesture(self, gesture, text, left, right, progress):
        known = gesture in HOW or gesture in ("Open Palm", "Two Open Palms")
        set_text(self.gesture_label, gesture)
        set_text(self.action_label, text, TEXT if known else SOFT)
        picture = str(theme.hand(gesture, 60)) if known else ""
        if str(self.hand_label.cget("image")) != picture:
            self.hand_label.configure(image=picture)
        for side, value in [("Left", left), ("Right", right)]:
            value = {"Not Detected": "Not seen", "No Gesture": "No gesture"}.get(value, value)
            set_text(self.side_values[side], value, DIM if value == "Not seen" else TEXT)
        self.hold_line.configure(bg=GREEN if progress >= 1 else ORANGE)
        if progress > 0:
            self.hold_line.place(relwidth=progress, relheight=1)
        else:
            self.hold_line.place_forget()

    def show_state(self, state, camera, camera_color):
        """state is "Active", "Paused", "Inactive", "Starting" or "Stopped" (after an error)."""
        set_text(self.state_label, state, {"Active": GREEN, "Paused": ORANGE, "Starting": ORANGE, "Stopped": PINK}.get(state, TEXT))
        self.stage.configure(bg={"Active": GREEN, "Paused": ORANGE, "Starting": ORANGE}.get(state, LINE))
        self.facts["Camera"].configure(text=camera, image=theme.dot(camera_color))
        set_text(self.facts["Mode"], self.app.mode.get())
        # The button that cannot be used now is grey
        ready = state in ("Paused", "Inactive", "Stopped")
        for button, possible in [(self.start_button, ready), (self.small_start, ready),
                                 (self.stop_button, state in ("Active", "Paused"))]:
            button.state(["!disabled" if possible else "disabled"])
        shown, hidden = (self.small_stop, self.small_start) if state == "Active" else (self.small_start, self.small_stop)
        hidden.pack_forget()
        shown.pack(side="left", fill="x", expand=True, padx=(0, px(8)))

    def show_recent(self):
        """The newest actions, as many as fit below each other."""
        for child in self.recent.winfo_children():
            child.destroy()
        if not self.app.recent:
            label(self.recent, "Actions you make with gestures appear here.", paint=SOFT,
                  wraplength=px(290)).pack(anchor="w")
        for when, gesture, action in self.app.recent[:max(self.recent.winfo_height() // px(46), 0)]:
            row = tk.Frame(self.recent, bg=BACK, height=px(46))
            row.pack(fill="x")
            row.pack_propagate(False)
            label(row, when, 13, SOFT).pack(side="right", anchor="n", pady=px(3))
            label(row, action_name(action), kind="bold").pack(anchor="w")
            label(row, gesture, 13, SOFT).pack(anchor="w")

    def set_compact(self, compact):
        """Compact view: only the picture, the gesture and two buttons."""
        for widget in (self.heading, self.buttons, self.rail):
            widget.grid_remove() if compact else widget.grid()
        if compact:
            self.sides.pack_forget()
            self.small_buttons.grid(row=2, column=0, sticky="ew", pady=(px(8), 0))
        else:
            self.small_buttons.grid_forget()
            self.sides.pack(side="right", padx=px(18), before=self.hand_label)


# ---- Gesture Controls ----

class GesturePage(Page):
    title = "Gesture Controls"
    COLUMNS = [("Gesture", 3), ("", 6), ("Computer operation", 6), ("Hold for", 2), ("Repeats", 3)]

    def build(self):
        self.heading.pack(anchor="w")
        self.tab = tk.StringVar(value=self.app.mode.get())
        self.rows = {}
        self.lit = None

        tabs = tk.Frame(self, bg=BACK)
        tabs.pack(fill="x", pady=(px(8), 0))
        self.in_use = {}
        for mode in CONTROLLERS:
            ttk.Radiobutton(tabs, text=mode + " mode", value=mode, variable=self.tab, command=self.show_table,
                            style="Tab.TRadiobutton", takefocus=0, cursor="hand2").pack(side="left")
            self.in_use[mode] = label(tabs, "", 13, GREEN)
            self.in_use[mode].pack(side="left", padx=(px(6), px(22)))
        self.use_button = theme.button(tabs, "", self.use_mode, "Primary")
        theme.line(self).pack(fill="x")

        label(self, "Two open palms start control, one open palm pauses it. To repeat an action, lower your hand first.",
              paint=SOFT).pack(anchor="w", pady=px(14))
        self.area = theme.ScrollArea(self)
        self.area.pack(fill="both", expand=True)
        self.wheel = self.area.wheel

    def opened(self):
        self.tab.set(self.app.mode.get())
        self.show_table()

    def use_mode(self):
        self.app.mode.set(self.tab.get())
        self.app.change_mode()

    def row(self, parent, paint, height):
        """One table row. "uniform" keeps the columns of all rows in line."""
        row = tk.Frame(parent, bg=paint, height=height)
        row.pack(fill="x", padx=1)
        row.grid_propagate(False)
        row.rowconfigure(0, weight=1)
        for column, (name, weight) in enumerate(self.COLUMNS):
            row.columnconfigure(column, weight=weight, uniform="same")
        return row

    def show_table(self):
        mode = self.tab.get()
        for name in self.in_use:
            set_text(self.in_use[name], "In use" if name == self.app.mode.get() else "")
        self.use_button.configure(text="Use " + mode + " mode")
        if mode == self.app.mode.get():
            self.use_button.pack_forget()
        else:
            self.use_button.pack(side="right", pady=(0, px(6)))

        for child in self.area.inside.winfo_children():
            child.destroy()
        self.rows = {}
        self.lit = None
        table = tk.Frame(self.area.inside, bg=LINE)
        table.pack(fill="x", padx=(0, px(18)))
        head = self.row(table, SIDE, px(38))
        head.pack(pady=(1, 0))
        for column, (name, weight) in enumerate(self.COLUMNS):
            label(head, name, 13, SOFT, "bold").grid(row=0, column=column, sticky="w", padx=(px(16) if column == 0 else 0, 0))

        # The gestures, actions and hold times come from controller.py itself
        controller = CONTROLLERS[mode](self.app.settings)
        for gesture, action in controller.actions.items():
            row = self.row(table, PANEL, px(84))
            row.pack(pady=(1, 0))
            tk.Label(row, image=theme.hand(gesture, 68), bg=PANEL, bd=0).grid(row=0, column=0)
            words = tk.Frame(row, bg=PANEL)
            words.grid(row=0, column=1, sticky="w")
            label(words, gesture, 16, kind="bold").pack(anchor="w")
            label(words, HOW[gesture], 14, SOFT).pack(anchor="w")
            operation = tk.Frame(row, bg=PANEL)
            operation.grid(row=0, column=2, sticky="w")
            label(operation, action_name(action), kind="bold").pack(side="left")
            if ACTIONS[action][1]:
                self.key(operation, ACTIONS[action][1]).pack(side="left", padx=px(10))
            label(row, str(controller.hold[gesture]) + " s").grid(row=0, column=3, sticky="w")
            label(row, "While you point" if action == "move" else "Once per hold").grid(row=0, column=4, sticky="w")
            self.rows[gesture] = row

        # The palm gestures work in both modes
        for gesture, how, operation, palms in PALMS:
            row = self.row(table, PANEL, px(84))
            row.pack(pady=(1, 1 if palms == PALMS[-1][3] else 0))
            tk.Label(row, image=theme.hand(gesture, 68), bg=PANEL, bd=0).grid(row=0, column=0)
            words = tk.Frame(row, bg=PANEL)
            words.grid(row=0, column=1, sticky="w")
            label(words, gesture, 16, kind="bold").pack(anchor="w")
            label(words, how, 14, SOFT).pack(anchor="w")
            label(row, operation, kind="bold").grid(row=0, column=2, sticky="w")
            label(row, str(PalmSwitch.HOLD[palms]) + " s").grid(row=0, column=3, sticky="w")
            label(row, "Once per hold").grid(row=0, column=4, sticky="w")
            self.rows[gesture] = row

    def key(self, parent, name):
        """A small picture of a keyboard key."""
        edge = tk.Frame(parent, bg="#555555")
        label(edge, name, 12, kind="bold", bg=theme.RAISED).pack(padx=1, pady=(1, 2), ipadx=px(6), ipady=px(2))
        edge.keep = True
        return edge

    def show_gesture(self, gesture):
        """Light up the row of the gesture that the camera sees."""
        if gesture == self.lit:
            return
        for name, paint in [(self.lit, PANEL), (gesture, GLOW)]:
            if name in self.rows:
                self.paint(self.rows[name], paint)
        self.lit = gesture

    def paint(self, widget, paint):
        widget.configure(bg=paint)
        for child in widget.winfo_children():
            if not hasattr(child, "keep"):
                self.paint(child, paint)


# ---- Event History ----

class HistoryPage(Page):
    title = "Event History"
    LIMIT = 1000
    COLUMNS = [("time", "Time", 200), ("gesture", "Gesture", 145), ("action", "Action", 155),
               ("mode", "Mode", 125), ("place", "Cursor position", 135)]

    def build(self):
        self.events = []
        self.heading.pack(anchor="w")
        filters = tk.Frame(self, bg=BACK)
        filters.pack(fill="x", pady=px(16))

        self.words = tk.StringVar()
        self.words.trace_add("write", lambda *changes: self.show_rows())
        self.search = ttk.Entry(filters, textvariable=self.words, font=theme.font(15), width=20)
        self.search.configure(style="Search.TEntry")
        ttk.Style(self).configure("Search.TEntry", padding=(px(38), px(8), px(10), px(8)))
        self.search.pack(side="left")
        tk.Label(self.search, image=theme.icon("search", SOFT, 18), bg=PANEL, bd=0).place(x=px(12), rely=0.5, anchor="w")

        self.hint = label(self.search, "Search", paint=DIM, bg=PANEL)
        self.hint.bind("<Button-1>", lambda event: self.search.focus_set())

        self.gesture = self.choice(filters, "All gestures", list(HOW))
        self.mode = self.choice(filters, "All modes", list(CONTROLLERS))
        theme.button(filters, "Refresh", self.opened, picture="refresh").pack(side="right")

        self.count = label(self, "", 14, SOFT)
        self.count.pack(side="bottom", anchor="w", pady=(px(12), 0))
        edge = tk.Frame(self, bg=LINE)
        edge.pack(fill="both", expand=True)
        box = tk.Frame(edge, bg=PANEL)
        box.pack(fill="both", expand=True, padx=1, pady=1)
        self.table = ttk.Treeview(box, columns=[name for name, title, width in self.COLUMNS], show="headings",
                                  takefocus=0, selectmode="browse")
        for name, title, width in self.COLUMNS:
            self.table.heading(name, text=title, anchor="w")
            self.table.column(name, width=px(width), minwidth=px(90), anchor="w")
        self.table.pack(fill="both", expand=True)
        theme.ScrollBar(self.table)
        self.nothing = label(box, "", paint=SOFT, justify="center")

    def choice(self, parent, everything, names):
        variable = tk.StringVar(value=everything)
        choices = ttk.Combobox(parent, textvariable=variable, values=[everything] + names, state="readonly",
                               takefocus=0, width=16, font=theme.font(15), cursor="hand2")
        choices.pack(side="left", padx=(px(10), 0))

        def chosen(event):
            choices.selection_clear()
            self.app.root.focus_set()
            self.show_rows()
        choices.bind("<<ComboboxSelected>>", chosen)
        return variable

    def opened(self):
        self.events = read_events()
        self.show_rows()

    def show_rows(self):
        words = self.words.get().strip().lower()
        if self.words.get():
            self.hint.place_forget()
        else:
            self.hint.place(x=px(43), rely=0.5, anchor="w")
        found = []
        for when, gesture, action, mode, x, y in self.events:
            if self.gesture.get() not in ("All gestures", gesture) or self.mode.get() not in ("All modes", mode):
                continue
            place = str(x) + ", " + str(y)
            row = (when.strftime("%d %b %Y   %H:%M:%S"), gesture, action_name(action), mode, place)
            if words in " ".join(row).lower():
                found.append(row)

        self.table.delete(*self.table.get_children())
        for row in found[:self.LIMIT]:
            self.table.insert("", "end", values=row)

        if found:
            self.nothing.place_forget()
        else:
            self.nothing.configure(text="No matching events. Try another word or filter." if self.events else
                                   "No events yet. Start control and use a gesture.")
            self.nothing.place(relx=0.5, rely=0.5, anchor="center")
        text = "Showing " + str(min(len(found), self.LIMIT)) + " of " + str(len(self.events)) + " records"
        self.count.configure(text=text + " from data/gestures.csv" if self.events else "")


# ---- Settings ----

class SettingsPage(Page):
    title = "Settings"

    def build(self):
        self.heading.pack(anchor="w", pady=(0, px(16)))
        self.fields = {}
        self.sliders = []

        # The buttons stay visible below the scrolling part
        bar = tk.Frame(self, bg=BACK)
        bar.pack(side="bottom", fill="x", pady=(px(14), 0))
        self.save_button = theme.button(bar, "Save settings", self.save, "Primary")
        self.save_button.pack(side="left")
        self.discard_button = theme.button(bar, "Discard changes", self.opened)
        self.discard_button.pack(side="left", padx=px(10))
        self.note = label(bar, "", paint=SOFT)
        self.note.pack(side="left", padx=px(6))
        theme.button(bar, "Reset to default", lambda: self.fill(DEFAULTS)).pack(side="right")
        theme.line(self).pack(side="bottom", fill="x")

        area = theme.ScrollArea(self)
        area.pack(fill="both", expand=True)
        self.wheel = area.wheel
        self.inside = area.inside

        part = self.part("Camera")
        self.camera_field(part, "builtin_camera", "Built-in camera number", "Windows normally gives the laptop camera number 0.")
        self.camera_field(part, "external_camera", "External webcam number", "Normally 1. Change it if the wrong camera opens.")
        part = self.part("Gestures")
        self.slider_field(part, "hold_frames", "Steadiness", "Camera frames a gesture must stay the same. "
                          "Higher means fewer mistakes, but slower.", 1, 15, 1, " frames")
        self.slider_field(part, "cooldown", "Cooldown", "How long a gesture must be gone before it works again.",
                          0, 3, 0.1, " s")
        part = self.part("Mouse")
        self.slider_field(part, "smoothing", "Cursor smoothing", "Higher is steadier. Lower follows your finger faster.",
                          1, 10, 1, "")
        self.slider_field(part, "scroll_amount", "Scroll amount", "Size of one scroll step. 120 is one wheel notch on Windows.",
                          40, 1200, 40, "")
        part = self.part("Safety")
        self.describe(part, "Emergency stop", "The red button on the left stops control and turns the camera off.")
        self.describe(part, "Mouse in a screen corner", "Move the real mouse into a corner. The next gesture that acts "
                                                        "stops GestureLink.")

    def part(self, name):
        theme.line(self.inside).pack(fill="x", padx=(0, px(18)))
        part = tk.Frame(self.inside, bg=BACK)
        part.pack(fill="x", padx=(0, px(18)), pady=px(12))
        part.columnconfigure(0, minsize=px(150))
        part.columnconfigure(1, minsize=px(320), weight=1)
        part.columnconfigure(2, minsize=px(280))
        label(part, name, 16, kind="bold").grid(row=0, column=0, sticky="nw", pady=px(8))
        return part

    def describe(self, part, name, text):
        row = part.grid_size()[1] if part.grid_slaves(row=0, column=1) else 0
        words = tk.Frame(part, bg=BACK)
        words.grid(row=row, column=1, sticky="w", pady=px(8))
        label(words, name, kind="bold").pack(anchor="w")
        label(words, text, 14, SOFT, wraplength=px(366)).pack(anchor="w")
        return row

    def camera_field(self, part, key, name, text):
        row = self.describe(part, name, text)
        field = ttk.Combobox(part, values=["Camera " + str(number) for number in range(5)], state="readonly",
                             takefocus=0, font=theme.font(15), cursor="hand2")
        field.grid(row=row, column=2, sticky="ew")

        def chosen(event):
            field.selection_clear()
            self.app.root.focus_set()
            self.changed()
        field.bind("<<ComboboxSelected>>", chosen)
        self.fields[key] = (lambda: int(field.get().split()[1]), lambda value: field.set("Camera " + str(value)))

    def slider_field(self, part, key, name, text, low, high, step, unit):
        row = self.describe(part, name, text)
        box = tk.Frame(part, bg=BACK)
        box.grid(row=row, column=2, sticky="ew")
        output = label(box, "", kind="bold", width=9, anchor="e")
        output.pack(side="right")
        slider = theme.Slider(box, low, high, step, unit, self.changed)
        slider.pack(side="left", fill="x", expand=True)
        slider.output = output
        self.fields[key] = (lambda: slider.value, slider.set)
        self.sliders.append(slider)

    def opened(self):
        self.fill(self.app.settings)

    def fill(self, settings):
        for key, (get, put) in self.fields.items():
            put(settings[key])
        self.changed()

    def values(self):
        return {key: get() for key, (get, put) in self.fields.items()}

    def changed(self):
        for slider in self.sliders:
            set_text(slider.output, str(slider.value) + slider.unit)
        different = any(value != self.app.settings[key] for key, value in self.values().items())
        for button in (self.save_button, self.discard_button):
            button.state(["!disabled" if different else "disabled"])
        set_text(self.note, "Unsaved changes" if different else "All changes saved", SOFT)

    def save(self):
        saved = self.app.change_settings(self.values())
        self.changed()
        if not saved:
            set_text(self.note, "settings.json could not be saved", PINK)


# ---- About ----

class AboutPage(Page):
    title = "GestureLink"
    COLUMNS = [
        ("Purpose", "GestureLink is a university project for touch-free control of a computer with an ordinary "
                    "camera.\n\nGestures are recognized with clear if-else rules on 21 hand points, so every "
                    "decision can be explained."),
        ("What it does", "Moves the cursor, clicks, scrolls and confirms in Mouse mode.\n\nRuns a slideshow in "
                         "Presentation mode.\n\nWorks with the laptop camera or an external webcam.\n\n"
                         "Saves every action for the statistics page."),
        ("Built with", "OpenCV reads the camera.\nMediaPipe finds the hand points.\nNumPy measures distances.\n"
                       "PyAutoGUI moves the mouse and presses keys.\nTkinter shows this window.\n"
                       "Pandas, Matplotlib and Django make the statistics page.")]

    def build(self):
        area = theme.ScrollArea(self)
        area.pack(fill="both", expand=True)
        self.wheel = area.wheel
        self.heading.destroy()
        top = tk.Frame(area.inside, bg=BACK)
        top.pack(fill="x", pady=(px(8), px(28)))
        tk.Label(top, image=theme.hand("Index Finger", 210), bg=BACK, bd=0).pack(side="right", padx=px(40))
        label(top, self.title, 46, kind="heading").pack(anchor="w", pady=(px(24), 0))
        label(top, "Control your computer with your hands. The camera sees your gesture, and GestureLink "
                   "turns it into a mouse or keyboard action.", 19, wraplength=px(500)).pack(anchor="w", pady=px(10))
        label(top, "Semester project, COMP-212L Programming for AI Lab", paint=SOFT).pack(anchor="w")
        theme.line(area.inside).pack(fill="x")
        columns = tk.Frame(area.inside, bg=BACK)
        columns.pack(fill="x", pady=px(22))
        for number, (name, text) in enumerate(self.COLUMNS):
            columns.columnconfigure(number, weight=1, uniform="same")
            label(columns, name, 17, kind="bold").grid(row=0, column=number, sticky="w")
            words = label(columns, text, paint=SOFT)
            words.grid(row=1, column=number, sticky="new", pady=px(8), padx=(0, px(32)))
            words.configure(anchor="nw")
            words.bind("<Configure>", lambda event: event.widget.configure(wraplength=event.width))


# ---- Statistics ----

class StatisticsPage(Page):
    title = "Statistics"

    def build(self):
        top = tk.Frame(self, bg=BACK)
        top.pack(fill="x")
        label(top, self.title, 24, kind="heading").pack(side="left")
        theme.button(top, "Refresh", self.opened, picture="refresh").pack(side="right")
        self.heading.destroy()

        self.statistics = None
        self.size = None
        self.summary = label(self, "", paint=SOFT)
        self.summary.pack(anchor="w", pady=px(14))
        self.box = tk.Frame(self, bg=BACK)
        self.box.pack(fill="both", expand=True)
        self.graph = tk.Label(self.box, bg=BACK, fg=SOFT, font=theme.font(15), bd=0)
        self.graph.place(relwidth=1, relheight=1)
        self.waiting = None
        self.box.bind("<Configure>", self.resized)

    def opened(self):
        """Read gestures.csv again, so new records are in the graphs."""
        self.statistics = get_statistics()
        self.size = None
        total = self.statistics["total"]
        set_text(self.summary, "Total records: %d     Different gestures: %d     Average per gesture: %s"
                 % (total, len(self.statistics["unique"]), self.statistics["average"]) if total else "")
        self.draw()

    def resized(self, event):
        # Draw once, after the window size stops changing
        if self.waiting:
            self.after_cancel(self.waiting)
        self.waiting = self.after(200, self.draw)

    def draw(self):
        """Make the Matplotlib graphs as large as the free space."""
        width, height = self.box.winfo_width(), self.box.winfo_height()
        if self.statistics is None or width < px(100) or height < px(100) or self.size == (width, height):
            return
        self.size = (width, height)
        # The figure is 10 x 4.4 inches, so dpi decides its size in pixels
        dpi = min(width / 10, height / 4.4)
        try:
            made = make_graph(self.statistics, dpi)
        except OSError:
            self.graph.configure(image="", text="graph.png could not be saved.")
            return
        if not made:
            self.graph.configure(image="", text="No records yet. Start control and use a gesture.")
            return
        self.picture = tk.PhotoImage(master=self, file=GRAPH_FILE)
        self.graph.configure(image=self.picture, text="", anchor="n")
