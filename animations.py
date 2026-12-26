"""Cozy animation routines for HeartLED.

Each animation takes (leds, t_s, state) where:
  - leds:  HeartLEDs instance
  - t_s:   elapsed time in seconds (float)
  - state: dict containing color, brightness, speed, power, pomodoro, etc.
"""

import math
import layout


def _clamp01(x):
    if x < 0.0:
        return 0.0
    if x > 1.0:
        return 1.0
    return x


def _gamma(level):
    """Apply perceptual gamma curve (2.2) so fades look smooth to the eye."""
    return _clamp01(level) ** 2.2


def _lerp(a, b, t):
    return a + (b - a) * t


def _lerp_color(c1, c2, t):
    t = _clamp01(t)
    return (
        int(_lerp(c1[0], c2[0], t)),
        int(_lerp(c1[1], c2[1], t)),
        int(_lerp(c1[2], c2[2], t)),
    )


def _pulse(phase, center, width):
    """Soft bell-shaped pulse centered at `center` within a 0..1 cycle."""
    d = (phase - center) / width
    return math.exp(-(d * d))


def breathe(leds, t_s, state):
    """Calm, slow sinusoidal breathing animation across the whole heart."""
    period = max(0.8, state["breathe_period"] / max(0.1, state["speed"]))
    wave = 0.5 * (1.0 - math.cos(2.0 * math.pi * t_s / period))
    floor = state["breathe_min"]
    curved = _gamma(floor + (1.0 - floor) * wave)
    leds.fill_all(state["color"], brightness=state["brightness"] * curved)


def heartbeat(leds, t_s, state):
    """Calm, soft double-pulse (lub-dub) radiating from inner to outer rings."""
    speed = max(0.1, state["speed"])
    period = max(0.8, state["heartbeat_period"] / speed)
    base_phase = (t_s / period) % 1.0
    color = state["color"]
    max_b = state["brightness"]

    ring_depths = (2, 1, 0, 0, 1, 2)
    for lane_idx, depth in enumerate(ring_depths):
        p = (base_phase - depth * 0.055) % 1.0
        lub = _pulse(p, 0.16, 0.068)
        dub = 0.68 * _pulse(p, 0.34, 0.062)
        level = 0.06 + 0.94 * _clamp01(lub + dub)
        leds.fill_lane(lane_idx, color, brightness=max_b * _gamma(level))


def candle(leds, t_s, state):
    """Warm flickering candlelight for a cozy bedside/table glow."""
    speed = max(0.1, state["speed"])
    t = t_s * speed
    max_b = state["brightness"]
    deep_amber = (255, 72, 14)
    warm_gold = (255, 148, 52)

    for lane_idx, count in enumerate(leds.counts):
        for i in range(count):
            seed = lane_idx * 7.3 + i * 2.9
            w1 = math.sin(t * 2.1 + seed)
            w2 = math.sin(t * 5.3 + seed * 1.7)
            w3 = math.sin(t * 9.7 + seed * 0.6)
            flicker = 0.5 + 0.25 * w1 + 0.15 * w2 + 0.10 * w3
            height = i / max(1, count - 1)
            mix = _clamp01(0.25 + 0.55 * flicker + 0.20 * height)
            col = _lerp_color(deep_amber, warm_gold, mix)
            level = 0.38 + 0.62 * _clamp01(flicker)
            leds.set_pixel(lane_idx, i, col, brightness=max_b * _gamma(level))


def sunset(leds, t_s, state):
    """Slow drifting vertical gradient from rose -> coral -> warm peach."""
    speed = max(0.1, state["speed"])
    t = t_s * 0.22 * speed
    max_b = state["brightness"]
    palette = (
        (210, 28, 95),   # Deep rose
        (255, 65, 105),  # Soft pink
        (255, 110, 60),  # Coral
        (255, 170, 90),  # Warm peach
    )
    n_pal = len(palette)

    for lane_idx, count in enumerate(leds.counts):
        for i in range(count):
            height = i / max(1, count - 1)
            pos = (height * 0.85 + t + lane_idx * 0.04) % 1.0
            scaled = pos * n_pal
            idx0 = int(scaled) % n_pal
            idx1 = (idx0 + 1) % n_pal
            frac = scaled - int(scaled)
            col = _lerp_color(palette[idx0], palette[idx1], frac)
            leds.set_pixel(lane_idx, i, col, brightness=max_b * 0.85)


def ripple(leds, t_s, state):
    """Gentle symmetrical glow rippling outward from the center ring."""
    speed = max(0.1, state["speed"])
    t = t_s * 1.2 * speed
    color = state["color"]
    max_b = state["brightness"]

    for left_idx, right_idx in layout.SYMMETRY_PAIRS:
        ring = 2 - min(left_idx, 5 - left_idx)  # inner=0, middle=1, outer=2
        for lane_idx in (left_idx, right_idx):
            count = leds.counts[lane_idx]
            for i in range(count):
                height = i / max(1, count - 1)
                wave = 0.5 + 0.5 * math.sin(t - ring * 1.15 - height * 1.6)
                level = 0.12 + 0.88 * wave
                leds.set_pixel(lane_idx, i, color, brightness=max_b * _gamma(level))


def aurora(leds, t_s, state):
    """Calm slow-drifting pastel blend of pink, lavender, and soft peach."""
    speed = max(0.1, state["speed"])
    t = t_s * 0.32 * speed
    max_b = state["brightness"]
    pink = (255, 55, 130)
    lavender = (165, 80, 255)
    peach = (255, 135, 95)

    for lane_idx, count in enumerate(leds.counts):
        for i in range(count):
            height = i / max(1, count - 1)
            w1 = 0.5 + 0.5 * math.sin(t + lane_idx * 0.75 + height * 1.2)
            w2 = 0.5 + 0.5 * math.sin(t * 0.7 - lane_idx * 0.5 + height * 2.1)
            col = _lerp_color(pink, lavender, w1)
            col = _lerp_color(col, peach, w2 * 0.45)
            shimmer = 0.65 + 0.35 * (0.5 + 0.5 * math.sin(t * 1.3 + i * 0.9))
            leds.set_pixel(lane_idx, i, col, brightness=max_b * _gamma(shimmer))


def solid(leds, t_s, state):
    """Static solid color across the whole heart."""
    leds.fill_all(state["color"], brightness=state["brightness"])


def pomodoro(leds, t_s, state):
    """Visual Pomodoro lamp.

    - Focus: calm vertical fill rising from bottom to top as progress completes.
    - Break: calm soft mint-teal breathing glow to rest your eyes.
    - Idle:  gentle warm peach-pink breathing waiting for Start.
    - Transition: 3 soft cozy pulses when switching Focus <-> Break.
    """
    max_b = state["brightness"]
    pomo = state.get("pomodoro_info")
    if not pomo:
        breathe(leds, t_s, state)
        return

    phase = pomo["phase"]
    progress = _clamp01(pomo["progress"])
    alert = pomo["alert"]

    if alert > 0.0:
        wave = 0.5 + 0.5 * math.sin(t_s * 10.0)
        col = (100, 255, 200) if phase == "break" else (255, 130, 60)
        leds.fill_all(col, brightness=max_b * _gamma(0.2 + 0.8 * wave))
        return

    if phase == "idle":
        wave = 0.5 * (1.0 - math.cos(2.0 * math.pi * t_s / 6.0))
        leds.fill_all((255, 120, 140), brightness=max_b * _gamma(0.08 + 0.45 * wave))
        return

    if phase == "break":
        wave = 0.5 * (1.0 - math.cos(2.0 * math.pi * t_s / 5.5))
        col = _lerp_color((60, 210, 190), (140, 180, 255), wave)
        leds.fill_all(col, brightness=max_b * _gamma(0.18 + 0.62 * wave))
        return

    # Focus phase: bottom-to-top cozy progress fill
    done_col = (255, 70, 55)     # Warm focus coral-red
    todo_col = (255, 150, 95)    # Soft warm amber glow for remaining height
    gentle = 0.82 + 0.18 * (0.5 * (1.0 - math.cos(2.0 * math.pi * t_s / 5.2)))
    if not pomo["running"]:
        # Slightly slower dimmed pulse when paused
        gentle = 0.25 + 0.35 * (0.5 * (1.0 - math.cos(2.0 * math.pi * t_s / 3.5)))

    for lane_idx, count in enumerate(leds.counts):
        for i in range(count):
            height = i / max(1, count - 1)
            if height <= progress:
                leds.set_pixel(lane_idx, i, done_col, brightness=max_b * _gamma(gentle))
            else:
                # Subtle dim remaining background so the heart keeps its shape
                leds.set_pixel(lane_idx, i, todo_col, brightness=max_b * 0.10 * gentle)


def off(leds, t_s, state):
    """Turn all LEDs off (keeps touch tap rotation working cleanly)."""
    leds.clear(show=False)


# Registry makes it easy to add modes later or expose them over WiFi UI
ANIMATIONS = {
    "breathe": breathe,
    "heartbeat": heartbeat,
    "candle": candle,
    "sunset": sunset,
    "ripple": ripple,
    "aurora": aurora,
    "solid": solid,
    "pomodoro": pomodoro,
    "off": off,
}
