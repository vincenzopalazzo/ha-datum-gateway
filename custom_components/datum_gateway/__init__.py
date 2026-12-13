"""DATUM Gateway for Home Assistant."""

from __future__ import annotations

import logging

from homeassistant.config_entries import ConfigEntry
from homeassistant.const import Platform
from homeassistant.core import HomeAssistant
from homeassistant.exceptions import ConfigEntryNotReady

from .coordinator import DatumGatewayCoordinator

_LOGGER = logging.getLogger(__name__)

PLATFORMS = [Platform.SENSOR, Platform.BINARY_SENSOR]

type DatumGatewayConfigEntry = ConfigEntry[DatumGatewayCoordinator]


async def _background_first_refresh(coordinator: DatumGatewayCoordinator) -> None:
    """Poll once after setup without blocking Home Assistant startup."""
    try:
        await coordinator.async_config_entry_first_refresh()
    except ConfigEntryNotReady:
        _LOGGER.debug(
            "DATUM Gateway not reachable on first poll; will retry on schedule"
        )


async def async_setup_entry(hass: HomeAssistant, entry: DatumGatewayConfigEntry) -> bool:
    coordinator = DatumGatewayCoordinator(hass, entry)
    entry.runtime_data = coordinator

    await hass.config_entries.async_forward_entry_setups(entry, PLATFORMS)

    entry.async_on_unload(coordinator.async_shutdown)
    hass.async_create_task(
        _background_first_refresh(coordinator),
        f"datum_gateway_first_refresh_{entry.entry_id}",
    )
    return True


async def async_unload_entry(hass: HomeAssistant, entry: DatumGatewayConfigEntry) -> bool:
    return await hass.config_entries.async_unload_platforms(entry, PLATFORMS)