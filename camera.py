import sys

import cv2


class CameraError(Exception):
    """The camera is missing, or it stopped sending pictures."""


class Camera:
    """Opens one camera and reads frames from it."""

    # How many times to try before we say that the camera does not work
    TRIES = 5

    def __init__(self, number=0):
        # On Windows, DirectShow opens a webcam much faster than the default
        if sys.platform == "win32":
            self.video = cv2.VideoCapture(number, cv2.CAP_DSHOW)
        else:
            self.video = cv2.VideoCapture(number)

        # Some cameras "open" but never send a picture, so read one frame too
        try:
            if not self.video.isOpened():
                raise CameraError("Camera not found")
            self.read_frame()
        except CameraError:
            self.release()
            raise CameraError("Camera not found")

    def read_frame(self):
        """Return one picture, flipped so it works like a mirror."""
        for attempt in range(self.TRIES):
            success, frame = self.video.read()
            if success:
                # After this flip, a thumb that points to the user's right
                # also points to the right side of the picture
                return cv2.flip(frame, 1)

        raise CameraError("The camera stopped sending pictures")

    def release(self):
        # Free the camera, so other programs can use it
        self.video.release()
