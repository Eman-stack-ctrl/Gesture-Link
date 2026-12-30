"""The look of the window: colours, fonts, icons, hand pictures and ttk styles.

Tkinter cannot draw smooth or rounded shapes itself. So we draw small pictures
with OpenCV here and let Tkinter show them.
"""
import os
import sys
import tkinter as tk
from tkinter import ttk

import cv2
import numpy as np

BACK = "#171717"
SIDE = "#202020"
PANEL = "#252525"
RAISED = "#303030"
LINE = "#3A3A3A"
TEXT = "#F5F5F5"
SOFT = "#B8B8B8"
DIM = "#7D7D7D"
ORANGE = "#FF9100"
GREEN = "#39D353"
RED = "#D92332"
PINK = "#FF7A80"
STAGE = "#1B1B1B"
GLOW = "#312A20"

ASSETS = os.path.join(os.path.dirname(os.path.abspath(__file__)), "assets")

# 1.0 on a normal screen, 1.25 when Windows display scaling is 125%, ...
scale = 1.0
heading_font = "Segoe UI Semibold"
# Tkinter pictures disappear if Python deletes them, so they are kept here
pictures = {}


def px(size):
    """Change a design size to real screen pixels."""
    return round(size * scale)


def font(size, kind="normal"):
    # A negative size means pixels in Tkinter
    names = {"normal": "Segoe UI", "bold": "Segoe UI Semibold", "heading": heading_font}
    return (names[kind], -px(size))


# ---- Drawing pictures with OpenCV ----

def color(text):
    """"#FF9100" -> (blue, green, red, opacity) for OpenCV."""
    return int(text[5:7], 16), int(text[3:5], 16), int(text[1:3], 16), 255


def to_picture(big, width, height):
    """Shrink a large drawing. This makes its edges smooth."""
    opacity = big[:, :, 3:].astype(np.float32) / 255
    size = (max(width, 1), max(height, 1))
    colors = cv2.resize(big[:, :, :3] * opacity, size, interpolation=cv2.INTER_AREA)
    opacity = cv2.resize(opacity, size, interpolation=cv2.INTER_AREA)[:, :, None]
    small = np.dstack([colors / np.maximum(opacity, 0.001), opacity * 255])
    png = cv2.imencode(".png", np.clip(small, 0, 255).round().astype(np.uint8))[1]
    return tk.PhotoImage(data=png.tobytes())


def box(fill, border, corner=4, under=None, left=None):
    """A rounded box. ttk stretches its middle, so it fits every size."""
    name = ("box", fill, border, corner, under, left)
    if name not in pictures:
        size, zoom = px(40), 8
        big = np.zeros((size * zoom, size * zoom, 4), np.uint8)
        end = size * zoom - 1
        line = max(px(1), 1) * zoom
        for inside, paint in [(0, border), (line, fill)]:
            if paint:
                radius = max(px(corner) * zoom - inside, 1)
                low, high = inside + radius, end - inside - radius
                cv2.rectangle(big, (low, inside), (high, end - inside), color(paint), -1)
                cv2.rectangle(big, (inside, low), (end - inside, high), color(paint), -1)
                for x in (low, high):
                    for y in (low, high):
                        cv2.circle(big, (x, y), radius, color(paint), -1)
        if under:  # orange line at the bottom
            cv2.rectangle(big, (0, end - px(3) * zoom + 1), (end, end), color(under), -1)
        if left:  # orange line on the left
            cv2.rectangle(big, (0, px(8) * zoom), (px(3) * zoom - 1, end - px(8) * zoom), color(left), -1)
        pictures[name] = to_picture(big, size, size)
    return pictures[name]


# Icons on a 20 x 20 grid: lists of points are lines, (x, y, radius) are circles
ICONS = {
    "dashboard": [[(3, 4), (17, 4), (17, 13), (3, 13), (3, 4)], [(7, 16.5), (13, 16.5)], [(10, 13), (10, 16.5)]],
    "gestures": [[(6.5, 12), (6.5, 5)], [(9, 9.5), (9, 3.5)], [(11.5, 9.5), (11.5, 4)], [(14, 10), (14, 6)],
                 [(6.5, 12), (4, 9.5), (3.2, 10.6), (6.4, 15.5), (8.5, 17.3), (12, 17.3), (14, 15.4), (14, 10)]],
    "history": [(10, 10, 7), [(10, 6), (10, 10.2), (12.8, 12)]],
    "settings": [[(3, 6), (10, 6)], [(14, 6), (17, 6)], (12, 6, 2), [(3, 14), (6, 14)], [(10, 14), (17, 14)], (8, 14, 2)],
    "about": [(10, 10, 7), [(10, 9.5), (10, 13.5)], [(10, 6.5), (10, 6.6)]],
    "play": [[(6.5, 4.5), (15.5, 10), (6.5, 15.5), (6.5, 4.5)]],
    "stop": [[(5.5, 5.5), (14.5, 5.5), (14.5, 14.5), (5.5, 14.5), (5.5, 5.5)]],
    "compact": [[(3, 4), (17, 4), (17, 16), (3, 16), (3, 4)], [(10.5, 4), (10.5, 9.5), (17, 9.5)]],
    "exit": [[(8, 4), (3.5, 4), (3.5, 16), (8, 16)], [(8, 10), (16.5, 10)], [(13, 6.5), (16.5, 10), (13, 13.5)]],
    "warning": [[(7, 3), (13, 3), (17, 7), (17, 13), (13, 17), (7, 17), (3, 13), (3, 7), (7, 3)],
                [(10, 6.5), (10, 10.8)], [(10, 13.4), (10, 13.5)]],
    "refresh": [[(15.5, 12.4), (13.6, 14.8), (10.6, 16), (7.4, 15.4), (5, 13.4), (4, 10.4), (4.6, 7.4), (6.7, 5),
                 (9.7, 4), (12.7, 4.6), (16, 7.6)], [(16, 3.6), (16, 7.6), (12, 7.6)]],
    "search": [(9, 9, 5), [(12.8, 12.8), (17, 17)]],
    "down": [[(6, 8), (10, 12), (14, 8)]],
    "statistics": [[(3, 3.5), (3, 16.5), (17, 16.5)], [(7, 16), (7, 11)], [(11, 16), (11, 6)], [(15, 16), (15, 9)]],
}


def icon(name, paint=SOFT, size=20):
    key = ("icon", name, paint, size)
    if key not in pictures:
        zoom = 8
        unit = px(size) * zoom / 20
        big = np.zeros((px(size) * zoom, px(size) * zoom, 4), np.uint8)
        for shape in ICONS[name]:
            if isinstance(shape, tuple):
                x, y, radius = [round(value * unit) for value in shape]
                cv2.circle(big, (x, y), radius, color(paint), round(1.5 * unit))
            else:
                points = np.array(shape) * unit
                cv2.polylines(big, [points.round().astype(np.int32)], False, color(paint), round(1.5 * unit))
        pictures[key] = to_picture(big, px(size), px(size))
    return pictures[key]


def dot(paint, size=8, space=8):
    """A small status light with free space on its right."""
    key = ("dot", paint, size, space)
    if key not in pictures:
        zoom = 8
        big = np.zeros((px(size) * zoom, px(size + space) * zoom, 4), np.uint8)
        middle = px(size) * zoom // 2
        cv2.circle(big, (middle, middle), middle - 1, color(paint), -1)
        pictures[key] = to_picture(big, px(size + space), px(size))
    return pictures[key]


def logo(size, background=False):
    """The GestureLink mark: hand points joined like a branch."""
    key = ("logo", size, background)
    if key not in pictures:
        zoom = 8
        unit = px(size) * zoom / 32
        big = np.zeros((px(size) * zoom, px(size) * zoom, 4), np.uint8)
        if background:
            big[:] = color(SIDE)
        at = [(round(x * unit), round(y * unit)) for x, y in [(9, 26), (12, 17), (21, 14), (10, 7), (24, 5)]]
        for start, end in [(0, 1), (1, 2), (1, 3), (2, 4)]:
            cv2.line(big, at[start], at[end], color(ORANGE), round(2 * unit))
        for point in at:
            cv2.circle(big, point, round(2.6 * unit), color(ORANGE), -1)
        pictures[key] = to_picture(big, px(size), px(size))
    return pictures[key]


# ---- Hand pictures: the same 21 points that MediaPipe finds ----

OPEN_HAND = [(52, 112), (38, 101), (26, 88), (15, 76), (5, 65), (36, 62), (32, 42), (30, 29), (28, 16),
             (50, 58), (50, 35), (50, 20), (50, 6), (63, 61), (67, 41), (69, 28), (71, 15),
             (75, 69), (82, 54), (87, 44), (92, 34)]
# The points of each finger when it is folded: thumb, index, middle, ring, little
FOLDED = [[(38, 101), (31, 87), (40, 80), (53, 80)], [(36, 62), (35, 50), (38, 60), (39, 69)],
          [(50, 58), (50, 46), (51, 57), (51, 67)], [(63, 61), (64, 49), (63, 60), (62, 69)],
          [(75, 69), (77, 58), (74, 66), (72, 74)]]
THUMB_UP = [(90, 90), (74, 69), (60, 54), (55, 36), (53, 16), (46, 59), (23, 59), (27, 67), (45, 67),
            (45, 73), (20, 73), (25, 81), (45, 81), (46, 87), (23, 87), (28, 95), (46, 95),
            (49, 101), (30, 101), (34, 108), (50, 107)]

# Which fingers are open in each gesture
FINGERS = {"Index Finger": (0, 1, 0, 0, 0), "Three Fingers": (0, 1, 1, 1, 0), "Four Fingers": (0, 1, 1, 1, 1),
           "Open Palm": (1, 1, 1, 1, 1), "Two Open Palms": (1, 1, 1, 1, 1),
           "Fist": (0, 0, 0, 0, 0), "Pinch": (1, 1, 1, 1, 1), "Thumbs Up": (1, 0, 0, 0, 0),
           "Double Thumbs Up": (1, 0, 0, 0, 0), "Thumb Right": (1, 0, 0, 0, 0), "Thumb Left": (1, 0, 0, 0, 0)}


def hand_points(gesture):
    if gesture in ("Thumbs Up", "Double Thumbs Up"):
        return THUMB_UP
    if gesture == "Thumb Right":
        # Thumbs Up turned by 90 degrees
        return [(112 - y, x + 8) for x, y in THUMB_UP]
    if gesture == "Thumb Left":
        return [(100 - x, y) for x, y in hand_points("Thumb Right")]

    points = list(OPEN_HAND)
    if gesture == "Pinch":
        # The thumb tip and the index tip touch
        points[1:5] = [(36, 102), (22, 88), (13, 71), (14, 53)]
        points[5:9] = [(36, 62), (31, 42), (21, 38), (14, 50)]
        return points
    for finger in range(5):
        if not FINGERS[gesture][finger]:
            points[1 + finger * 4:5 + finger * 4] = FOLDED[finger]
    return points


def hand(gesture, height):
    """Picture of one gesture. Open fingers are orange, folded ones are grey."""
    key = ("hand", gesture, height)
    if key in pictures:
        return pictures[key]

    two = gesture in ("Double Thumbs Up", "Two Open Palms")
    if two:
        height = round(height * 0.72)  # two hands are wide, so they are a bit smaller
    zoom = 6
    unit = px(height) * zoom / 136
    width = 238 if two else 120
    big = np.zeros((px(height) * zoom, round(width * unit), 4), np.uint8)

    def draw_hand(place):
        """place() moves a point to its position in the picture."""
        points = np.array([place(x, y) for x, y in hand_points(gesture)])
        points = ((points + (10, 6)) * unit).round().astype(np.int32)
        is_open = FINGERS[gesture]

        def lines(numbers, paint, thick, closed=False):
            cv2.polylines(big, [points[numbers]], closed, color(paint), max(round(thick * unit), 1))

        def finger_skin(finger):
            numbers = [finger * 4 + i for i in (1, 2, 3, 4)]
            lines(numbers, "#333333", 18)
            lines(numbers, "#4D4D4D", 15)

        # Open fingers are behind the palm, folded fingers lie on it
        for finger in (4, 3, 2, 1, 0):
            if is_open[finger]:
                finger_skin(finger)
        palm = [0, 1, 5, 9, 13, 17]
        cv2.fillPoly(big, [points[palm]], color("#4D4D4D"))
        lines(palm, "#4D4D4D", 15, closed=True)
        for finger in (4, 3, 2, 1, 0):
            if not is_open[finger]:
                finger_skin(finger)

        lines([0, 5, 9, 13, 17], "#8F8F8F", 1.8, closed=True)
        for finger in (4, 3, 2, 1, 0):
            numbers = [finger * 4 + i for i in (1, 2, 3, 4)]
            line = [0] + numbers if finger == 0 else numbers
            lines(line, ORANGE if is_open[finger] else "#8F8F8F", 2.6 if is_open[finger] else 1.8)
            for number in numbers:
                cv2.circle(big, tuple(map(int, points[number])), round(2.7 * unit),
                           color(ORANGE if is_open[finger] else "#B0B0B0"), -1)
        cv2.circle(big, tuple(map(int, points[0])), round(2.7 * unit), color("#B0B0B0"), -1)

    if two:
        draw_hand(lambda x, y: (100 - x, y))
        draw_hand(lambda x, y: (118 + x, y))
    else:
        draw_hand(lambda x, y: (x, y))

    pictures[key] = to_picture(big, round(big.shape[1] / zoom), px(height))
    return pictures[key]


# ---- Window and ttk styles ----

def prepare_windows():
    """Windows only. Must run before the Tkinter window is created."""
    if sys.platform != "win32":
        return
    import ctypes
    # Same screen size for Tkinter and PyAutoGUI on scaled Windows screens
    ctypes.windll.user32.SetProcessDPIAware()
    # Our own icon in the taskbar instead of the Python icon
    ctypes.windll.shell32.SetCurrentProcessExplicitAppUserModelID("GestureLink")
    # Use our fonts without installing them (0x10 = only for this program)
    for name in ("ArchivoHeading.ttf", "ArchivoTitle.ttf", "ArchivoText.ttf"):
        ctypes.windll.gdi32.AddFontResourceExW(os.path.join(ASSETS, name), 0x10, 0)


def dark_title_bar(root):
    if sys.platform == "win32":
        import ctypes
        window = ctypes.windll.user32.GetParent(root.winfo_id())
        # 20 = "use dark title bar". Older Windows versions ignore it.
        ctypes.windll.dwmapi.DwmSetWindowAttribute(window, 20, ctypes.byref(ctypes.c_int(1)), 4)


def setup(root):
    """Prepare sizes, fonts and all ttk styles for this window."""
    global scale, heading_font
    from tkinter import font as fonts

    scale = root.winfo_fpixels("1i") / 96
    pictures.clear()
    if "Archivo Heading" in fonts.families(root):
        heading_font = "Archivo Heading"

    style = ttk.Style(root)
    style.theme_use("clam")

    # Buttons: name, text, normal (fill, border), mouse over, pressed, colour behind it
    button_style(style, "Plain", TEXT, (PANEL, LINE), (RAISED, "#505050"), (SIDE, LINE), BACK)
    button_style(style, "Primary", BACK, (ORANGE, ORANGE), ("#FFA52E", "#FFA52E"), ("#E07F00", "#E07F00"), BACK)
    button_style(style, "Danger", TEXT, (RED, RED), ("#EE3445", "#EE3445"), ("#B51926", "#B51926"), BACK)
    button_style(style, "SideDanger", TEXT, (RED, RED), ("#EE3445", "#EE3445"), ("#B51926", "#B51926"), SIDE)
    style.configure("SideDanger.TButton", padding=(px(10), px(9)))
    button_style(style, "Quiet", SOFT, (SIDE, SIDE), (PANEL, PANEL), (RAISED, RAISED), SIDE, left=True)

    # Radio buttons that look like menu items, segments and tabs
    choice_style(style, "Nav", box(SIDE, None), box(PANEL, None), box("#2D2D2D", None, left=ORANGE),
                 SIDE, (12, 9), "w", 15)
    choice_style(style, "Segment", box(SIDE, None, 2), box(SIDE, None, 2), box("#414141", None, 2, under=ORANGE),
                 SIDE, (8, 5), "", 15)
    choice_style(style, "Tab", box(BACK, None, 0), box(BACK, None, 0), box(BACK, None, 0, under=ORANGE),
                 BACK, (2, 10), "", 16)

    # Rounded panels
    for name, picture, behind in [("Panel", box(PANEL, LINE), BACK), ("Segments", box(SIDE, LINE), BACK)]:
        style.element_create(name + ".box", "image", picture, border=px(6), sticky="nsew")
        style.layout(name + ".TFrame", [(name + ".box", {"sticky": "nsew"})])
        style.configure(name + ".TFrame", background=behind)

    # Drop-down list and text field
    style.element_create("Field.box", "image", box(PANEL, LINE), ("focus", box(PANEL, ORANGE)),
                         ("active", box(PANEL, "#505050")), border=px(6), sticky="nsew")
    style.element_create("Field.down", "image", icon("down", SOFT, 18), sticky="")
    style.layout("TCombobox", [("Field.box", {"sticky": "nsew", "children": [
        ("Field.down", {"side": "right", "sticky": ""}),
        ("Combobox.padding", {"sticky": "nsew", "children": [("Combobox.textarea", {"sticky": "nsew"})]})]})])
    style.layout("TEntry", [("Field.box", {"sticky": "nsew", "children": [
        ("Entry.padding", {"sticky": "nsew", "children": [("Entry.textarea", {"sticky": "nsew"})]})]})])
    for name in ("TCombobox", "TEntry"):
        style.configure(name, foreground=TEXT, background=BACK, fieldbackground=PANEL, insertcolor=TEXT,
                        selectbackground=PANEL, selectforeground=TEXT, padding=(px(10), px(8)))
        style.map(name, foreground=[("readonly", TEXT)], fieldbackground=[("readonly", PANEL)],
                  selectbackground=[("readonly", PANEL)], selectforeground=[("readonly", TEXT)])
    for option, value in [("background", PANEL), ("foreground", TEXT), ("selectBackground", "#414141"),
                          ("selectForeground", TEXT), ("borderWidth", 0), ("font", font(15))]:
        root.option_add("*TCombobox*Listbox." + option, value)
    # Our own scroll gesture must not change the chosen camera
    root.unbind_class("TCombobox", "<MouseWheel>")

    # Table
    style.configure("Treeview", background=PANEL, fieldbackground=PANEL, foreground=TEXT, borderwidth=0,
                    rowheight=px(40), font=font(15))
    style.map("Treeview", background=[("selected", "#414141")], foreground=[("selected", TEXT)])
    style.configure("Cell", padding=(px(14), 0))
    style.layout("Treeview", [("Treeview.treearea", {"sticky": "nsew"})])
    style.configure("Treeview.Heading", background=SIDE, foreground=SOFT, relief="flat", borderwidth=0,
                    padding=(px(18), px(9)), font=font(13, "bold"))
    style.map("Treeview.Heading", background=[("active", SIDE)])

    # Thin scroll bar without arrows
    for name, paint in [("Bar.track", None), ("Bar.thumb", "#4B4B4B")]:
        style.element_create(name, "image", box(paint, paint, 3) if paint else box(BACK, None, 0),
                             border=px(4), sticky="nsew", width=px(8), height=px(30))
    style.layout("Thin.Vertical.TScrollbar", [("Bar.track", {"sticky": "ns", "children": [
        ("Bar.thumb", {"expand": "1", "sticky": "nsew"})]})])
    style.configure("Thin.Vertical.TScrollbar", background=BACK, troughcolor=BACK)


def button_style(style, name, text, normal, over, pressed, behind, left=False):
    style.element_create(name + ".box", "image", box(*normal),
                         ("disabled", box(behind, behind if left else LINE)),
                         ("pressed", box(*pressed)), ("active", box(*over)), border=px(6), sticky="nsew")
    style.layout(name + ".TButton", [(name + ".box", {"sticky": "nsew", "children": [
        ("Button.padding", {"sticky": "nsew", "children": [
            ("Button.label", {"sticky": "w" if left else ""})]})]})])
    style.configure(name + ".TButton", foreground=text, background=behind, font=font(15, "normal" if left else "bold"),
                    padding=(px(12 if left else 16), px(9)))
    if left:
        style.configure(name + ".TButton", anchor="w")
    style.map(name + ".TButton", foreground=[("disabled", DIM), ("active", TEXT if left else text)],
              background=[])


def choice_style(style, name, normal, over, selected, behind, padding, side, size):
    style.element_create(name + ".box", "image", normal, ("selected", selected), ("active", over),
                         border=(px(6), px(8)), sticky="nsew")
    style.layout(name + ".TRadiobutton", [(name + ".box", {"sticky": "nsew", "children": [
        ("Radiobutton.padding", {"sticky": "nsew", "children": [("Radiobutton.label", {"sticky": side})]})]})])
    style.configure(name + ".TRadiobutton", foreground=SOFT, background=behind, font=font(size, "bold"),
                    padding=[px(value) for value in padding])
    style.map(name + ".TRadiobutton", foreground=[("selected", TEXT), ("active", TEXT)], background=[])


# ---- Small building blocks used on every page ----

def label(parent, text="", size=15, paint=TEXT, kind="normal", **options):
    return tk.Label(parent, text=text, bg=options.pop("bg", None) or parent["bg"], fg=paint, font=font(size, kind),
                    bd=0, padx=0, pady=0, justify=options.pop("justify", "left"), **options)


def button(parent, text, action, kind="Plain", picture=None):
    # takefocus=0: our gestures press keys, and those must not press our buttons
    result = ttk.Button(parent, text=text, command=action, style=kind + ".TButton", takefocus=0, cursor="hand2")
    if picture:
        paint = {"Primary": BACK, "Quiet": SOFT}.get(kind, TEXT)
        result.configure(image=(icon(picture, paint), "disabled", icon(picture, DIM)), compound="left",
                         text=" " + text)
    return result


def line(parent, paint=LINE):
    return tk.Frame(parent, bg=paint, height=max(px(1), 1))


def set_text(widget, text, paint=None):
    """Change a label only when needed. This runs for every camera frame."""
    if widget.cget("text") != text:
        widget.configure(text=text)
    if paint and str(widget.cget("fg")) != paint:
        widget.configure(fg=paint)


class Segments(ttk.Frame):
    """Two or more choices next to each other."""

    def __init__(self, parent, choices, variable, command):
        super().__init__(parent, style="Segments.TFrame", padding=px(3))
        for column, name in enumerate(choices):
            ttk.Radiobutton(self, text=name, value=name, variable=variable, command=command, takefocus=0,
                            style="Segment.TRadiobutton", cursor="hand2").grid(row=0, column=column, sticky="nsew")
            self.columnconfigure(column, weight=1, uniform="same")


class Slider(tk.Canvas):
    """A slider that jumps to the clicked place and moves in steps."""

    def __init__(self, parent, low, high, step, unit, changed):
        super().__init__(parent, bg=parent["bg"], height=px(24), width=px(200), highlightthickness=0,
                         cursor="hand2", takefocus=0)
        self.low, self.high, self.step, self.unit = low, high, step, unit
        self.changed = changed
        self.value = low
        self.bind("<Configure>", lambda event: self.draw())
        self.bind("<Button-1>", self.drag)
        self.bind("<B1-Motion>", self.drag)

    def set(self, value):
        self.value = value
        # A larger number typed in settings.json by hand must also fit
        self.high = max(self.high, value)
        self.draw()

    def drag(self, event):
        edge = px(8)
        part = (event.x - edge) / max(self.winfo_width() - 2 * edge, 1)
        steps = round(min(max(part, 0), 1) * (self.high - self.low) / self.step)
        value = min(self.low + steps * self.step, self.high)
        # Keep whole numbers whole: settings.json needs 480, not 480.0
        self.value = round(value, 1) if isinstance(self.step, float) else value
        self.draw()
        self.changed()

    def draw(self):
        edge, middle, thick = px(8), px(12), px(4)
        width = self.winfo_width()
        x = edge + (width - 2 * edge) * (self.value - self.low) / (self.high - self.low)
        self.delete("all")
        self.create_line(edge, middle, width - edge, middle, fill="#4A4A4A", width=thick, capstyle="round")
        self.create_line(edge, middle, x, middle, fill=ORANGE, width=thick, capstyle="round")
        self.create_image(x, middle, image=dot(TEXT, 16, 0))


class ScrollBar(ttk.Scrollbar):
    """A thin scroll bar at the right edge. It is visible only when it is needed."""

    def __init__(self, widget):
        super().__init__(widget.master, command=widget.yview, style="Thin.Vertical.TScrollbar", takefocus=0)
        widget.configure(yscrollcommand=self.set)

    def set(self, first, last):
        super().set(first, last)
        if float(first) <= 0 and float(last) >= 1:
            self.place_forget()
        else:
            self.place(relx=1, rely=0, relheight=1, anchor="ne")


class ScrollArea(tk.Frame):
    """A page part that can scroll. Put widgets in .inside"""

    def __init__(self, parent):
        super().__init__(parent, bg=BACK)
        self.canvas = tk.Canvas(self, bg=BACK, highlightthickness=0, takefocus=0)
        ScrollBar(self.canvas)
        self.canvas.pack(side="left", fill="both", expand=True)
        self.inside = tk.Frame(self.canvas, bg=BACK)
        self.window = self.canvas.create_window(0, 0, window=self.inside, anchor="nw")
        self.inside.bind("<Configure>", self.fit)
        self.canvas.bind("<Configure>", self.fit)

    def fit(self, event=None):
        # At least as high as the window, so a short page cannot scroll
        height = max(self.inside.winfo_reqheight(), self.canvas.winfo_height())
        self.canvas.itemconfigure(self.window, width=self.canvas.winfo_width())
        self.canvas.configure(scrollregion=(0, 0, 0, height))

    def wheel(self, event):
        self.canvas.yview_scroll(-1 if event.delta > 0 else 1, "units")
