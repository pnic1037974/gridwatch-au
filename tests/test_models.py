"""Tests for EnergyReading: valid readings build, bad input is rejected."""

import pytest

from gridwatch.models import EnergyReading, ValidationError


def test_energy_reading_can_be_created():
    reading = EnergyReading(
        timestamp="2026-06-30 12:00",
        region="VIC",
        fuel="solar",
        generation_mw=100,
        emissions_tonnes=5,
    )

    assert reading.region == "VIC"
    assert reading.fuel == "solar"
    assert reading.generation_mw == 100
    assert reading.is_renewable is True


def test_region_alias_is_accepted():
    reading = EnergyReading(
        timestamp="2026-06-30 12:00",
        region="VIC1",
        fuel="wind",
        generation_mw=50,
        emissions_tonnes=2,
    )

    assert reading.region == "VIC"


def test_invalid_region_raises_error():
    with pytest.raises(ValidationError):
        EnergyReading(
            timestamp="2026-06-30 12:00",
            region="WA",
            fuel="solar",
            generation_mw=100,
            emissions_tonnes=5,
        )


def test_negative_generation_raises_error():
    with pytest.raises(ValidationError):
        EnergyReading(
            timestamp="2026-06-30 12:00",
            region="VIC",
            fuel="solar",
            generation_mw=-10,
            emissions_tonnes=5,
        )


def test_invalid_timestamp_raises_error():
    with pytest.raises(ValidationError):
        EnergyReading(
            timestamp="30-06-2026",
            region="VIC",
            fuel="solar",
            generation_mw=100,
            emissions_tonnes=5,
        )
