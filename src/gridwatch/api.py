"""Fetch real electricity data from OpenElectricity.

Two fetches: the free 7-day snapshot (no key) and ~5 years of monthly history
(needs an API key). map_payload / map_history do the conversion and take a plain
dict, so I can test them with a fake response and no network.

GridWatch AU — CST182.2 Project 2
"""

import calendar
import json
import os
import re
import urllib.error
import urllib.request
from datetime import datetime, timedelta
from pathlib import Path
from urllib.parse import urlencode

from gridwatch.models import VALID_REGIONS, EnergyReading, normalise_region

# Free 7-day power feed for one region (no key needed).
BASE_URL = "https://data.openelectricity.org.au/v4/stats/au/NEM/{code}/power/7d.json"

# Authenticated endpoint for monthly history (needs a key).
HISTORY_URL = "https://api.openelectricity.org.au/v4/data/network/NEM"

USER_AGENT = "gridwatch-au/0.4 (CST182.2 student project)"

# The API uses NEM codes (NSW1); I use short names (NSW).
NEM_CODES = {"NSW": "NSW1", "QLD": "QLD1", "VIC": "VIC1", "SA": "SA1", "TAS": "TAS1"}

# Squash the API's detailed fuel types into the simple names I use.
FUEL_MAP = {
    "solar_utility": "solar",
    "solar_rooftop": "solar",
    "wind": "wind",
    "hydro": "hydro",
    "gas_ccgt": "gas",
    "gas_ocgt": "gas",
    "gas_recip": "gas",
    "gas_steam": "gas",
    "coal_black": "coal",
    "coal_brown": "coal",
    "distillate": "distillate",
    "bioenergy_biomass": "bioenergy",
    "bioenergy_biogas": "bioenergy",
}

# History feed names fuels differently. Keep real generation, skip storage/load.
HISTORY_FUEL_MAP = {
    "coal": "coal",
    "gas": "gas",
    "solar": "solar",
    "wind": "wind",
    "hydro": "hydro",
    "bioenergy": "bioenergy",
    "distillate": "distillate",
}

_INTERVAL_UNITS = {"m": 1, "h": 60, "d": 1440}


class ApiError(Exception):
    """Couldn't fetch or understand the API response."""


def _nem_code(region):
    # 'SA' or 'sa1' -> 'SA1'.
    cleaned = region.strip().upper()
    if cleaned in NEM_CODES:
        return NEM_CODES[cleaned]
    if cleaned in NEM_CODES.values():
        return cleaned
    allowed = ", ".join(sorted(NEM_CODES))
    raise ApiError(f"Region must be one of: {allowed}")


def _parse_interval(text):
    # '5m' -> 5, '1h' -> 60, anything odd -> None.
    if not isinstance(text, str):
        return None
    match = re.fullmatch(r"(\d+)([mhd])", text.strip())
    if not match:
        return None
    return int(match.group(1)) * _INTERVAL_UNITS[match.group(2)]


def _latest_point(history):
    # Last real (value, timestamp) in a series, working out the time from
    # start + interval * position. Walk back over any trailing gaps.
    data = history.get("data") or []
    interval = _parse_interval(history.get("interval"))
    start_text = history.get("start")
    if not data or interval is None or not start_text:
        return None

    try:
        start = datetime.fromisoformat(start_text)
    except (TypeError, ValueError):
        return None

    for i in range(len(data) - 1, -1, -1):
        value = data[i]
        if value is None:
            continue
        try:
            value = float(value)
        except (TypeError, ValueError):
            continue
        timestamp = start + timedelta(minutes=interval * i)
        return value, timestamp

    return None


def map_payload(payload, region):
    """7-day snapshot -> one reading per fuel (latest interval)."""
    series_list = payload.get("data") if isinstance(payload, dict) else None
    if not isinstance(series_list, list):
        raise ApiError("Unexpected API response: 'data' is missing")

    short_region = normalise_region(region)

    generation = {}
    emissions = {}
    latest_timestamp = None

    for series in series_list:
        if not isinstance(series, dict):
            continue

        fuel = FUEL_MAP.get(series.get("fuel_tech"))
        if fuel is None:
            continue  # imports, exports, demand, temperature, etc.

        point = _latest_point(series.get("history") or {})
        if point is None:
            continue
        value, timestamp = point

        if series.get("type") == "power":
            generation[fuel] = generation.get(fuel, 0.0) + value
            if latest_timestamp is None or timestamp > latest_timestamp:
                latest_timestamp = timestamp
        elif series.get("type") == "emissions":
            emissions[fuel] = emissions.get(fuel, 0.0) + value

    if not generation or latest_timestamp is None:
        raise ApiError("No usable generation data in the API response")

    stamp = latest_timestamp.strftime("%Y-%m-%d %H:%M")

    readings = []
    for fuel, mw in generation.items():
        if mw < 0:
            continue  # odd negative snapshot (e.g. net battery)
        readings.append(
            EnergyReading(
                timestamp=stamp,
                region=short_region,
                fuel=fuel,
                generation_mw=mw,
                emissions_tonnes=max(emissions.get(fuel, 0.0), 0.0),
            )
        )

    return readings


def fetch_latest(region, *, timeout=20.0):
    """Get the latest snapshot for a region. Raises ApiError on any failure."""
    code = _nem_code(region)
    url = BASE_URL.format(code=code)
    request = urllib.request.Request(url, headers={"User-Agent": USER_AGENT})

    try:
        with urllib.request.urlopen(request, timeout=timeout) as response:
            raw = response.read().decode("utf-8")
    except (urllib.error.URLError, TimeoutError, OSError) as exc:
        raise ApiError(f"Could not reach the API for {code}: {exc}") from exc

    try:
        payload = json.loads(raw)
    except json.JSONDecodeError as exc:
        raise ApiError(f"The API did not return valid JSON for {code}") from exc

    return map_payload(payload, region)


# --- Historical data (monthly, last few years) — needs the API key. ---------


def _api_key():
    key = os.environ.get("OPENELECTRICITY_API_KEY")
    if key:
        return key.strip()

    # Otherwise read it from a .env file in the project root.
    env_file = Path(__file__).resolve().parents[2] / ".env"
    if env_file.exists():
        for line in env_file.read_text(encoding="utf-8").splitlines():
            if line.startswith("OPENELECTRICITY_API_KEY="):
                return line.split("=", 1)[1].strip()

    raise ApiError("No API key found. Set OPENELECTRICITY_API_KEY or add it to a .env file.")


def _months_before(when, months):
    # Date `months` whole months before the first of `when`'s month.
    total = (when.year * 12 + (when.month - 1)) - months
    year, month = divmod(total, 12)
    return datetime(year, month + 1, 1)


def map_history(payload):
    """Monthly energy+emissions payload -> one reading per region/fuel/month."""
    if not isinstance(payload, dict) or not isinstance(payload.get("data"), list):
        raise ApiError("Unexpected API response: 'data' is missing")

    # Collect energy (MWh) and emissions (t) per region/fuel/month.
    buckets = {}
    for block in payload["data"]:
        metric = block.get("metric")
        for series in block.get("results", []):
            columns = series.get("columns", {})
            fuel = HISTORY_FUEL_MAP.get(columns.get("fueltech_group"))
            region = normalise_region(columns.get("region") or "")
            if fuel is None or region not in VALID_REGIONS:
                continue

            for point in series.get("data", []):
                if not point or len(point) < 2 or point[1] is None:
                    continue
                try:
                    when = datetime.fromisoformat(point[0])
                    value = float(point[1])
                except (TypeError, ValueError):
                    continue

                stamp = when.strftime("%Y-%m-%d %H:%M")
                bucket = buckets.setdefault(
                    (region, fuel, stamp),
                    {"energy": 0.0, "emissions": 0.0, "when": when},
                )
                if metric == "energy":
                    bucket["energy"] += value
                elif metric == "emissions":
                    bucket["emissions"] += value

    readings = []
    for (region, fuel, stamp), bucket in buckets.items():
        energy_mwh = bucket["energy"]
        if energy_mwh <= 0:
            continue  # no real generation that month

        # Convert the month's energy to an average MW so units match the rest
        # of the app: MW = MWh / hours in the month.
        when = bucket["when"]
        hours = calendar.monthrange(when.year, when.month)[1] * 24
        average_mw = energy_mwh / hours

        readings.append(
            EnergyReading(
                timestamp=stamp,
                region=region,
                fuel=fuel,
                generation_mw=average_mw,
                emissions_tonnes=max(bucket["emissions"], 0.0),
            )
        )

    return readings


def _fetch_window(api_key, start, end):
    # One date window of monthly data from the authenticated API.
    params = urlencode(
        {
            "metrics": ["energy", "emissions"],
            "interval": "1M",
            "date_start": start.strftime("%Y-%m-%dT00:00:00"),
            "date_end": end.strftime("%Y-%m-%dT00:00:00"),
            "primary_grouping": "network_region",
            "secondary_grouping": "fueltech_group",
        },
        doseq=True,  # repeat the metrics key for each metric
    )
    url = f"{HISTORY_URL}?{params}"
    request = urllib.request.Request(
        url, headers={"Authorization": f"Bearer {api_key}", "User-Agent": USER_AGENT}
    )

    try:
        with urllib.request.urlopen(request, timeout=60) as response:
            raw = response.read().decode("utf-8")
    except (urllib.error.URLError, TimeoutError, OSError) as exc:
        raise ApiError(f"Could not reach the history API: {exc}") from exc

    try:
        return json.loads(raw)
    except json.JSONDecodeError as exc:
        raise ApiError("The history API did not return valid JSON") from exc


def fetch_history(years=5, *, api_key=None, fetch_window=None, today=None):
    """Get the last few years of monthly readings for all regions.

    The API only returns ~18 months at a time, so I pull it in 12-month windows
    and join them. fetch_window/today are swappable so tests skip the network.
    """
    api_key = api_key or _api_key()
    fetch_window = fetch_window or (lambda start, end: _fetch_window(api_key, start, end))
    today = today or datetime.now()

    readings = []
    window_end = datetime(today.year, today.month, 1)
    remaining = years * 12

    while remaining > 0:
        span = min(12, remaining)
        window_start = _months_before(window_end, span)
        readings.extend(map_history(fetch_window(window_start, window_end)))
        window_end = window_start
        remaining -= span

    return readings
