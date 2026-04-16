"""
ALOS — Hardware Bridge WebSocket Server  (Week 8)
Listens on port 8765 for ESP32 connections.

The ESP32 device connects as a WebSocket client and exchanges JSON messages
defined in hardware_bridge/protocol.py.

Usage:
    bridge = ALOSHardwareBridge(port=8765)
    bridge.on_message = my_handler   # called when ESP32 sends a message
    bridge.start()                   # non-blocking, runs in background

    bridge.send_display("ALOS online")
    bridge.send_relay(1, True)
    bridge.stop()

Running the server standalone (for testing):
    python -m hardware_bridge.server
"""

import asyncio
import json
import threading
import time
from utils.logger import get_logger
from hardware_bridge.protocol import validate, ProtocolError

logger = get_logger(__name__)

try:
    import websockets
    _WS_OK = True
except ImportError:
    _WS_OK = False
    logger.warning("websockets library not installed — hardware bridge disabled.")


class ALOSHardwareBridge:
    """
    WebSocket server that manages connections from one or more ESP32 devices.

    Thread-safe: start() spawns a dedicated asyncio event loop in a daemon
    thread. send_*() methods are callable from any thread.
    """

    def __init__(self, port: int = 8765, on_message=None):
        """
        port       — WebSocket port to listen on (default 8765).
        on_message — optional callback(msg: dict) called for every valid
                     incoming message from an ESP32 client.
        """
        self.port       = port
        self.on_message = on_message    # fn(msg_dict) | None
        self._clients   = set()         # connected WebSocket objects
        self._loop      = None          # asyncio event loop in server thread
        self._thread    = None
        self._running   = False

    # ── Lifecycle ─────────────────────────────────────────────────────────────

    def start(self) -> None:
        """Start the WebSocket server in a background daemon thread."""
        if not _WS_OK:
            logger.error("websockets not installed — cannot start hardware bridge.")
            return
        if self._running:
            return
        self._running = True
        self._thread  = threading.Thread(
            target=self._run_event_loop, daemon=True, name="ALOS-HardwareBridge"
        )
        self._thread.start()
        logger.info(f"ALOS HardwareBridge started on ws://0.0.0.0:{self.port}")

    def stop(self) -> None:
        """Stop the server."""
        self._running = False
        if self._loop and self._loop.is_running():
            self._loop.call_soon_threadsafe(self._loop.stop)

    @property
    def client_count(self) -> int:
        return len(self._clients)

    # ── Outgoing message helpers ──────────────────────────────────────────────

    def send_display(self, text: str, color: str = "white") -> None:
        """Send text to be displayed on the ESP32 screen."""
        self._send({"type": "display", "text": str(text), "color": color})

    def send_relay(self, relay_id: int, state: bool) -> None:
        """Toggle a relay. relay_id: 1-4, state: True=ON."""
        self._send({"type": "relay", "id": int(relay_id), "state": bool(state)})

    def send_led(self, r: int, g: int, b: int) -> None:
        """Set the RGB LED color (values 0-255)."""
        self._send({"type": "led",
                    "r": max(0, min(255, r)),
                    "g": max(0, min(255, g)),
                    "b": max(0, min(255, b))})

    def send_ping(self) -> None:
        self._send({"type": "ping"})

    # ── Internal ──────────────────────────────────────────────────────────────

    def _send(self, msg: dict) -> None:
        """Thread-safe broadcast to all connected clients."""
        if not self._loop or not self._clients:
            return
        raw = json.dumps(msg)
        asyncio.run_coroutine_threadsafe(self._broadcast(raw), self._loop)

    def _run_event_loop(self) -> None:
        """Entry point for the server daemon thread."""
        try:
            asyncio.run(self._serve())
        except RuntimeError as e:
            # "Event loop stopped before Future completed" — normal on stop()
            if "stopped before" not in str(e):
                raise

    async def _serve(self) -> None:
        self._loop = asyncio.get_running_loop()
        logger.info(f"HardwareBridge: asyncio loop running on port {self.port}")
        try:
            async with websockets.serve(self._handle_client, "0.0.0.0", self.port):
                await asyncio.Future()  # run until stopped
        except Exception as e:
            logger.error(f"HardwareBridge server error: {e}")
        finally:
            self._running = False

    async def _handle_client(self, ws) -> None:
        addr = ws.remote_address
        logger.info(f"ESP32 connected: {addr}")
        self._clients.add(ws)
        # Greet new client
        try:
            await ws.send(json.dumps({"type": "display", "text": "ALOS connected", "color": "cyan"}))
        except Exception:
            pass

        try:
            async for raw in ws:
                self._dispatch(raw, addr)
        except Exception as e:
            logger.debug(f"Client {addr} disconnected: {e}")
        finally:
            self._clients.discard(ws)
            logger.info(f"ESP32 disconnected: {addr}")

    def _dispatch(self, raw: str, addr) -> None:
        """Parse and validate an incoming message, then call on_message."""
        try:
            msg = validate(raw)
            logger.debug(f"RX from {addr}: {msg}")
            if self.on_message:
                try:
                    self.on_message(msg)
                except Exception as e:
                    logger.error(f"on_message callback error: {e}")
        except ProtocolError as e:
            logger.warning(f"Bad message from {addr}: {e}  raw={raw!r}")

    async def _broadcast(self, raw: str) -> None:
        """Send a raw JSON string to all connected clients."""
        dead = set()
        for ws in list(self._clients):
            try:
                await ws.send(raw)
            except Exception:
                dead.add(ws)
        self._clients -= dead


# ── Standalone entry point ────────────────────────────────────────────────────

if __name__ == "__main__":
    import sys

    def _on_esp32_message(msg: dict):
        print(f"[ESP32] {msg}")

    print("ALOS Hardware Bridge — WebSocket server")
    print("Listening on ws://0.0.0.0:8765")
    print("Press Ctrl+C to stop.\n")

    bridge = ALOSHardwareBridge(port=8765, on_message=_on_esp32_message)
    bridge.start()

    try:
        while True:
            time.sleep(1)
    except KeyboardInterrupt:
        print("\nStopping hardware bridge.")
        bridge.stop()
