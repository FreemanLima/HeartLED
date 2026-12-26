"""Async WiFi + HTTP server for HeartLED on Raspberry Pi Pico W."""

import gc
import json
import time
import network

try:
    import asyncio
except ImportError:
    import uasyncio as asyncio

import config
import mdns
from web_ui import HTML_PAGE


def _status_label(code):
    return {
        0: "IDLE",
        1: "CONNECTING",
        2: "NO_IP",
        3: "GOT_IP",
        -1: "FAIL",
        -2: "NO_NET",
        -3: "WRONG_PASSWORD",
    }.get(code, str(code))


async def connect_wifi():
    """Scan and connect to the best available configured WiFi, or start AP."""
    networks = list(getattr(config, "WIFI_NETWORKS", ()))
    wlan = network.WLAN(network.STA_IF)
    ap = network.WLAN(network.AP_IF)

    # Ensure AP is off while trying STA mode (CYW43 chip quirk on Pico W)
    if ap.active():
        ap.active(False)
        await asyncio.sleep(0.3)

    if networks:
        if hasattr(network, "hostname"):
            try:
                network.hostname(getattr(config, "MDNS_HOSTNAME", "heartled"))
            except Exception:
                pass
        wlan.active(True)
        try:
            wlan.config(pm=0xA11140)
        except Exception:
            pass
        await asyncio.sleep(0.5)

        # Quick scan so we skip absent networks and prefer the strongest signal
        candidates = []
        try:
            seen = {}
            for entry in wlan.scan():
                ssid = entry[0].decode("utf-8", "ignore")
                rssi = entry[3]
                if ssid not in seen or rssi > seen[ssid]:
                    seen[ssid] = rssi
            available = [
                (seen[ssid], ssid, pwd)
                for ssid, pwd in networks
                if ssid in seen
            ]
            available.sort(reverse=True)
            candidates = [(ssid, pwd) for _, ssid, pwd in available]
            if candidates:
                print("Visible saved WiFi:", [c[0] for c in candidates])
            else:
                print("None of the saved SSIDs appeared in 2.4GHz scan")
        except Exception as exc:
            print("WiFi scan skipped:", exc)

        if not candidates:
            candidates = networks

        for ssid, pwd in candidates:
            print("Connecting to WiFi:", ssid)
            if wlan.isconnected():
                wlan.disconnect()
                await asyncio.sleep(0.3)
            wlan.connect(ssid, pwd)
            start = time.time()
            while (time.time() - start) < config.WIFI_CONNECT_TIMEOUT_S:
                status = wlan.status()
                if status == 3 or wlan.isconnected():
                    ip = wlan.ifconfig()[0]
                    print("WiFi connected to", ssid, "| Open: http://" + ip)
                    return ip
                if status < 0:
                    break
                await asyncio.sleep(0.4)
            print("Could not connect to", ssid, "| status:", _status_label(wlan.status()))

        # Fully disable STA before starting AP so CYW43 does not reject AP clients
        print("No saved WiFi connected, falling back to AP hotspot...")
        wlan.disconnect()
        wlan.active(False)
        await asyncio.sleep(0.6)

    ap.active(False)
    await asyncio.sleep(0.2)
    if config.AP_PASSWORD:
        ap.config(essid=config.AP_SSID, password=config.AP_PASSWORD)
    else:
        ap.config(essid=config.AP_SSID, security=0)
    ap.active(True)
    start = time.time()
    while not ap.active() and (time.time() - start) < 5:
        await asyncio.sleep(0.2)
    ip = ap.ifconfig()[0]
    print("Hotspot active! Connect to:", config.AP_SSID, "| password:", config.AP_PASSWORD)
    print("Then open: http://" + ip)
    return ip


async def _wait_until_offline():
    sta = network.WLAN(network.STA_IF)
    ap = network.WLAN(network.AP_IF)
    if ap.active():
        while True:
            await asyncio.sleep(getattr(config, "WIFI_RETRY_S", 180))
            if config.WIFI_NETWORKS:
                try:
                    stations = ap.status("stations")
                except Exception:
                    stations = ()
                if not stations:
                    return  # nobody is using the hotspot: try the saved WiFi again
    misses = 0
    while misses < 3:
        await asyncio.sleep(10)
        misses = 0 if sta.isconnected() else misses + 1


async def keep_online(handler):
    server = None
    try:
        while True:
            mdns_task = None
            try:
                ip = await connect_wifi()
                if server is None:
                    server = await asyncio.start_server(handler, "0.0.0.0", config.WEB_SERVER_PORT)
                    print("Web UI ready on port", config.WEB_SERVER_PORT)
                mdns_task = asyncio.create_task(mdns.serve(config.MDNS_HOSTNAME, ip))
                await _wait_until_offline()
            except asyncio.CancelledError:
                raise
            except Exception as exc:
                print("WiFi error:", exc)
                await asyncio.sleep(30)
            finally:
                if mdns_task is not None:
                    mdns_task.cancel()
    finally:
        if server is not None:
            server.close()


def _hex_to_rgb(val):
    if isinstance(val, (list, tuple)) and len(val) == 3:
        return tuple(max(0, min(255, int(c))) for c in val)
    if isinstance(val, str):
        s = val.strip().lstrip("#")
        if len(s) == 6:
            return (int(s[0:2], 16), int(s[2:4], 16), int(s[4:6], 16))
    return None


def _serialize_state(state, mode_order, pomo):
    return {
        "power": state["power"],
        "mode": state["mode"],
        "modes": list(mode_order),
        "color": list(state["color"]),
        "brightness": round(state["brightness"], 2),
        "speed": round(state["speed"], 2),
        "pomodoro": pomo.info(),
    }


async def _send_response(writer, status, content_type, body):
    if isinstance(body, str):
        body = body.encode("utf-8")
    header = (
        "HTTP/1.1 " + status + "\r\n"
        "Content-Type: " + content_type + "\r\n"
        "Content-Length: " + str(len(body)) + "\r\n"
        "Connection: close\r\n\r\n"
    ).encode("utf-8")
    writer.write(header)
    await writer.drain()
    # Send body in modest chunks to stay gentle on Pico W RAM
    chunk_size = 1024
    for i in range(0, len(body), chunk_size):
        writer.write(body[i : i + chunk_size])
        await writer.drain()


def make_handler(state, mode_order, pomo, on_power_off):
    async def handle_client(reader, writer):
        try:
            req_line = await asyncio.wait_for(reader.readline(), 10)
            if not req_line:
                await writer.aclose()
                return
            parts = req_line.decode("utf-8", "ignore").strip().split(" ")
            if len(parts) < 2:
                await writer.aclose()
                return
            method, path = parts[0], parts[1].split("?")[0]

            content_len = 0
            while True:
                line = await asyncio.wait_for(reader.readline(), 10)
                if not line or line == b"\r\n":
                    break
                lower = line.lower()
                if lower.startswith(b"content-length:"):
                    try:
                        content_len = int(line.split(b":")[1].strip())
                    except ValueError:
                        content_len = 0

            body_raw = b""
            if content_len > 0:
                body_raw = await asyncio.wait_for(reader.readexactly(min(content_len, 2048)), 10)

            if method == "GET" and path == "/":
                await _send_response(writer, "200 OK", "text/html; charset=utf-8", HTML_PAGE)
            elif method == "GET" and path == "/api/state":
                data = json.dumps(_serialize_state(state, mode_order, pomo))
                await _send_response(writer, "200 OK", "application/json", data)
            elif method == "POST" and path == "/api/state":
                payload = json.loads(body_raw.decode("utf-8")) if body_raw else {}
                if not isinstance(payload, dict):
                    raise ValueError("invalid payload")
                if "power" in payload:
                    state["power"] = bool(payload["power"])
                    if not state["power"]:
                        on_power_off()
                    elif state["mode"] == "off" and "mode" not in payload:
                        state["mode"] = state["last_mode"]
                if "mode" in payload and payload["mode"] in mode_order:
                    state["mode"] = payload["mode"]
                    if state["mode"] == "off":
                        on_power_off()
                if "color" in payload:
                    rgb = _hex_to_rgb(payload["color"])
                    if rgb is not None:
                        state["color"] = rgb
                if "brightness" in payload:
                    state["brightness"] = max(0.05, min(1.0, float(payload["brightness"])))
                if "speed" in payload:
                    state["speed"] = max(0.4, min(2.5, float(payload["speed"])))
                data = json.dumps(_serialize_state(state, mode_order, pomo))
                await _send_response(writer, "200 OK", "application/json", data)
            elif method == "POST" and path == "/api/pomodoro":
                payload = json.loads(body_raw.decode("utf-8")) if body_raw else {}
                if not isinstance(payload, dict):
                    raise ValueError("invalid payload")
                pomo.configure(
                    focus_min=payload.get("focus_min"),
                    break_min=payload.get("break_min"),
                )
                action = payload.get("action")
                if action == "start":
                    pomo.start()
                    state["power"] = True
                    state["mode"] = "pomodoro"
                elif action == "pause":
                    pomo.pause()
                elif action == "reset":
                    pomo.reset()
                elif action == "skip":
                    pomo.skip()
                    state["power"] = True
                    state["mode"] = "pomodoro"
                data = json.dumps(_serialize_state(state, mode_order, pomo))
                await _send_response(writer, "200 OK", "application/json", data)
            else:
                await _send_response(writer, "404 Not Found", "text/plain", "Not found")
        except Exception as exc:
            print("HTTP error:", exc)
            if exc.__class__.__name__ != "TimeoutError":
                try:
                    await _send_response(writer, "400 Bad Request", "text/plain", "Bad request")
                except Exception:
                    pass
        finally:
            try:
                await writer.aclose()
            except Exception:
                pass
            gc.collect()

    return handle_client
