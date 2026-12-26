# HeartLED configuration for Raspberry Pi Pico W (MicroPython)

# ---------------------------------------------------------------------------
# WiFi settings (credentials live in gitignored secrets.py)
# ---------------------------------------------------------------------------
# Copy secrets.example.py to secrets.py and add your WiFi networks.
# If none connect, the Pico W falls back to its own hotspot: http://192.168.4.1
try:
    import secrets as _secrets
    WIFI_NETWORKS = getattr(_secrets, "WIFI_NETWORKS", ())
    AP_SSID = getattr(_secrets, "AP_SSID", "HeartLED")
    AP_PASSWORD = getattr(_secrets, "AP_PASSWORD", "heartled123")
except Exception as exc:
    if not isinstance(exc, ImportError):
        print("Failed to load secrets.py:", exc)
    WIFI_NETWORKS = ()
    AP_SSID = "HeartLED"
    AP_PASSWORD = "heartled123"   # Minimum 8 characters for WPA2

WIFI_CONNECT_TIMEOUT_S = 10
WIFI_RETRY_S = 180

MDNS_HOSTNAME = "heartled"    # Accessible at http://heartled.local
WEB_SERVER_ENABLED = True
WEB_SERVER_PORT = 80

# ---------------------------------------------------------------------------
# Hardware pins & LED layout (left to right: Lane 1..6, total = 43)
# ---------------------------------------------------------------------------
LANE_PINS = (0, 1, 2, 3, 4, 5)
LANE_COUNTS = (9, 6, 7, 7, 6, 8)

# Set to True for any lane whose data enters from the TOP instead of the BOTTOM.
LANE_REVERSED = (False, False, False, False, False, False)

# Touch sensor (e.g. TTP223) on GPIO 6
TOUCH_PIN = 6
TOUCH_ACTIVE_HIGH = True   # True if pin goes HIGH when touched (default TTP223)
TOUCH_DEBOUNCE_MS = 120
TOUCH_LONG_PRESS_MS = 750  # Hold to toggle power on/off; short tap cycles modes

# ---------------------------------------------------------------------------
# Animations & defaults
# ---------------------------------------------------------------------------
# Curated order when cycling modes with a short tap (includes "off")
MODE_ORDER = (
    "breathe",
    "heartbeat",
    "candle",
    "sunset",
    "ripple",
    "aurora",
    "solid",
    "pomodoro",
    "off",
)

DEFAULT_MODE = "breathe"
DEFAULT_COLOR = (255, 40, 120)   # Warm/vibrant pink (R, G, B)
DEFAULT_BRIGHTNESS = 0.75        # Overall max brightness: 0.0 to 1.0
BREATHE_MIN = 0.05               # Dim floor during inhale/exhale (0.0 = fully off)
BREATHE_PERIOD_S = 5.2           # Calm, slower breath cycle (seconds)
HEARTBEAT_PERIOD_S = 2.4         # Calm, slower heartbeat cycle (seconds)

# Pomodoro defaults
POMODORO_FOCUS_MIN = 25
POMODORO_BREAK_MIN = 5

# Frame rate target for smooth animations
TARGET_FPS = 40
