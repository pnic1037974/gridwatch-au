"""Tests for the API mapping. Fake payloads, so no real network calls."""

from datetime import datetime

import pytest

from gridwatch.api import ApiError, fetch_history, fetch_latest, map_history, map_payload

# A tiny fake version of the OpenElectricity response, with two intervals of
# data. The mapping should use the latest interval (index 1).
FAKE_PAYLOAD = {
    "data": [
        {
            "type": "power",
            "fuel_tech": "solar_utility",
            "units": "MW",
            "history": {
                "start": "2026-06-30T12:00:00+10:00",
                "interval": "5m",
                "data": [100.0, 120.0],
            },
        },
        {
            "type": "power",
            "fuel_tech": "wind",
            "units": "MW",
            "history": {
                "start": "2026-06-30T12:00:00+10:00",
                "interval": "5m",
                "data": [50.0, 60.0],
            },
        },
        {
            "type": "power",
            "fuel_tech": "gas_ccgt",
            "units": "MW",
            "history": {
                "start": "2026-06-30T12:00:00+10:00",
                "interval": "5m",
                "data": [200.0, 210.0],
            },
        },
        {
            "type": "emissions",
            "fuel_tech": "gas_ccgt",
            "units": "tCO2e",
            "history": {
                "start": "2026-06-30T12:00:00+10:00",
                "interval": "5m",
                "data": [80.0, 84.0],
            },
        },
        # Temperature is not a fuel, so it should be ignored.
        {
            "type": "temperature",
            "fuel_tech": None,
            "history": {
                "start": "2026-06-30T12:00:00+10:00",
                "interval": "5m",
                "data": [18.0, 19.0],
            },
        },
    ]
}


def test_map_payload_builds_one_reading_per_fuel():
    readings = map_payload(FAKE_PAYLOAD, "SA1")

    # solar, wind, gas — temperature is skipped.
    assert len(readings) == 3

    fuels = {reading.fuel for reading in readings}
    assert fuels == {"solar", "wind", "gas"}

    # NEM code "SA1" is stored as the short name "SA".
    assert all(reading.region == "SA" for reading in readings)

    # The latest interval (index 1) is used, 5 minutes after the start.
    assert all(reading.timestamp == "2026-06-30 12:05" for reading in readings)


def test_map_payload_pairs_generation_with_emissions():
    readings = {reading.fuel: reading for reading in map_payload(FAKE_PAYLOAD, "SA1")}

    assert readings["gas"].generation_mw == 210.0
    assert readings["gas"].emissions_tonnes == 84.0

    # No emissions series for solar, so it defaults to 0.
    assert readings["solar"].generation_mw == 120.0
    assert readings["solar"].emissions_tonnes == 0.0
    assert readings["solar"].is_renewable is True


def test_map_payload_rejects_bad_response():
    with pytest.raises(ApiError):
        map_payload({"wrong": "shape"}, "SA")


def test_fetch_latest_rejects_unknown_region():
    # An unknown region fails before any network request happens.
    with pytest.raises(ApiError):
        fetch_latest("WA")


# A fake monthly history response with two metric blocks (energy + emissions).
# January 2025 has 31 days = 744 hours, so 74,400 MWh of wind = 100 MW average.
HISTORY_PAYLOAD = {
    "data": [
        {
            "metric": "energy",
            "unit": "MWh",
            "results": [
                {
                    "columns": {"region": "SA1", "fueltech_group": "wind"},
                    "data": [["2025-01-01T00:00:00+10:00", 74400.0]],
                },
                {
                    "columns": {"region": "SA1", "fueltech_group": "coal"},
                    "data": [["2025-01-01T00:00:00+10:00", 0.0]],  # zero -> skipped
                },
                {
                    "columns": {"region": "SA1", "fueltech_group": "battery"},
                    "data": [["2025-01-01T00:00:00+10:00", 5000.0]],  # storage -> skipped
                },
            ],
        },
        {
            "metric": "emissions",
            "unit": "t",
            "results": [
                {
                    "columns": {"region": "SA1", "fueltech_group": "wind"},
                    "data": [["2025-01-01T00:00:00+10:00", 0.0]],
                }
            ],
        },
    ]
}


def test_map_history_converts_energy_to_average_mw():
    readings = map_history(HISTORY_PAYLOAD)

    # Only wind survives: coal is zero, battery is storage.
    assert len(readings) == 1
    wind = readings[0]
    assert wind.region == "SA"
    assert wind.fuel == "wind"
    assert wind.timestamp == "2025-01-01 00:00"
    assert wind.generation_mw == 100.0  # 74,400 MWh / 744 hours
    assert wind.is_renewable is True


def test_fetch_history_uses_12_month_windows():
    # A fake window fetcher records the date ranges instead of calling the API.
    windows = []

    def fake_window(start, end):
        windows.append((start.strftime("%Y-%m"), end.strftime("%Y-%m")))
        return {"data": []}

    result = fetch_history(
        years=3,
        api_key="test",
        fetch_window=fake_window,
        today=datetime(2026, 6, 15),
    )

    assert result == []
    # Three 12-month windows walking back from June 2026.
    assert windows == [
        ("2025-06", "2026-06"),
        ("2024-06", "2025-06"),
        ("2023-06", "2024-06"),
    ]
