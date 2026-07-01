"""The main logic: fetch, search, sort, edit, delete, summaries.

GridWatch AU — CST182.2 Project 2
"""

import json
from pathlib import Path

from gridwatch import api
from gridwatch.models import EnergyReading
from gridwatch.storage import DATA_DIR, ReadingStore, StorageError


class GridWatchManager:
    """Ties the API, storage, and the menu actions together."""

    # How to read each sortable field off a reading.
    SORT_KEYS = {
        "region": lambda reading: reading.region,
        "fuel": lambda reading: reading.fuel,
        "generation": lambda reading: reading.generation_mw,
        "emissions": lambda reading: reading.emissions_tonnes,
        "timestamp": lambda reading: reading.timestamp,
    }

    def __init__(self, store=None):
        # Tests pass their own store; otherwise use the default JSON file.
        self.store = store or ReadingStore()

    def fetch_latest(self, region, fetcher=None):
        """Fetch the latest snapshot for a region and save the new readings."""
        # fetcher is swappable so tests don't hit the network.
        fetcher = fetcher or api.fetch_latest
        fetched = fetcher(region)  # may raise api.ApiError
        return self._save_new(fetched)

    def fetch_history(self, years=5, fetcher=None):
        """Fetch ~5 years of monthly readings for all regions and save them."""
        fetcher = fetcher or (lambda: api.fetch_history(years=years))
        fetched = fetcher()  # may raise api.ApiError
        return self._save_new(fetched)

    def _key(self, reading):
        # What makes two readings the same: time + region + fuel.
        return (reading.timestamp, reading.region, reading.fuel)

    def _save_new(self, new_readings):
        # Add only readings I don't already have, then save. Returns how many.
        readings = self.get_all_readings()
        seen = {self._key(reading) for reading in readings}

        added = 0
        for reading in new_readings:
            if self._key(reading) in seen:
                continue
            readings.append(reading)
            seen.add(self._key(reading))
            added += 1

        self.store.save_readings(readings)
        return added

    def sort_readings(self, key, reverse=False):
        """Sort by region, fuel, generation, emissions, or timestamp."""
        if key not in self.SORT_KEYS:
            allowed = ", ".join(self.SORT_KEYS)
            raise ValueError(f"Sort field must be one of: {allowed}")
        return sorted(self.get_all_readings(), key=self.SORT_KEYS[key], reverse=reverse)

    def add_reading(self, timestamp, region, fuel, generation_mw, emissions_tonnes):
        reading = EnergyReading(
            timestamp=timestamp,
            region=region,
            fuel=fuel,
            generation_mw=generation_mw,
            emissions_tonnes=emissions_tonnes,
        )
        self.store.add_reading(reading)
        return reading

    def get_all_readings(self):
        return self.store.load_readings()

    def clear_readings(self):
        """Wipe all readings. Returns how many were removed."""
        removed = len(self.get_all_readings())
        self.store.clear_readings()
        return removed

    def search_by_region(self, region):
        # Tidy the term so "vic ", "VIC", "VIC1" all match "VIC".
        wanted = region.strip().upper()
        if wanted.endswith("1"):
            wanted = wanted[:-1]
        return [r for r in self.get_all_readings() if r.region == wanted]

    def search_by_fuel(self, fuel):
        wanted = fuel.strip().lower()
        return [r for r in self.get_all_readings() if r.fuel == wanted]

    def delete_reading(self, display_number):
        # Table is 1-based, lists are 0-based.
        index = int(display_number) - 1
        return self.store.delete_reading(index)

    def get_reading(self, display_number):
        # Used by the edit screen to show the current values as defaults.
        index = int(display_number) - 1
        readings = self.get_all_readings()
        if index < 0 or index >= len(readings):
            raise StorageError("Reading number does not exist")
        return readings[index]

    def find_number(self, reading):
        # The menu number (position + 1) of a reading, matched by time/region/fuel.
        key = self._key(reading)
        for index, stored in enumerate(self.get_all_readings()):
            if self._key(stored) == key:
                return index + 1
        return None

    def update_reading(
        self, display_number, timestamp, region, fuel, generation_mw, emissions_tonnes
    ):
        index = int(display_number) - 1
        # Building the EnergyReading re-runs validation, so bad input is rejected.
        reading = EnergyReading(
            timestamp=timestamp,
            region=region,
            fuel=fuel,
            generation_mw=generation_mw,
            emissions_tonnes=emissions_tonnes,
        )
        return self.store.update_reading(index, reading)

    def load_sample_data(self):
        """Some built-in readings so I can demo without the API."""
        sample_readings = [
            EnergyReading("2026-06-30 12:00", "VIC", "solar", 500, 20),
            EnergyReading("2026-06-30 12:00", "VIC", "coal", 500, 450),
            EnergyReading("2026-06-30 12:00", "TAS", "hydro", 990, 5),
            EnergyReading("2026-06-30 12:00", "TAS", "gas", 10, 8),
            EnergyReading("2026-06-30 12:00", "SA", "wind", 300, 10),
            EnergyReading("2026-06-30 12:00", "SA", "gas", 700, 380),
            EnergyReading("2026-06-30 12:00", "NSW", "solar", 225, 12),
            EnergyReading("2026-06-30 12:00", "NSW", "coal", 775, 610),
            EnergyReading("2026-06-30 12:00", "QLD", "solar", 180, 15),
            EnergyReading("2026-06-30 12:00", "QLD", "coal", 820, 650),
        ]
        # Same dedup as fetching, so loading twice doesn't double up.
        return self._save_new(sample_readings)

    def summary_by_region(self, readings=None):
        """Renewable percentage and totals per region (all readings, or a subset)."""
        readings = self.get_all_readings() if readings is None else readings
        summary = {}

        # Add up the totals for each region.
        for reading in readings:
            if reading.region not in summary:
                summary[reading.region] = {
                    "reading_count": 0,
                    "total_mw": 0.0,
                    "renewable_mw": 0.0,
                    "emissions_tonnes": 0.0,
                }

            region_summary = summary[reading.region]
            region_summary["reading_count"] += 1
            region_summary["total_mw"] += reading.generation_mw
            region_summary["emissions_tonnes"] += reading.emissions_tonnes
            if reading.is_renewable:
                region_summary["renewable_mw"] += reading.generation_mw

        # Then work out the renewable percentage.
        for region in summary:
            total = summary[region]["total_mw"]
            renewable = summary[region]["renewable_mw"]
            summary[region]["renewable_percent"] = (renewable / total * 100) if total > 0 else 0.0

        return summary

    def fuel_totals(self, readings=None):
        """Total generation by fuel (all readings, or a subset)."""
        readings = self.get_all_readings() if readings is None else readings
        totals = {}
        for reading in readings:
            totals[reading.fuel] = totals.get(reading.fuel, 0.0) + reading.generation_mw
        return totals

    def export_summary(self, output_path=None):
        """Write the region summary to a JSON file next to readings.json."""
        path = Path(output_path) if output_path is not None else DATA_DIR / "summary.json"
        path.parent.mkdir(parents=True, exist_ok=True)
        with path.open("w", encoding="utf-8") as file:
            json.dump(self.summary_by_region(), file, indent=2)
        return path
