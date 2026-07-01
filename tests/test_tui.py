"""Tests for the Textual screens, run headless (no terminal)."""

import asyncio

from textual.widgets import DataTable

from gridwatch.manager import GridWatchManager
from gridwatch.models import EnergyReading
from gridwatch.storage import ReadingStore
from gridwatch.tui import (
    GridWatchDashboard,
    ReadingsViewer,
    _filter_by_timeframe,
    _renewable_trend,
    _timeframe_options,
)


def _manager_with_data(tmp_path):
    manager = GridWatchManager(ReadingStore(tmp_path / "readings.json"))
    manager.add_reading("2025-01-01 00:00", "SA", "wind", 100, 0)
    manager.add_reading("2025-02-01 00:00", "SA", "gas", 50, 40)
    manager.add_reading("2025-01-01 00:00", "TAS", "hydro", 200, 2)
    return manager


def test_timeframe_filter_and_options():
    readings = [
        EnergyReading("2023-01-01 00:00", "SA", "wind", 100, 0),
        EnergyReading("2024-01-01 00:00", "SA", "wind", 100, 0),
        EnergyReading("2025-01-01 00:00", "SA", "wind", 100, 0),
    ]
    assert len(_filter_by_timeframe(readings, "All time")) == 3
    assert len(_filter_by_timeframe(readings, "Year 2024")) == 1
    # "Last 2 months" keeps the two most recent months present.
    assert len(_filter_by_timeframe(readings, "Last 2 months")) == 2

    options = _timeframe_options(readings)
    assert options[0] == "All time"
    assert "Year 2025" in options and "Year 2023" in options


def test_dashboard_load_respects_timeframe(tmp_path):
    manager = GridWatchManager(ReadingStore(tmp_path / "readings.json"))
    manager.add_reading("2024-06-01 00:00", "SA", "wind", 100, 0)
    manager.add_reading("2025-06-01 00:00", "SA", "wind", 120, 0)

    app = GridWatchDashboard(manager)
    app.timeframe = "Year 2025"
    app._load()

    assert [r.timestamp[:4] for r in app.readings] == ["2025"]


def test_renewable_trend_is_monthly_and_ordered(tmp_path):
    manager = _manager_with_data(tmp_path)

    series = _renewable_trend(manager.get_all_readings(), "SA")

    # January is all wind (100%), February is all gas (0%).
    assert series == [100.0, 0.0]


def test_dashboard_mounts_and_fills_table(tmp_path):
    app = GridWatchDashboard(_manager_with_data(tmp_path))

    async def run():
        async with app.run_test() as pilot:
            await pilot.pause()
            table = app.query_one("#readings-table", DataTable)
            assert table.row_count == 3

    asyncio.run(run())


def test_readings_viewer_filters_and_sorts(tmp_path):
    readings = _manager_with_data(tmp_path).get_all_readings()
    app = ReadingsViewer(readings, title="All readings")

    async def run():
        async with app.run_test() as pilot:
            await pilot.pause()
            table = app.query_one("#table", DataTable)
            assert table.row_count == 3  # all readings shown

            # Filtering to "SA" leaves the two SA rows.
            app.filter_text = "sa"
            app._refresh()
            assert table.row_count == 2

            # Sorting by generation works without error.
            app.action_sort("generation")
            assert table.row_count == 2

    asyncio.run(run())


def test_readings_viewer_pick_returns_a_reading(tmp_path):
    readings = _manager_with_data(tmp_path).get_all_readings()
    app = ReadingsViewer(readings, pick=True)

    async def run():
        async with app.run_test() as pilot:
            await pilot.pause()
            await pilot.press("enter")  # select the row under the cursor
            await pilot.pause()

    asyncio.run(run())
    # The app exits returning the chosen reading.
    assert app.return_value in readings
