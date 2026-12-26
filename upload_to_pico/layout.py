"""Physical layout metadata for the 6-lane HeartLED circuit (43 LEDs total).

Lanes are indexed 0..5 (matching Lane 1..6 from left to right on the heart):
  Lane 1 (index 0, GPIO 0): 9 LEDs  -> outer left   [3 bottom + 3 side + 2 top + 1 top-center]
  Lane 2 (index 1, GPIO 1): 6 LEDs  -> middle left  [3 bottom + 3 upper]
  Lane 3 (index 2, GPIO 2): 7 LEDs  -> inner left   [2 bottom + 1 angled + 4 side of ring]
  Lane 4 (index 3, GPIO 3): 7 LEDs  -> inner right  [2 bottom + 2 angled + 3 side of ring]
  Lane 5 (index 4, GPIO 4): 6 LEDs  -> middle right [3 bottom + 3 upper]
  Lane 6 (index 5, GPIO 5): 8 LEDs  -> outer right  [3 bottom + 3 side + 2 top]

Within each lane, LED index 0 is assumed to be at the bottom tip of the heart,
increasing upward along the strip (override via LANE_REVERSED in config.py).
"""

# Symmetry pairs (left_lane_idx, right_lane_idx)
SYMMETRY_PAIRS = (
    (0, 5),  # Outer ring:  Lane 1 (9) <-> Lane 6 (8)  [extra top-center LED is Lane 1, idx 8]
    (1, 4),  # Middle ring: Lane 2 (6) <-> Lane 5 (6)
    (2, 3),  # Inner ring:  Lane 3 (7) <-> Lane 4 (7)
)

# Extra center-top LED right above the touch sensor post
TOP_CENTER_LED = (0, 8)  # (lane_idx, led_idx)

# Approximate segment breakdown per lane (from bottom to top) for reference
LANE_SEGMENTS = (
    (3, 3, 2, 1),  # Lane 1 (outer left,  9 LEDs)
    (3, 3),        # Lane 2 (middle left, 6 LEDs)
    (2, 1, 4),     # Lane 3 (inner left,  7 LEDs)
    (2, 2, 3),     # Lane 4 (inner right, 7 LEDs)
    (3, 3),        # Lane 5 (middle right, 6 LEDs)
    (3, 3, 2),     # Lane 6 (outer right, 8 LEDs)
)
