"""
ALOS — Hardware Bridge Protocol  (Week 8)
Defines every message type that can travel between the PC and the ESP32.

PC → ESP32 (outgoing):
    display   — show text on the ESP32 screen
    relay     — toggle a relay on/off
    led       — set RGB LED color
    ping      — keep-alive check

ESP32 → PC (incoming):
    button    — hardware button pressed
    sensor    — temperature / humidity / other sensor reading
    status    — device online/offline notification
    pong      — response to ping

Example JSON on the wire:
    {"type": "relay",   "id": 1, "state": true}
    {"type": "display", "text": "ALOS online", "color": "cyan"}
    {"type": "button",  "id": 2}
    {"type": "sensor",  "sensor_type": "temperature", "value": 24.5}
"""

import json
from typing import Any

# ── Outgoing message types (PC → ESP32) ──────────────────────────────────────

OUTGOING = {
    "display" : {"text": str},
    "relay"   : {"id": int, "state": bool},
    "led"     : {"r": int, "g": int, "b": int},
    "ping"    : {},
}

# ── Incoming message types (ESP32 → PC) ──────────────────────────────────────

INCOMING = {
    "button"  : {"id": int},
    "sensor"  : {"sensor_type": str, "value": float},
    "status"  : {"online": bool},
    "pong"    : {},
}

ALL_TYPES = {**OUTGOING, **INCOMING}


# ── Builder helpers ───────────────────────────────────────────────────────────

def build_display(text: str, color: str = "white") -> str:
    """Build a JSON 'display' message."""
    return json.dumps({"type": "display", "text": str(text), "color": color})


def build_relay(relay_id: int, state: bool) -> str:
    """Build a JSON 'relay' message. state=True means ON."""
    return json.dumps({"type": "relay", "id": int(relay_id), "state": bool(state)})


def build_led(r: int, g: int, b: int) -> str:
    """Build a JSON 'led' RGB message. Values 0-255."""
    return json.dumps({"type": "led",
                       "r": max(0, min(255, r)),
                       "g": max(0, min(255, g)),
                       "b": max(0, min(255, b))})


def build_ping() -> str:
    return json.dumps({"type": "ping"})


# ── Validator ─────────────────────────────────────────────────────────────────

class ProtocolError(ValueError):
    """Raised when a message violates the ALOS protocol schema."""


def validate(raw: str) -> dict:
    """
    Parse and validate a raw JSON string.
    Returns the message dict on success.
    Raises ProtocolError on any problem.
    """
    try:
        msg = json.loads(raw)
    except json.JSONDecodeError as e:
        raise ProtocolError(f"Invalid JSON: {e}") from e

    if not isinstance(msg, dict):
        raise ProtocolError("Message must be a JSON object.")

    msg_type = msg.get("type")
    if not msg_type:
        raise ProtocolError("Missing required field 'type'.")

    if msg_type not in ALL_TYPES:
        raise ProtocolError(f"Unknown message type: '{msg_type}'")

    schema = ALL_TYPES[msg_type]
    for field, expected_type in schema.items():
        if field not in msg:
            raise ProtocolError(f"'{msg_type}' message missing field '{field}'.")
        if not isinstance(msg[field], expected_type):
            raise ProtocolError(
                f"'{msg_type}.{field}' must be {expected_type.__name__}, "
                f"got {type(msg[field]).__name__}."
            )

    return msg


def parse(raw: str) -> dict | None:
    """
    Like validate() but returns None instead of raising on error.
    Useful for server handlers that want to ignore bad messages gracefully.
    """
    try:
        return validate(raw)
    except ProtocolError:
        return None
