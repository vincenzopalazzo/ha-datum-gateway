"""Constants for the DATUM Gateway integration."""

from __future__ import annotations

DOMAIN = "datum_gateway"
DEFAULT_URL = "http://127.0.0.1:7152"
MANUFACTURER = "Bitcoin Ocean"
MODEL = "DATUM Gateway"

# Cap each gateway HTTP call so slow or dead hosts cannot hold HA bootstrap.
REQUEST_TIMEOUT = 10
