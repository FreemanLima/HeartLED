"""Tiny non-blocking mDNS responder for MicroPython on Raspberry Pi Pico W.

Answers IPv4 'A' queries for `<hostname>.local` (e.g. heartled.local)
on multicast 224.0.0.251:5353 so you don't need to know the IP address.
"""

import socket
import struct

try:
    import asyncio
except ImportError:
    import uasyncio as asyncio

_MDNS_ADDR = "224.0.0.251"
_MDNS_PORT = 5353
_active_sock = None


def _ip_bytes(ip_str):
    return bytes(int(part) for part in ip_str.split("."))


def _encode_name(name):
    out = bytearray()
    for label in name.strip(".").split("."):
        b = label.encode("ascii")
        out.append(len(b))
        out.extend(b)
    out.append(0)
    return bytes(out)


def _decode_name(data, offset):
    labels = []
    pos = offset
    end_pos = None
    jumps = 0
    while pos < len(data) and jumps < 10:
        length = data[pos]
        if length == 0:
            if end_pos is None:
                end_pos = pos + 1
            break
        if (length & 0xC0) == 0xC0:
            if pos + 1 >= len(data):
                return None, len(data)
            if end_pos is None:
                end_pos = pos + 2
            pos = ((length & 0x3F) << 8) | data[pos + 1]
            jumps += 1
            continue
        pos += 1
        if pos + length > len(data):
            return None, len(data)
        labels.append(data[pos : pos + length].decode("ascii", "ignore"))
        pos += length
    if end_pos is None:
        end_pos = pos
    return ".".join(labels).lower(), end_pos


def _build_response(target_fqdn, ip_str, tx_id=0):
    # DNS header: ID, Flags (0x8400 = response + authoritative), QD=0, AN=1, NS=0, AR=0
    header = struct.pack("!HHHHHH", tx_id, 0x8400, 0, 1, 0, 0)
    name = _encode_name(target_fqdn)
    # TYPE=A (1), CLASS=IN+cache-flush (0x8001), TTL=120s, RDLENGTH=4
    rdata = _ip_bytes(ip_str)
    answer = name + struct.pack("!HHIH", 1, 0x8001, 120, len(rdata)) + rdata
    return header + answer


def _query_matches(packet, target_fqdn):
    if len(packet) < 12:
        return False
    # Ignore responses (QR bit set)
    if packet[2] & 0x80:
        return False
    qdcount = struct.unpack("!H", packet[4:6])[0]
    offset = 12
    for _ in range(qdcount):
        qname, offset = _decode_name(packet, offset)
        if qname is None or offset + 4 > len(packet):
            return False
        qtype, _qclass = struct.unpack("!HH", packet[offset : offset + 4])
        offset += 4
        if qname == target_fqdn and qtype in (1, 255):
            return True
    return False


async def serve(hostname, ip_str):
    """Run the mDNS responder asynchronously until cancelled."""
    global _active_sock
    if _active_sock is not None:
        try:
            _active_sock.close()
        except Exception:
            pass
        _active_sock = None

    target = (hostname.strip().lower().rstrip(".") + ".local")
    sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    sock.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
    try:
        sock.bind(("", _MDNS_PORT))
        mreq = _ip_bytes(_MDNS_ADDR) + b"\x00\x00\x00\x00"
        sock.setsockopt(socket.IPPROTO_IP, socket.IP_ADD_MEMBERSHIP, mreq)
        sock.setblocking(False)
        _active_sock = sock
    except OSError as exc:
        sock.close()
        if exc.args and exc.args[0] == 98:
            # Port 5353 already bound (often lwIP built-in mDNS or soft-reboot)
            print("mDNS port busy (firmware mDNS may already handle http://" + target + ")")
        else:
            print("mDNS disabled:", exc)
        return
    except Exception as exc:
        print("mDNS disabled:", exc)
        sock.close()
        return

    response = _build_response(target, ip_str)
    print("mDNS active! Open: http://" + target)

    # Send a couple of startup announcements so devices cache it quickly
    try:
        sock.sendto(response, (_MDNS_ADDR, _MDNS_PORT))
    except Exception:
        pass

    try:
        while True:
            try:
                data, addr = sock.recvfrom(512)
                if _query_matches(data, target):
                    # Reply to multicast group per RFC 6762 (and sender port if non-5353)
                    sock.sendto(response, (_MDNS_ADDR, _MDNS_PORT))
                    if addr[1] != _MDNS_PORT:
                        sock.sendto(response, addr)
            except OSError:
                pass
            except Exception:
                pass
            await asyncio.sleep_ms(50)
    finally:
        sock.close()
        if _active_sock is sock:
            _active_sock = None
