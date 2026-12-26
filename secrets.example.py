# Copy this file to upload_to_pico/secrets.py and fill in your own WiFi networks.
# If none connect, the Pico W falls back to its own hotspot: http://192.168.4.1

WIFI_NETWORKS = (
    ("YourWiFiName", "YourWiFiPassword"),
    # ("SecondNetwork", "SecondPassword"),
)

AP_SSID = "HeartLED"
AP_PASSWORD = "heartled123"   # Minimum 8 characters for WPA2
