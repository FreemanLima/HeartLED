"""Non-blocking Pomodoro timer for HeartLED."""

import time


class PomodoroTimer:
    def __init__(self, focus_min=25, break_min=5):
        self.focus_s = max(60, int(focus_min * 60))
        self.break_s = max(60, int(break_min * 60))
        self.phase = "idle"       # "idle", "focus", "break"
        self.running = False
        self.remaining_s = self.focus_s
        self.cycles = 0
        self._last_ms = time.ticks_ms()
        self._alert_until_ms = None

    def configure(self, focus_min=None, break_min=None):
        if focus_min is not None:
            new_s = max(60, min(120 * 60, int(float(focus_min) * 60)))
            if new_s != self.focus_s:
                self.focus_s = new_s
                if self.phase == "idle" or (self.phase == "focus" and not self.running):
                    self.remaining_s = new_s
        if break_min is not None:
            new_s = max(60, min(60 * 60, int(float(break_min) * 60)))
            if new_s != self.break_s:
                self.break_s = new_s
                if self.phase == "break" and not self.running:
                    self.remaining_s = new_s

    def start(self):
        if self.phase == "idle":
            self.phase = "focus"
            self.remaining_s = self.focus_s
        self.running = True
        self._last_ms = time.ticks_ms()

    def pause(self):
        self.update()
        self.running = False

    def reset(self):
        self.phase = "idle"
        self.running = False
        self.remaining_s = self.focus_s
        self._alert_until_ms = None

    def skip(self, completed=False):
        if self.phase == "focus":
            if completed:
                self.cycles += 1
            self.phase = "break"
            self.remaining_s = self.break_s
        else:
            self.phase = "focus"
            self.remaining_s = self.focus_s
        self._last_ms = time.ticks_ms()
        self._alert_until_ms = time.ticks_add(time.ticks_ms(), 2400)

    def update(self):
        now = time.ticks_ms()
        dt = time.ticks_diff(now, self._last_ms) / 1000.0
        self._last_ms = now

        if not self.running or self.phase == "idle":
            return

        self.remaining_s -= dt
        if self.remaining_s <= 0:
            self.skip(completed=True)

    def info(self):
        total = self.break_s if self.phase == "break" else self.focus_s
        rem = max(0, self.remaining_s)
        progress = 0.0 if self.phase == "idle" else 1.0 - (rem / max(1, total))
        alert_ms = 0
        if self._alert_until_ms is not None:
            alert_ms = time.ticks_diff(self._alert_until_ms, time.ticks_ms())
            if alert_ms <= 0:
                self._alert_until_ms = None
                alert_ms = 0
        return {
            "phase": self.phase,
            "running": self.running,
            "remaining_s": int(rem),
            "focus_min": self.focus_s // 60,
            "break_min": self.break_s // 60,
            "progress": round(progress, 3),
            "cycles": self.cycles,
            "alert": max(0.0, alert_ms / 2400.0) if alert_ms > 0 else 0.0,
        }
