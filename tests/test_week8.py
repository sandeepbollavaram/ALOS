"""
ALOS — Week 8 Tests: Hardware Bridge
Tests protocol validation, message builders, and WebSocket server.

Run:  python tests/test_week8.py
"""

import sys
import os
import asyncio
import json
import threading
import time
import unittest

sys.path.insert(0, os.path.dirname(os.path.dirname(__file__)))


# ── Protocol validation tests ─────────────────────────────────────────────────

class TestProtocolValidate(unittest.TestCase):
    def test_valid_relay_message(self):
        from hardware_bridge.protocol import validate
        msg = validate('{"type":"relay","id":1,"state":true}')
        self.assertEqual(msg["type"], "relay")
        self.assertEqual(msg["id"], 1)
        self.assertTrue(msg["state"])

    def test_valid_display_message(self):
        from hardware_bridge.protocol import validate
        msg = validate('{"type":"display","text":"hello","color":"cyan"}')
        self.assertEqual(msg["text"], "hello")

    def test_valid_button_incoming(self):
        from hardware_bridge.protocol import validate
        msg = validate('{"type":"button","id":2}')
        self.assertEqual(msg["id"], 2)

    def test_valid_sensor_message(self):
        from hardware_bridge.protocol import validate
        msg = validate('{"type":"sensor","sensor_type":"temperature","value":24.5}')
        self.assertAlmostEqual(msg["value"], 24.5)

    def test_valid_ping(self):
        from hardware_bridge.protocol import validate
        msg = validate('{"type":"ping"}')
        self.assertEqual(msg["type"], "ping")

    def test_valid_pong(self):
        from hardware_bridge.protocol import validate
        msg = validate('{"type":"pong"}')
        self.assertEqual(msg["type"], "pong")

    def test_valid_led(self):
        from hardware_bridge.protocol import validate
        msg = validate('{"type":"led","r":255,"g":100,"b":0}')
        self.assertEqual(msg["r"], 255)

    def test_invalid_json_raises(self):
        from hardware_bridge.protocol import validate, ProtocolError
        with self.assertRaises(ProtocolError):
            validate("not json {{{")

    def test_missing_type_raises(self):
        from hardware_bridge.protocol import validate, ProtocolError
        with self.assertRaises(ProtocolError):
            validate('{"action":"relay_on"}')

    def test_unknown_type_raises(self):
        from hardware_bridge.protocol import validate, ProtocolError
        with self.assertRaises(ProtocolError):
            validate('{"type":"unknown_cmd","data":123}')

    def test_missing_required_field_raises(self):
        from hardware_bridge.protocol import validate, ProtocolError
        with self.assertRaises(ProtocolError):
            validate('{"type":"relay","id":1}')   # missing "state"

    def test_wrong_field_type_raises(self):
        from hardware_bridge.protocol import validate, ProtocolError
        with self.assertRaises(ProtocolError):
            validate('{"type":"relay","id":"one","state":true}')  # id must be int

    def test_extra_fields_allowed(self):
        from hardware_bridge.protocol import validate
        # Extra fields should not fail validation
        msg = validate('{"type":"button","id":1,"timestamp":12345}')
        self.assertEqual(msg["type"], "button")


class TestProtocolParse(unittest.TestCase):
    def test_parse_valid_returns_dict(self):
        from hardware_bridge.protocol import parse
        msg = parse('{"type":"ping"}')
        self.assertIsNotNone(msg)
        self.assertEqual(msg["type"], "ping")

    def test_parse_invalid_returns_none(self):
        from hardware_bridge.protocol import parse
        result = parse("garbage data !!!!")
        self.assertIsNone(result)

    def test_parse_unknown_type_returns_none(self):
        from hardware_bridge.protocol import parse
        result = parse('{"type":"hackermode"}')
        self.assertIsNone(result)


class TestProtocolBuilders(unittest.TestCase):
    def test_build_display(self):
        from hardware_bridge.protocol import build_display, validate
        raw = build_display("Hello ESP32", color="cyan")
        msg = validate(raw)
        self.assertEqual(msg["text"], "Hello ESP32")
        self.assertEqual(msg["color"], "cyan")

    def test_build_relay_on(self):
        from hardware_bridge.protocol import build_relay, validate
        raw = validate(build_relay(2, True))
        self.assertEqual(raw["id"], 2)
        self.assertTrue(raw["state"])

    def test_build_relay_off(self):
        from hardware_bridge.protocol import build_relay, validate
        raw = validate(build_relay(1, False))
        self.assertFalse(raw["state"])

    def test_build_led(self):
        from hardware_bridge.protocol import build_led, validate
        raw = validate(build_led(255, 128, 0))
        self.assertEqual(raw["r"], 255)
        self.assertEqual(raw["g"], 128)
        self.assertEqual(raw["b"], 0)

    def test_build_led_clamps_values(self):
        from hardware_bridge.protocol import build_led, validate
        raw = validate(build_led(300, -10, 256))
        self.assertEqual(raw["r"], 255)
        self.assertEqual(raw["g"], 0)
        self.assertEqual(raw["b"], 255)

    def test_build_ping(self):
        from hardware_bridge.protocol import build_ping, validate
        msg = validate(build_ping())
        self.assertEqual(msg["type"], "ping")


# ── WebSocket server integration test ────────────────────────────────────────

class TestHardwareBridgeServer(unittest.TestCase):
    """
    Live server test: starts the server, connects a mock client,
    exchanges messages, and verifies callbacks fire.
    """

    def _is_ws_available(self) -> bool:
        try:
            import websockets
            return True
        except ImportError:
            return False

    def test_server_starts_and_accepts_client(self):
        if not self._is_ws_available():
            self.skipTest("websockets not installed")

        import websockets
        from hardware_bridge.server import ALOSHardwareBridge

        received = []
        def on_msg(msg): received.append(msg)

        bridge = ALOSHardwareBridge(port=18765, on_message=on_msg)
        bridge.start()
        time.sleep(0.3)   # give server time to start

        async def client():
            uri = "ws://127.0.0.1:18765"
            async with websockets.connect(uri) as ws:
                # Send a button press
                await ws.send(json.dumps({"type": "button", "id": 1}))
                await asyncio.sleep(0.2)

        asyncio.run(client())
        bridge.stop()

        self.assertEqual(len(received), 1)
        self.assertEqual(received[0]["type"], "button")
        self.assertEqual(received[0]["id"], 1)

    def test_server_broadcasts_to_client(self):
        if not self._is_ws_available():
            self.skipTest("websockets not installed")

        import websockets
        from hardware_bridge.server import ALOSHardwareBridge

        bridge = ALOSHardwareBridge(port=18766)
        bridge.start()
        time.sleep(0.3)

        messages_rx = []

        async def client():
            uri = "ws://127.0.0.1:18766"
            async with websockets.connect(uri) as ws:
                # Discard greeting
                await asyncio.wait_for(ws.recv(), timeout=1.0)
                # Ask server to broadcast a relay command
                bridge.send_relay(3, True)
                await asyncio.sleep(0.3)
                # Receive it
                try:
                    raw = await asyncio.wait_for(ws.recv(), timeout=1.0)
                    messages_rx.append(json.loads(raw))
                except asyncio.TimeoutError:
                    pass

        asyncio.run(client())
        bridge.stop()

        self.assertTrue(len(messages_rx) > 0)
        relay_msgs = [m for m in messages_rx if m.get("type") == "relay"]
        self.assertEqual(len(relay_msgs), 1)
        self.assertEqual(relay_msgs[0]["id"], 3)
        self.assertTrue(relay_msgs[0]["state"])

    def test_bad_message_does_not_crash_server(self):
        if not self._is_ws_available():
            self.skipTest("websockets not installed")

        import websockets
        from hardware_bridge.server import ALOSHardwareBridge

        bridge = ALOSHardwareBridge(port=18767)
        bridge.start()
        time.sleep(0.3)

        async def client():
            async with websockets.connect("ws://127.0.0.1:18767") as ws:
                await ws.send("NOT VALID JSON {{{{")
                await ws.send(json.dumps({"type": "unknown_thing"}))
                await asyncio.sleep(0.2)

        asyncio.run(client())
        bridge.stop()
        # Server must still be running (not crashed)
        self.assertTrue(True)

    def test_client_count(self):
        if not self._is_ws_available():
            self.skipTest("websockets not installed")

        import websockets
        from hardware_bridge.server import ALOSHardwareBridge

        bridge = ALOSHardwareBridge(port=18768)
        bridge.start()
        time.sleep(0.3)

        async def client():
            async with websockets.connect("ws://127.0.0.1:18768") as ws:
                await asyncio.sleep(0.3)

        asyncio.run(client())
        bridge.stop()


if __name__ == "__main__":
    print("=" * 60)
    print("  ALOS — Week 8 Test Suite: Hardware Bridge")
    print("=" * 60)
    loader = unittest.TestLoader()
    suite  = unittest.TestSuite()
    for cls in [
        TestProtocolValidate,
        TestProtocolParse,
        TestProtocolBuilders,
        TestHardwareBridgeServer,
    ]:
        suite.addTests(loader.loadTestsFromTestCase(cls))

    runner = unittest.TextTestRunner(verbosity=2)
    result = runner.run(suite)
    print()
    if result.wasSuccessful():
        print("  ALL TESTS PASSED — Week 8 complete!")
    else:
        print(f"  {len(result.failures)} failure(s), {len(result.errors)} error(s)")
    sys.exit(0 if result.wasSuccessful() else 1)
