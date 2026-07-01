"""EnergyReading: one electricity reading, plus the input checks.

GridWatch AU — CST182.2 Project 2
"""

from dataclasses import dataclass
from datetime import datetime

VALID_REGIONS = {"NSW", "QLD", "VIC", "SA", "TAS"}

# Map NEM codes onto the short names I use everywhere else.
REGION_ALIASES = {
    "NSW1": "NSW",
    "QLD1": "QLD",
    "VIC1": "VIC",
    "SA1": "SA",
    "TAS1": "TAS",
}

# Fuels that count towards the renewable percentage.
RENEWABLE_FUELS = {
    "solar",
    "wind",
    "hydro",
    "biomass",
    "bioenergy",
    "rooftop solar",
}


class ValidationError(ValueError):
    """Bad input that can't become a valid reading."""


def normalise_region(region):
    """Clean up a region name, e.g. 'sa1 ' -> 'SA'."""
    cleaned = region.strip().upper()
    return REGION_ALIASES.get(cleaned, cleaned)


def normalise_fuel(fuel):
    """Clean up a fuel name, e.g. 'Solar ' -> 'solar'."""
    return fuel.strip().lower()


def validate_timestamp(timestamp):
    """Check the timestamp is YYYY-MM-DD HH:MM (e.g. 2026-06-30 12:00)."""
    try:
        datetime.strptime(timestamp, "%Y-%m-%d %H:%M")
    except ValueError as exc:
        raise ValidationError("Timestamp must use format YYYY-MM-DD HH:MM") from exc


def validate_positive_number(value, field_name):
    """Turn value into a float that is 0 or more."""
    # Values often arrive as text (menu input, CSV), so convert first.
    try:
        number = float(value)
    except ValueError as exc:
        raise ValidationError(f"{field_name} must be a number") from exc

    if number < 0:
        raise ValidationError(f"{field_name} cannot be negative")

    return number


@dataclass
class EnergyReading:
    """One electricity generation reading."""

    timestamp: str
    region: str
    fuel: str
    generation_mw: float
    emissions_tonnes: float

    def __post_init__(self):
        # Runs straight after __init__, so a reading is always clean + valid.
        self.timestamp = self.timestamp.strip()
        self.region = normalise_region(self.region)
        self.fuel = normalise_fuel(self.fuel)
        self.generation_mw = validate_positive_number(self.generation_mw, "Generation MW")
        self.emissions_tonnes = validate_positive_number(
            self.emissions_tonnes,
            "Emissions tonnes",
        )

        validate_timestamp(self.timestamp)

        if self.region not in VALID_REGIONS:
            allowed = ", ".join(sorted(VALID_REGIONS))
            raise ValidationError(f"Region must be one of: {allowed}")

        if not self.fuel:
            raise ValidationError("Fuel type cannot be empty")

    @property
    def is_renewable(self):
        return self.fuel in RENEWABLE_FUELS

    # to_dict / from_dict are the bridge to JSON.
    def to_dict(self):
        return {
            "timestamp": self.timestamp,
            "region": self.region,
            "fuel": self.fuel,
            "generation_mw": self.generation_mw,
            "emissions_tonnes": self.emissions_tonnes,
        }

    @classmethod
    def from_dict(cls, data):
        return cls(
            timestamp=data["timestamp"],
            region=data["region"],
            fuel=data["fuel"],
            generation_mw=data["generation_mw"],
            emissions_tonnes=data["emissions_tonnes"],
        )
