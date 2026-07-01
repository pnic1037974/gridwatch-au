"""Tests for ReadingStore. tmp_path keeps them off the real data file."""

from gridwatch.models import EnergyReading
from gridwatch.storage import ReadingStore


def test_storage_round_trip(tmp_path):
    file_path = tmp_path / "readings.json"
    store = ReadingStore(file_path)

    reading = EnergyReading(
        timestamp="2026-06-30 12:00",
        region="VIC",
        fuel="solar",
        generation_mw=100,
        emissions_tonnes=5,
    )

    store.save_readings([reading])
    loaded = store.load_readings()

    assert len(loaded) == 1
    assert loaded[0].region == "VIC"
    assert loaded[0].fuel == "solar"


def test_missing_file_returns_empty_list(tmp_path):
    file_path = tmp_path / "missing.json"
    store = ReadingStore(file_path)

    assert store.load_readings() == []


def test_delete_reading(tmp_path):
    file_path = tmp_path / "readings.json"
    store = ReadingStore(file_path)

    reading = EnergyReading(
        timestamp="2026-06-30 12:00",
        region="SA",
        fuel="wind",
        generation_mw=300,
        emissions_tonnes=10,
    )

    store.save_readings([reading])
    deleted = store.delete_reading(0)

    assert deleted.region == "SA"
    assert store.load_readings() == []


def test_update_reading(tmp_path):
    file_path = tmp_path / "readings.json"
    store = ReadingStore(file_path)

    original = EnergyReading(
        timestamp="2026-06-30 12:00",
        region="VIC",
        fuel="coal",
        generation_mw=500,
        emissions_tonnes=450,
    )
    store.save_readings([original])

    replacement = EnergyReading(
        timestamp="2026-06-30 12:00",
        region="VIC",
        fuel="solar",
        generation_mw=600,
        emissions_tonnes=20,
    )
    store.update_reading(0, replacement)

    loaded = store.load_readings()
    assert len(loaded) == 1
    assert loaded[0].fuel == "solar"
    assert loaded[0].generation_mw == 600
