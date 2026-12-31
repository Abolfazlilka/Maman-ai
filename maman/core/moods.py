from enum import IntEnum


class Mood(IntEnum):
    TEA, KNIT, LOOK, STERN, SLIPPER, BREAK, PROUD, SLEEP = range(8)


class Reactions:
    def __init__(self):
        self.streak = 0
        self.last = None
        self.encourage_until = 0
        self.welcome = True

    def observe(self, reason, now, hour):
        elapsed = 0 if self.last is None else now - self.last
        self.last = now
        if elapsed > 4:
            self.streak = 0
            self.encourage_until = 0
        if reason:
            self.welcome = False
            self.streak += min(elapsed, 1.5)
            if self.streak >= 90:
                return Mood.SLIPPER
            if self.streak >= 30:
                return Mood.STERN
            return Mood.LOOK
        if self.streak >= 5:
            self.encourage_until = now + 6
        self.streak = 0
        if self.welcome and now < 6:
            return Mood.TEA
        if now < self.encourage_until:
            return Mood.PROUD
        return Mood.SLEEP if hour >= 23 or hour < 6 else Mood.KNIT
