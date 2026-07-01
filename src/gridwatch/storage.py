"""Save and load readings as JSON. The only file that touches disk.

GridWatch AU — CST182.2 Project 2
"""

import json
from pathlib import Path

from gridwatch.models import EnergyReading

# Anchor data/ to this file's location (src/gridwatch -> two up is the root),
# so the same file is used no matter which folder I launch the app from.
PROJECT_ROOT = Path(__file__).resolve().parents[2]
DATA_DIR = PROJECT_ROOT / "data"
DEFAULT_DATA_FILE = DATA_DIR / "readings.json"


class StorageError(Exception):
    """Something went wrong loading or saving the data file."""


class ReadingStore:
    """Reads and writes EnergyReading objects in a JSON file."""

    def __init__(self, file_path=None):
        # Default to the project data file; tests pass their own temp path.
        self.file_path = Path(file_path) if file_path is not None else DEFAULT_DATA_FILE

    def load_readings(self):
        # No file yet on the first run -> just start empty.
        if not self.file_path.exists():
            return []

        # A broken file should give a clear error, not a crash.
        try:
            with self.file_path.open("r", encoding="utf-8") as file:
                raw_data = json.load(file)
        except json.JSONDecodeError as exc:
            raise StorageError(f"Could not read JSON file: {self.file_path}") from exc

        return [EnergyReading.from_dict(item) for item in raw_data]

    def save_readings(self, readings):
        self.file_path.parent.mkdir(parents=True, exist_ok=True)
        raw_data = [reading.to_dict() for reading in readings]
        # indent=2 so I can open the file and read it.
        with self.file_path.open("w", encoding="utf-8") as file:
            json.dump(raw_data, file, indent=2)

    def add_reading(self, reading):
        readings = self.load_readings()
        readings.append(reading)
        self.save_readings(readings)

    def delete_reading(self, index):
        # The menu shows 1-based numbers; this index is already 0-based.
        readings = self.load_readings()
        if index < 0 or index >= len(readings):
            raise StorageError("Reading number does not exist")
        deleted = readings.pop(index)
        self.save_readings(readings)
        return deleted

    def update_reading(self, index, reading):
        readings = self.load_readings()
        if index < 0 or index >= len(readings):
            raise StorageError("Reading number does not exist")
        readings[index] = reading
        self.save_readings(readings)
        return reading

    def clear_readings(self):
        self.save_readings([])
