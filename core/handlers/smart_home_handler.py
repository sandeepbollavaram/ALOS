"""ALOS — Smart Home Handler
Parses and dispatches smart home voice commands.
Sends commands via the hardware bridge when an ESP32 is connected; simulates otherwise.
"""
import re
from core.handlers.base_handler import BaseHandler, HandlerResult
from utils.logger import get_logger

logger = get_logger(__name__)

_DEVICES = ["light", "lights", "lamp", "fan", "ac", "heater", "plug", "socket", "relay"]
_DIM_KW  = ["dim", "brighten", "lower", "raise"]

# Relay IDs for named devices (index maps to relay 1-4)
_DEVICE_RELAY = {"light": 1, "lights": 1, "lamp": 1, "fan": 2, "ac": 3, "heater": 4}


def _parse_command(text: str) -> tuple[str, str]:
    """
    Return (action, device) from a smart home command.
    Uses phrase-first matching with word boundaries to avoid partial-word false-positives
    (e.g. "conditioning" should not match the lone keyword "on").
    """
    lower = text.lower()

    # Phrase-based detection (most specific → least specific)
    if re.search(r'\b(turn on|switch on|lights on|enable|start)\b', lower):
        action = "on"
    elif re.search(r'\b(turn off|switch off|lights off|disable|stop)\b', lower):
        action = "off"
    elif any(kw in lower for kw in _DIM_KW):
        action = "dim"
    elif re.search(r'\bon\b', lower):
        action = "on"
    elif re.search(r'\boff\b', lower):
        action = "off"
    else:
        action = "unknown"

    # Device detection with word boundaries
    device = "device"
    for d in _DEVICES:
        if re.search(r'\b' + re.escape(d) + r'\b', lower):
            device = d
            break

    return action, device


class SmartHomeHandler(BaseHandler):
    NAME = "smart_home"

    def __init__(self, engine=None, memory=None, bridge=None):
        super().__init__(engine=engine, memory=memory)
        self.bridge = bridge   # ALOSHardwareBridge instance (optional)

    def handle(self, user_message: str, intent) -> HandlerResult:
        action, device = _parse_command(user_message)
        logger.info(f"SmartHome command: {action} {device}")

        # Use the hardware bridge when an ESP32 is actively connected
        if self.bridge and self.bridge.client_count > 0:
            return self._send_via_bridge(action, device)

        return self._simulate(action, device, user_message)

    # ── Hardware bridge ───────────────────────────────────────────────────────

    def _send_via_bridge(self, action: str, device: str) -> HandlerResult:
        relay_id = _DEVICE_RELAY.get(device, 1)
        try:
            if action == "on":
                self.bridge.send_relay(relay_id, True)
                self.bridge.send_display(f"{device.capitalize()} ON", color="cyan")
                response = f"Turned on the {device}."
            elif action == "off":
                self.bridge.send_relay(relay_id, False)
                self.bridge.send_display(f"{device.capitalize()} OFF", color="white")
                response = f"Turned off the {device}."
            elif action == "dim":
                self.bridge.send_display(f"Adjusting {device}", color="yellow")
                response = f"Adjusting the {device}."
            else:
                self.bridge.send_display("?", color="red")
                response = f"Couldn't parse that command for {device}."
        except Exception as e:
            logger.error(f"Bridge send failed: {e}")
            response = f"Couldn't reach the {device} — bridge error."

        return HandlerResult(
            response=response, handler=self.NAME,
            data=[{"action": action, "device": device, "via": "bridge"}]
        )

    # ── Simulation ────────────────────────────────────────────────────────────

    def _simulate(self, action: str, device: str, original: str) -> HandlerResult:
        if action == "on":
            response = f"Turning on the {device}."
        elif action == "off":
            response = f"Turning off the {device}."
        elif action == "dim":
            response = f"Adjusting the {device}."
        else:
            response = (
                f"Smart home command noted. "
                f"Connect an ESP32 on port 8765 for live device control."
            )
        logger.info(f"SmartHome simulated: {action} {device}")
        return HandlerResult(
            response=response, handler=self.NAME,
            data=[{"action": action, "device": device, "via": "simulation"}]
        )
