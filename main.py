"""Main entry point for HeartLED on Raspberry Pi Pico W (MicroPython).

Controls all 6 LED lanes (GPIO 0..5) with cozy table-lamp animations,
a Pomodoro timer, touch controls on GPIO 6, and a WiFi web remote.

Touch sensor on GPIO 6:
  - Short tap: cycle to the next mode (includes "off")
  - Long press (~0.75s): toggle power on/off
"""

import time
import machine

try:
    import asyncio
except ImportError:
    import uasyncio as asyncio

import config
from heart_leds import HeartLEDs
from animations import ANIMATIONS
from pomodoro import PomodoroTimer
import web_server
import mdns


class TouchButton:
    """Debounced capacitive touch detector supporting short tap & long press."""

    def __init__(self, pin_num, active_high=True, debounce_ms=120, long_press_ms=750):
        pull = machine.Pin.PULL_DOWN if active_high else machine.Pin.PULL_UP
        self.pin = machine.Pin(pin_num, machine.Pin.IN, pull)
        self.active_high = active_high
        self.debounce_ms = debounce_ms
        self.long_press_ms = long_press_ms

        self._last_raw = self._is_pressed()
        self._last_change_ms = time.ticks_ms()
        self._press_start_ms = None
        self._long_fired = False

    def _is_pressed(self):
        val = self.pin.value()
        return bool(val) if self.active_high else not bool(val)

    def poll_event(self):
        """Return 'short', 'long', or None."""
        now = time.ticks_ms()
        raw = self._is_pressed()

        if raw != self._last_raw and time.ticks_diff(now, self._last_change_ms) >= self.debounce_ms:
            self._last_raw = raw
            self._last_change_ms = now

            if raw:
                self._press_start_ms = now
                self._long_fired = False
            else:
                was_short = self._press_start_ms is not None and not self._long_fired
                self._press_start_ms = None
                self._long_fired = False
                if was_short:
                    return "short"

        if (
            self._last_raw
            and not self._long_fired
            and self._press_start_ms is not None
            and time.ticks_diff(now, self._press_start_ms) >= self.long_press_ms
        ):
            self._long_fired = True
            return "long"

        return None


async def led_loop(leds, touch, state, mode_order, pomo):
    frame_ms = max(1, int(1000 / config.TARGET_FPS))
    start_ms = time.ticks_ms()

    while True:
        loop_start = time.ticks_ms()
        pomo.update()
        state["pomodoro_info"] = pomo.info()

        event = touch.poll_event()
        if event == "long":
            state["power"] = not state["power"]
            print("Power:", "ON" if state["power"] else "OFF")
            if not state["power"]:
                leds.clear(show=True)
        elif event == "short":
            if not state["power"]:
                state["power"] = True
                if state["mode"] == "off":
                    state["mode"] = mode_order[0]
                print("Power: ON | mode:", state["mode"])
            else:
                idx = mode_order.index(state["mode"]) if state["mode"] in mode_order else 0
                state["mode"] = mode_order[(idx + 1) % len(mode_order)]
                print("Mode:", state["mode"])
                if state["mode"] == "off":
                    leds.clear(show=True)

        if state["power"]:
            t_s = time.ticks_diff(loop_start, start_ms) / 1000.0
            anim = ANIMATIONS.get(state["mode"], ANIMATIONS["breathe"])
            anim(leds, t_s, state)
            leds.show()

        elapsed = time.ticks_diff(time.ticks_ms(), loop_start)
        remaining = frame_ms - elapsed
        await asyncio.sleep_ms(max(2, remaining))


async def run():
    leds = HeartLEDs(config.LANE_PINS, config.LANE_COUNTS, config.LANE_REVERSED)
    touch = TouchButton(
        config.TOUCH_PIN,
        active_high=config.TOUCH_ACTIVE_HIGH,
        debounce_ms=config.TOUCH_DEBOUNCE_MS,
        long_press_ms=config.TOUCH_LONG_PRESS_MS,
    )
    pomo = PomodoroTimer(config.POMODORO_FOCUS_MIN, config.POMODORO_BREAK_MIN)

    mode_order = [m for m in config.MODE_ORDER if m in ANIMATIONS]
    if not mode_order:
        mode_order = list(ANIMATIONS.keys())

    state = {
        "power": True,
        "mode": config.DEFAULT_MODE if config.DEFAULT_MODE in ANIMATIONS else mode_order[0],
        "color": config.DEFAULT_COLOR,
        "brightness": config.DEFAULT_BRIGHTNESS,
        "speed": 1.0,
        "breathe_period": config.BREATHE_PERIOD_S,
        "breathe_min": config.BREATHE_MIN,
        "heartbeat_period": config.HEARTBEAT_PERIOD_S,
        "pomodoro_info": pomo.info(),
    }

    server = None
    mdns_task = None
    if config.WEB_SERVER_ENABLED:
        ip = web_server.connect_wifi()
        handler = web_server.make_handler(
            state, mode_order, pomo, lambda: leds.clear(show=True)
        )
        server = await asyncio.start_server(handler, "0.0.0.0", config.WEB_SERVER_PORT)
        mdns_task = asyncio.create_task(mdns.serve(config.MDNS_HOSTNAME, ip))
        print("Web UI ready on port", config.WEB_SERVER_PORT)

    print("HeartLED started | mode:", state["mode"])
    try:
        await led_loop(leds, touch, state, mode_order, pomo)
    finally:
        if mdns_task is not None:
            mdns_task.cancel()
        if server is not None:
            server.close()
        leds.clear(show=True)


def main():
    try:
        asyncio.run(run())
    except KeyboardInterrupt:
        pass


if __name__ == "__main__":
    main()
