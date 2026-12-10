"""Constants for the Radar protocol and integration."""

DOMAIN = "dragon_ball_radar"
CONF_DEVICE = "device_id"
CONF_PERSON = "person"
SLOTS = tuple(f"tracker_{index}" for index in range(1, 6))
NONE = "Ninguno"
MAX_TARGETS = 32
MAX_PAYLOAD_BYTES = 16384
PROTOCOL_VERSION = 1
BRIDGE_NAME = "Radar API"

