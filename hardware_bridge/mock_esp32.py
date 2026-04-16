"""
ALOS — Mock ESP32 Client  (Week 8)
Simulates an ESP32 device connecting to the ALOS hardware bridge.
Use this to test the WebSocket server without real hardware.

Run (while server is running):
    python hardware_bridge/mock_esp32.py
    python hardware_bridge/mock_esp32.py --host 192.168.1.5 --port 8765
"""

import asyncio
import json
import time
import argparse
import sys
import os

sys.path.insert(0, os.path.dirname(os.path.dirname(__file__)))

try:
    import websockets
except ImportError:
    print("ERROR: websockets not installed. Run: pip install websockets")
    sys.exit(1)


async def run_mock(host: str, port: int, interactive: bool = False):
    uri = f"ws://{host}:{port}"
    print(f"[MockESP32] Connecting to {uri} ...")

    async with websockets.connect(uri) as ws:
        print(f"[MockESP32] Connected!\n")

        # ── Listener task ─────────────────────────────────────────────────────
        async def listen():
            async for raw in ws:
                try:
                    msg = json.loads(raw)
                    print(f"[MockESP32] <- PC: {msg}")
                except Exception:
                    print(f"[MockESP32] <- RAW: {raw}")

        listener_task = asyncio.create_task(listen())

        # ── Send demo messages ────────────────────────────────────────────────
        demo_messages = [
            {"type": "status",  "online": True},
            {"type": "button",  "id": 1},
            {"type": "sensor",  "sensor_type": "temperature", "value": 24.5},
            {"type": "sensor",  "sensor_type": "humidity",    "value": 62.0},
            {"type": "button",  "id": 2},
            {"type": "pong"},
        ]

        if not interactive:
            print("[MockESP32] Sending demo sequence...\n")
            for msg in demo_messages:
                raw = json.dumps(msg)
                await ws.send(raw)
                print(f"[MockESP32] -> PC: {msg}")
                await asyncio.sleep(1.5)
            print("\n[MockESP32] Demo complete.")
            await asyncio.sleep(1)
        else:
            print("[MockESP32] Interactive mode. Type JSON to send. Ctrl+C to exit.")
            loop = asyncio.get_event_loop()
            try:
                while True:
                    raw = await loop.run_in_executor(None, input, "-> ")
                    raw = raw.strip()
                    if raw:
                        try:
                            json.loads(raw)  # validate
                            await ws.send(raw)
                        except json.JSONDecodeError:
                            print("  [!] Invalid JSON")
            except (EOFError, KeyboardInterrupt):
                pass

        listener_task.cancel()


def main():
    parser = argparse.ArgumentParser(description="ALOS Mock ESP32 Client")
    parser.add_argument("--host",        default="127.0.0.1", help="Server hostname")
    parser.add_argument("--port",  type=int, default=8765,    help="WebSocket port")
    parser.add_argument("--interactive", action="store_true", help="Interactive input mode")
    args = parser.parse_args()

    try:
        asyncio.run(run_mock(args.host, args.port, args.interactive))
    except ConnectionRefusedError:
        print(f"[MockESP32] Could not connect to ws://{args.host}:{args.port}")
        print("  Make sure the ALOS hardware bridge server is running.")
        print("  Start it: python -m hardware_bridge.server")
    except KeyboardInterrupt:
        print("\n[MockESP32] Disconnected.")


if __name__ == "__main__":
    main()
