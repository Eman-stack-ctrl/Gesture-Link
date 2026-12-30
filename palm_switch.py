"""Start and pause the control with open palms.

Two open palms start or resume, one open palm pauses.
The camera stays on while paused, or it could not see the palm.
"""


class PalmSwitch:
    # How many seconds one palm or two palms must be held
    HOLD = {1: 0.8, 2: 0.6}
    # After a start, all palms must be gone this long before one palm can pause.
    # Two hands never go down at exactly the same time.
    RELEASE = 0.5

    def __init__(self, active):
        self.active = active
        self.ready = True
        self.recent = []
        self.palms = 0
        self.since = 0

    def update(self, palms, now):
        """palms is 0, 1 or 2 for one frame. Returns "start", "pause" or "none"."""
        # Change the number only when 3 of the last 5 frames agree
        self.recent.append(palms)
        del self.recent[:-5]
        if palms != self.palms and self.recent.count(palms) >= 3:
            self.palms = palms
            self.since = now

        held = now - self.since
        if self.palms == 0:
            if held >= self.RELEASE:
                self.ready = True
        elif held >= self.HOLD[self.palms]:
            if self.palms == 1 and self.active and self.ready:
                self.active = False
                return "pause"
            if self.palms == 2 and not self.active:
                self.active = True
                self.ready = False
                return "start"
        return "none"

    def progress(self, now):
        """How long the palms are held, from 0 to 1."""
        if self.palms == 0:
            return 0
        return min((now - self.since) / self.HOLD[self.palms], 1)
