"""Coordinator tests (requires Home Assistant as a test dependency)."""

from __future__ import annotations

import asyncio
from unittest.mock import AsyncMock, MagicMock, patch

import pytest
from pytest_homeassistant_custom_component.common import MockConfigEntry

pytest.importorskip("homeassistant")

from homeassistant.core import HomeAssistant
from custom_components.datum_gateway.const import REQUEST_TIMEOUT
from custom_components.datum_gateway.coordinator import DatumGatewayCoordinator


def _entry() -> MockConfigEntry:
    return MockConfigEntry(
        domain="datum_gateway",
        data={"url": "http://127.0.0.1:7152"},
        title="test",
        unique_id="http://127.0.0.1:7152",
    )


async def test_fetch_applies_http_timeout(hass: HomeAssistant) -> None:
    entry = _entry()
    entry.add_to_hass(hass)
    coordinator = DatumGatewayCoordinator(hass, entry)
    mock_cm = MagicMock()
    mock_resp = MagicMock()
    mock_resp.status = 200
    mock_resp.json = AsyncMock(return_value={"ready": "Ready"})
    mock_cm.__aenter__ = AsyncMock(return_value=mock_resp)
    mock_cm.__aexit__ = AsyncMock(return_value=None)
    mock_session = MagicMock()
    mock_session.get = MagicMock(return_value=mock_cm)

    with patch(
        "custom_components.datum_gateway.coordinator.async_get_clientsession",
        return_value=mock_session,
    ):
        result = await coordinator._fetch("/v1/decentralized_client_stats")

    assert result == {"ready": "Ready"}
    _args, kwargs = mock_session.get.call_args
    assert kwargs["timeout"].total == REQUEST_TIMEOUT


async def test_update_raises_when_stats_missing(hass: HomeAssistant) -> None:
    entry = _entry()
    entry.add_to_hass(hass)
    coordinator = DatumGatewayCoordinator(hass, entry)
    with patch.object(coordinator, "_fetch", new=AsyncMock(return_value=None)):
        await coordinator.async_refresh()
    assert coordinator.last_update_success is False


async def test_setup_entry_does_not_await_first_refresh(hass: HomeAssistant) -> None:
    """Platforms load before the first gateway poll finishes."""
    from custom_components.datum_gateway import async_setup_entry

    entry = _entry()
    entry.add_to_hass(hass)

    refresh_started = asyncio.Event()
    refresh_release = asyncio.Event()

    async def slow_first_refresh(_self: DatumGatewayCoordinator) -> None:
        refresh_started.set()
        await refresh_release.wait()

    with (
        patch.object(
            DatumGatewayCoordinator,
            "async_config_entry_first_refresh",
            slow_first_refresh,
        ),
        patch.object(
            hass.config_entries,
            "async_forward_entry_setups",
            new=AsyncMock(return_value=True),
        ),
    ):
        task = asyncio.create_task(async_setup_entry(hass, entry))
        await asyncio.wait_for(refresh_started.wait(), timeout=1)
        assert task.done()
        assert await task is True
        refresh_release.set()