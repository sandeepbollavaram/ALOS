"""
ALOS — Week 9 Tests: ESP32 Integration
Tests the PC-side messages sent to/from a real or mock ESP32.

These tests verify:
  1. Smart home handler correctly drives the bridge
  2. Protocol builds all message types used by the ESP32 firmware
  3. SmartHomeHandler.set_bridge() injects bridge post-construction
  4. Router.set_bridge() propagates to SmartHomeHandler
"""

import asyncio
import json
import threading
import time
import pytest

from hardware_bridge.protocol import (
    build_display, build_relay, build_led, build_ping,
    validate, parse, ProtocolError,
)
from core.handlers.smart_home_handler import SmartHomeHandler, _parse_command
from core.router import IntentRouter


# ── Helpers ───────────────────────────────────────────────────────────────────

class MockBridge:
    """Simulates ALOSHardwareBridge with a message log."""
    def __init__(self, clients=1):
        self._clients = clients
        self.sent = []

    @property
    def client_count(self):
        return self._clients

    def send_relay(self, relay_id, state):
        self.sent.append({"type": "relay", "id": relay_id, "state": state})

    def send_display(self, text, color="white"):
        self.sent.append({"type": "display", "text": text, "color": color})

    def send_led(self, r, g, b):
        self.sent.append({"type": "led", "r": r, "g": g, "b": b})

    def send_ping(self):
        self.sent.append({"type": "ping"})


# ── Word-boundary parsing ─────────────────────────────────────────────────────

def test_parse_turn_on_light():
    action, device = _parse_command("Turn on the light")
    assert action == "on"
    assert device == "light"

def test_parse_turn_off_fan():
    action, device = _parse_command("Turn off the fan")
    assert action == "off"
    assert device == "fan"

def test_parse_conditioning_no_false_on():
    """'conditioning' must NOT trigger action='on' via the \bon\b regex."""
    action, device = _parse_command("the air conditioning is running")
    # "on" in "conditi**on**ing" is not a whole word — word-boundary check prevents false match
    # No explicit on/off phrase → action stays "unknown"
    assert action == "unknown"

def test_parse_ac_word_detected():
    """'AC' as a standalone word should map to device 'ac'."""
    action, device = _parse_command("turn on the AC please")
    assert device == "ac"

def test_parse_ac_on():
    action, device = _parse_command("Turn on the AC")
    assert action == "on"
    assert device == "ac"

def test_parse_dim_lamp():
    action, device = _parse_command("Dim the lamp please")
    assert action == "dim"
    assert device == "lamp"

def test_parse_lights_off_phrase():
    action, device = _parse_command("lights off")
    assert action == "off"
    assert device in ("light", "lights")

def test_parse_lights_on_phrase():
    action, device = _parse_command("lights on please")
    assert action == "on"


# ── SmartHomeHandler — simulation mode (no bridge) ────────────────────────────

def test_handler_simulate_on():
    h = SmartHomeHandler()
    r = h.handle("Turn on the fan", None)
    assert "fan" in r.response.lower()
    assert r.data[0]["action"] == "on"
    assert r.data[0]["via"] == "simulation"

def test_handler_simulate_off():
    h = SmartHomeHandler()
    r = h.handle("Turn off the light", None)
    assert "off" in r.response.lower()
    assert r.data[0]["via"] == "simulation"

def test_handler_no_device_fallback():
    h = SmartHomeHandler()
    r = h.handle("do something random", None)
    assert r.response  # Non-empty response


# ── SmartHomeHandler — bridge mode ────────────────────────────────────────────

def test_handler_sends_relay_on():
    bridge = MockBridge(clients=1)
    h = SmartHomeHandler(bridge=bridge)
    r = h.handle("Turn on the fan", None)
    assert any(m["type"] == "relay" and m["state"] is True for m in bridge.sent)
    assert r.data[0]["via"] == "bridge"

def test_handler_sends_relay_off():
    bridge = MockBridge(clients=1)
    h = SmartHomeHandler(bridge=bridge)
    r = h.handle("Turn off the light", None)
    assert any(m["type"] == "relay" and m["state"] is False for m in bridge.sent)

def test_handler_sends_display_on():
    bridge = MockBridge(clients=1)
    h = SmartHomeHandler(bridge=bridge)
    h.handle("Turn on the light", None)
    display_msgs = [m for m in bridge.sent if m["type"] == "display"]
    assert display_msgs, "Expected a display message"
    assert "ON" in display_msgs[0]["text"].upper()

def test_handler_bridge_zero_clients_falls_back():
    """When bridge has no ESP32 connected, fall back to simulation."""
    bridge = MockBridge(clients=0)
    h = SmartHomeHandler(bridge=bridge)
    r = h.handle("Turn on the fan", None)
    assert r.data[0]["via"] == "simulation"
    assert not bridge.sent, "Bridge should not be called with 0 clients"


# ── Router set_bridge ─────────────────────────────────────────────────────────

def test_router_set_bridge_injects():
    router = IntentRouter()
    bridge = MockBridge(clients=1)
    router.set_bridge(bridge)
    handler = router.get_handler("smart_home")
    assert handler.bridge is bridge

def test_router_constructor_bridge():
    bridge = MockBridge(clients=1)
    router = IntentRouter(bridge=bridge)
    handler = router.get_handler("smart_home")
    assert handler.bridge is bridge


# ── Protocol — messages sent to ESP32 ─────────────────────────────────────────

def test_build_display_message():
    raw = build_display("ALOS online")
    msg = json.loads(raw)
    assert msg["type"] == "display"
    assert msg["text"] == "ALOS online"

def test_build_relay_on():
    raw = build_relay(1, True)
    msg = json.loads(raw)
    assert msg["type"] == "relay"
    assert msg["id"] == 1
    assert msg["state"] is True

def test_build_relay_off():
    raw = build_relay(2, False)
    msg = json.loads(raw)
    assert msg["state"] is False

def test_build_led():
    raw = build_led(0, 100, 255)
    msg = json.loads(raw)
    assert msg == {"type": "led", "r": 0, "g": 100, "b": 255}

def test_build_ping():
    raw = build_ping()
    msg = json.loads(raw)
    assert msg["type"] == "ping"


# ── Protocol — messages received FROM ESP32 ───────────────────────────────────

def test_parse_button_message():
    raw = json.dumps({"type": "button", "id": 1, "pressed": True})
    msg = validate(raw)
    assert msg["type"] == "button"
    assert msg["pressed"] is True

def test_parse_sensor_message():
    raw = json.dumps({"type": "sensor", "sensor_type": "temperature", "value": 24.5})
    msg = validate(raw)
    assert msg["value"] == 24.5
    assert msg["sensor_type"] == "temperature"

def test_parse_status_message():
    # ESP32 sends {"type":"status","online":true,"fw":"0.9.0"}
    # Extra "fw" field is allowed; only required "online: bool" is validated
    raw = json.dumps({"type": "status", "online": True, "fw": "0.9.0"})
    msg = validate(raw)
    assert msg["online"] is True

def test_parse_pong():
    raw = json.dumps({"type": "pong"})
    msg = validate(raw)
    assert msg["type"] == "pong"

def test_validate_rejects_unknown_type():
    raw = json.dumps({"type": "unknown_msg"})
    with pytest.raises(ProtocolError):
        validate(raw)

def test_validate_rejects_non_json():
    with pytest.raises(ProtocolError):
        validate("not json at all")
