"""The splash screen: the first thing in the window while the libraries load.

MediaPipe, Pandas and Matplotlib need a few seconds. They are loaded in a
second thread, so the orange line can keep moving.
"""
import importlib
import os
import threading
import time
import tkinter as tk

import theme
from theme import BACK, LINE, ORANGE, SOFT, TEXT, px


class Splash:
    BAR = 180    # length of the grey line
    PART = 72    # length of the orange part that moves on it
    SECONDS = 1.1  # time to move from one side to the other

    def __init__(self):
        theme.prepare_windows()
        self.root = tk.Tk()
        self.root.withdraw()  # hidden until the splash screen is in place
        theme.setup(self.root)
        self.root.title("GestureLink")
        self.root.configure(bg=BACK)
        self.root.iconphoto(True, theme.logo(64, background=True), theme.logo(32, background=True))
        self.root.protocol("WM_DELETE_WINDOW", self.root.quit)

        self.title = "Loading hand recognition"
        self.text = "This takes a few seconds the first time."
        self.module = None
        self.error = None
        self.started = time.monotonic()

        # The canvas covers the whole window
        self.cover = tk.Canvas(self.root, bg=BACK, highlightthickness=0, takefocus=0)
        self.cover.place(relwidth=1, relheight=1)
        self.cover.bind("<Configure>", lambda event: self.draw())
        self.place_window()

    def place_window(self):
        """Open in the middle of the screen, with space for the taskbar."""
        screen_width, screen_height = self.root.winfo_screenwidth(), self.root.winfo_screenheight()
        width = min(px(1280), screen_width - px(60))
        height = min(px(820), screen_height - px(110))
        self.root.minsize(min(px(940), width), min(px(600), height))
        self.root.geometry("%dx%d+%d+%d" % (width, height, (screen_width - width) // 2,
                                            max((screen_height - height) // 2 - px(30), 0)))
        self.root.update()
        theme.dark_title_bar(self.root)
        self.root.deiconify()
        self.root.update()
        self.draw()

    # ---- Drawing ----

    def draw(self):
        """Logo, title, text and line, in the middle of the window."""
        self.cover.delete("all")
        middle = self.cover.winfo_width() // 2
        top = self.cover.winfo_height() // 2 - px(83)
        self.cover.create_image(middle, top + px(30), image=theme.logo(60))
        self.cover.create_text(middle, top + px(95), text=self.title, fill=TEXT,
                               font=self.font("Archivo Title", 21, "bold"))
        self.cover.create_text(middle, top + px(116), text=self.text, fill=SOFT, anchor="n", justify="center",
                               width=px(500), font=self.font("Archivo Text", 15, "normal"))
        self.left, self.line_top = middle - px(self.BAR) // 2, top + px(162)
        if self.error is None:
            self.cover.create_rectangle(self.left, self.line_top, self.left + px(self.BAR),
                                        self.line_top + px(3), fill=LINE, width=0)
            self.cover.create_rectangle(0, 0, 0, 0, fill=ORANGE, width=0, tags="part")
            self.move_line()

    def font(self, name, size, other):
        # Without our own font, use the normal font of the window
        from tkinter import font as fonts
        return (name, -px(size)) if name in fonts.families(self.root) else theme.font(size, other)

    def move_line(self):
        # way goes 0 > 1 > 0 > 1. It is slow at both ends and fast in the middle.
        way = (time.monotonic() - self.started) / self.SECONDS % 2
        way = min(way, 2 - way)
        way = way * way * (3 - 2 * way)
        x = self.left + px(self.BAR - self.PART) * way
        self.cover.coords("part", x, self.line_top, x + px(self.PART), self.line_top + px(3))

    # ---- Loading ----

    def load(self, name):
        """Show the splash screen until the module is loaded. None means it failed or was closed."""
        self.thread = threading.Thread(target=self.load_module, args=(name,), daemon=True)
        self.thread.start()
        self.root.after(15, self.wait)
        self.root.mainloop()
        if self.module is None:
            self.root.destroy()
            if self.thread.is_alive():
                os._exit(0)  # closed while loading: do not wait for the libraries
        return self.module

    def load_module(self, name):
        # Runs in the second thread, so it must not touch the window
        try:
            self.module = importlib.import_module(name)
        except Exception as error:
            self.error = error

    def wait(self):
        """Move the line, and look if the second thread is ready."""
        if self.module is not None:
            self.root.quit()
        elif self.error is not None:
            self.title = "GestureLink could not start"
            self.text = (str(self.error) + '. Install the packages with "pip install -r requirements.txt", '
                         "then open GestureLink again.")
            self.draw()
        else:
            self.move_line()
            self.root.after(15, self.wait)

    def close(self):
        """The real window is ready behind the splash screen, so remove the cover."""
        tk.Misc.lift(self.cover)
        self.root.update()
        self.cover.destroy()
