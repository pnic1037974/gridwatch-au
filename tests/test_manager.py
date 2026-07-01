"""Tests for GridWatchManager: search, sort, fetch+dedup, edit, summaries."""

from gridwatch.manager import GridWatchManager
from gridwatch.models import EnergyReading
from gridwatch.storage import ReadingStore


def make_manager(tmp_path):
    # Manager that saves to a temp file, so tests don't touch real data.
    store = ReadingStore(tmp_path / "readings.json")
    return GridWatchManager(store)


def test_add_and_search_by_region(tmp_path):
    manager = make_manager(tmp_path)

    manager.add_reading("2026-06-30 12:00", "VIC", "solar", 100, 5)
    manager.add_reading("2026-06-30 12:00", "NSW", "coal", 200, 150)

    results = manager.search_by_region("VIC")

    assert len(results) == 1
    assert results[0].fuel == "solar"


def test_summary_by_region(tmp_path):
    manager = make_manager(tmp_path)

    manager.add_reading("2026-06-30 12:00", "VIC", "solar", 50, 5)
    manager.add_reading("2026-06-30 12:00", "VIC", "coal", 50, 40)

    summary = manager.summary_by_region()

    assert summary["VIC"]["total_mw"] == 100
    assert summary["VIC"]["renewable_mw"] == 50
    assert summary["VIC"]["renewable_percent"] == 50


def test_fuel_totals(tmp_path):
    manager = make_manager(tmp_path)

    manager.add_reading("2026-06-30 12:00", "SA", "wind", 300, 10)
    manager.add_reading("2026-06-30 12:00", "SA", "gas", 700, 380)

    totals = manager.fuel_totals()

    assert totals["wind"] == 300
    assert totals["gas"] == 700


def test_fetch_saves_new_and_skips_duplicates(tmp_path):
    manager = make_manager(tmp_path)

    # A fake fetcher stands in for the real API so no network is used.
    def fake_fetch(region):
        return [
            EnergyReading("2026-06-30 12:05", "SA", "solar", 120, 0),
            EnergyReading("2026-06-30 12:05", "SA", "gas", 210, 84),
        ]

    added_first = manager.fetch_latest("SA", fetcher=fake_fetch)
    added_second = manager.fetch_latest("SA", fetcher=fake_fetch)

    assert added_first == 2
    assert added_second == 0  # same timestamp/region/fuel -> duplicates skipped
    assert len(manager.get_all_readings()) == 2


def test_fetch_history_saves_and_dedupes(tmp_path):
    manager = make_manager(tmp_path)

    # A fake history fetcher (takes no region) stands in for the real API.
    def fake_history():
        return [
            EnergyReading("2025-01-01 00:00", "SA", "wind", 100, 0),
            EnergyReading("2025-02-01 00:00", "SA", "wind", 110, 0),
        ]

    added_first = manager.fetch_history(fetcher=fake_history)
    added_second = manager.fetch_history(fetcher=fake_history)

    assert added_first == 2
    assert added_second == 0
    assert len(manager.get_all_readings()) == 2


def test_clear_readings_empties_the_store(tmp_path):
    manager = make_manager(tmp_path)

    manager.add_reading("2026-06-30 12:00", "VIC", "solar", 100, 5)
    manager.add_reading("2026-06-30 12:00", "NSW", "coal", 200, 150)

    removed = manager.clear_readings()

    assert removed == 2
    assert manager.get_all_readings() == []


def test_sort_readings_by_generation(tmp_path):
    manager = make_manager(tmp_path)

    manager.add_reading("2026-06-30 12:00", "SA", "gas", 700, 380)
    manager.add_reading("2026-06-30 12:00", "VIC", "solar", 100, 5)
    manager.add_reading("2026-06-30 12:00", "NSW", "wind", 300, 10)

    ascending = manager.sort_readings("generation")
    descending = manager.sort_readings("generation", reverse=True)

    assert [r.generation_mw for r in ascending] == [100, 300, 700]
    assert [r.generation_mw for r in descending] == [700, 300, 100]


def test_find_number_locates_a_reading(tmp_path):
    manager = make_manager(tmp_path)
    manager.add_reading("2026-06-30 12:00", "VIC", "solar", 100, 5)
    manager.add_reading("2026-06-30 12:00", "NSW", "coal", 200, 150)

    readings = manager.get_all_readings()
    assert manager.find_number(readings[1]) == 2

    missing = EnergyReading("2020-01-01 00:00", "SA", "wind", 1, 0)
    assert manager.find_number(missing) is None


def test_update_reading_changes_values(tmp_path):
    manager = make_manager(tmp_path)

    manager.add_reading("2026-06-30 12:00", "VIC", "coal", 500, 450)

    manager.update_reading("1", "2026-06-30 12:00", "VIC", "solar", 600, 20)

    readings = manager.get_all_readings()
    assert len(readings) == 1  # updated in place, not added
    assert readings[0].fuel == "solar"
    assert readings[0].generation_mw == 600
