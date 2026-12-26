# HeartLED

A cozy, 3D-printed heart-shaped table lamp powered by a **Raspberry Pi Pico W** running **MicroPython**. It drives **43 addressable WS2812B/NeoPixel LEDs** across 6 lanes, features a capacitive touch sensor in the center, includes a built-in **Pomodoro timer**, and hosts a mobile-friendly **WiFi web remote** (`http://heartled.local`).

## Features

- **9 Cozy Modes** (cycle via touch sensor or web UI):
  - `breathe` — Slow, calm gamma-corrected breathing glow (`5.2s` cycle)
  - `heartbeat` — Soft double-pulse (*lub-dub*) radiating from inner to outer rings (`2.4s` cycle)
  - `candle` — Warm amber/gold flickering candlelight
  - `sunset` — Slow drifting vertical gradient (rose → pink → coral → peach)
  - `ripple` — Symmetrical shimmer waving outward from the center ring
  - `aurora` — Pastel blend of pink, lavender, and soft peach
  - `solid` — Steady ambient glow in any color
  - `pomodoro` — Visual Focus progress bar (bottom → top), calm mint-teal Break breathe, and soft transition pulses
  - `off` — Turns all LEDs off while staying in the tap rotation
- **Touch Controls (GPIO 6):**
  - **Short tap:** Cycle to the next mode (or wake from `off`)
  - **Long press (~0.75s):** Toggle power on/off
- **WiFi Web Remote & mDNS:**
  - Automatically scans saved **2.4 GHz** networks in `secrets.py` and connects to the strongest available signal
  - Falls back to its own WiFi hotspot (`HeartLED` / `http://192.168.4.1`) if no saved network is reachable
  - Announces **`http://heartled.local`** via `network.hostname()` + lightweight non-blocking mDNS responder
  - Controls power, mode, color (+ cozy preset swatches), brightness, animation speed, and Pomodoro Focus/Break timers

## Hardware Layout

All **43 LEDs** are wired as 6 NeoPixel/WS2812B lanes (left to right, index `0` at the bottom tip going upward):

| Lane | GPIO | LED Count | Segment Breakdown (bottom → top) | Role |
| :--- | :---: | :---: | :--- | :--- |
| **Lane 1** | `GP0` | `9` | `3` + `3` + `2` + `1` | Outer left + extra top-center LED |
| **Lane 2** | `GP1` | `6` | `3` + `3` | Middle left |
| **Lane 3** | `GP2` | `7` | `2` + `1` + `4` | Inner left |
| **Lane 4** | `GP3` | `7` | `2` + `2` + `3` | Inner right |
| **Lane 5** | `GP4` | `6` | `3` + `3` | Middle right |
| **Lane 6** | `GP5` | `8` | `3` + `3` + `2` | Outer right |

- **Touch sensor (TTP223 or similar):** `GP6` (active-HIGH, momentary by default — configurable via `TOUCH_ACTIVE_HIGH` in `config.py`).

> **Tip:** If any lane is wired from top to bottom instead of bottom to top, flip its entry in `LANE_REVERSED` inside `config.py`.

## Project Structure

```text
HeartLED/
├── upload_to_pico/         # Everything to upload to / on the Pico W
│   ├── main.py             # Async entry point (LED loop, touch handler, web server, mDNS)
│   ├── config.py           # Pins, lane counts, defaults, mode order, Pomodoro defaults
│   ├── layout.py           # Symmetry pairs, top-center LED, segment map
│   ├── heart_leds.py       # 6-lane NeoPixel hardware driver with brightness scaling
│   ├── animations.py       # All cozy lamp & Pomodoro animations
│   ├── pomodoro.py         # Non-blocking Pomodoro timer
│   ├── web_server.py       # Multi-WiFi scanner + AP fallback + async HTTP API
│   ├── web_ui.py           # Self-contained mobile-friendly dark web UI
│   ├── mdns.py             # Lightweight non-blocking mDNS responder (.local)
│   └── secrets.py          # Local WiFi credentials (gitignored, create from secrets.example.py)
├── deprecated/             # Archive for old/retired files not meant for the Pico W
├── secrets.example.py      # Template for WiFi credentials
├── README.md
└── .gitignore
```

## Setup & Upload (Pico W)

1. **Flash MicroPython** on your Raspberry Pi Pico W (select the **`Raspberry Pi Pico W`** variant so WiFi works).
   - In Thonny: **Tools → Options → Interpreter → Install or update MicroPython**.
2. **Configure WiFi credentials:**
   - Copy `secrets.example.py` to `upload_to_pico/secrets.py` and add your 2.4 GHz WiFi network(s).
   - `secrets.py` is gitignored so your passwords are never committed.
3. **Upload everything inside `upload_to_pico/`** to `/` on your Pico W:
   - In Thonny: **View → Files**, open the `upload_to_pico` folder, select all files (`Ctrl+A` or Shift-click), right-click → **Upload to /**.
4. **Power on or restart** the Pico W. It will auto-run `main.py`.
5. **Open the web remote** at `http://heartled.local` (or check the Thonny Shell for the exact `http://<ip>` address).

## HTTP API

| Endpoint | Method | Description |
| :--- | :---: | :--- |
| `/` | `GET` | Serves the mobile-friendly control page |
| `/api/state` | `GET` | Returns current lamp & Pomodoro state as JSON |
| `/api/state` | `POST` | Updates `power`, `mode`, `color` (`#rrggbb` or `[r, g, b]`), `brightness` (`0.05–1.0`), `speed` (`0.4–2.5`) |
| `/api/pomodoro` | `POST` | Runs `action` (`start`, `pause`, `skip`, `reset`) with optional `focus_min` and `break_min` |

## License

Personal hardware project — feel free to adapt it for your own Pico W LED build.
