"""Start GestureLink with:  python main.py"""
import sys


def main():
    print("Loading GestureLink. This takes a few seconds...")
    try:
        # Only Tkinter, OpenCV and NumPy are needed for the splash screen
        from splash import Splash
    except ImportError as error:
        sys.exit("A library is missing (" + str(error) + ").\n"
                 "Run this command first: pip install -r requirements.txt")

    splash = Splash()
    app_window = splash.load("app_window")
    if app_window is None:
        return  # the window was closed, or a library is missing

    app = app_window.AppWindow(splash.root)
    splash.close()
    app.run()


if __name__ == "__main__":
    main()
