"""Hardware driver wrapping all 6 NeoPixel / WS2812B LED lanes on Pico W."""

import machine
import neopixel


class HeartLEDs:
    def __init__(self, pins, counts, reversed_flags=None):
        if len(pins) != len(counts):
            raise ValueError("pins and counts must have the same length")

        self.pins = tuple(pins)
        self.counts = tuple(counts)
        self.total_leds = sum(self.counts)
        self.reversed = (
            tuple(reversed_flags)
            if reversed_flags is not None
            else (False,) * len(self.counts)
        )
        self.strips = [
            neopixel.NeoPixel(machine.Pin(pin), count)
            for pin, count in zip(self.pins, self.counts)
        ]

    @staticmethod
    def _scale(color, brightness):
        b = max(0.0, min(1.0, brightness))
        return (
            int(color[0] * b),
            int(color[1] * b),
            int(color[2] * b),
        )

    def _map_index(self, lane_idx, led_idx):
        if self.reversed[lane_idx]:
            return self.counts[lane_idx] - 1 - led_idx
        return led_idx

    def set_pixel(self, lane_idx, led_idx, color, brightness=1.0):
        idx = self._map_index(lane_idx, led_idx)
        self.strips[lane_idx][idx] = self._scale(color, brightness)

    def fill_lane(self, lane_idx, color, brightness=1.0):
        c = self._scale(color, brightness)
        self.strips[lane_idx].fill(c)

    def fill_all(self, color, brightness=1.0):
        c = self._scale(color, brightness)
        for strip in self.strips:
            strip.fill(c)

    def clear(self, show=True):
        for strip in self.strips:
            strip.fill((0, 0, 0))
        if show:
            self.show()

    def show(self):
        for strip in self.strips:
            strip.write()
