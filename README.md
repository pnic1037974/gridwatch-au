# GridWatch AU

GridWatch AU is an **API-backed terminal management system** for Australian
electricity data. It **fetches real electricity data from the OpenElectricity
API** — both the latest snapshot for a region and about **five years of monthly
history for every region** — saves it locally in a JSON file, and then lets you
view, search, sort, edit, and delete the saved readings, plus see a simple
renewable-energy percentage dashboard.

It was built for **CST182.2 Project 2 — Custom Management System**, and it uses
object-oriented programming with a small set of clear classes.

The API provides new data; the JSON file is the local dataset you manage from
the terminal. The program does **not** need the API to run — you can also load
built-in sample data, and if a fetch fails your saved data is left untouched.

The project connects to two United Nations Sustainable Development Goals:

- **SDG 7 — Affordable and Clean Energy**
- **SDG 13 — Climate Action**

## Features

- Fetch the latest electricity readings for a region from the OpenElectricity API
- Fetch about 5 years of monthly history for all regions in one action
- Load built-in sample data (works offline, good for a quick demo)
- Save readings locally in a JSON file (duplicate readings are skipped)
- Browse readings in an interactive table — scroll with the arrow keys, sort
  with the number keys, and filter live by typing (no more dumping every row)
- Search readings by region or by fuel type (opens the same interactive table)
- Sort readings by region, fuel, generation, emissions, or timestamp
- Edit / update a saved reading
- Delete a saved reading by its number
- Show a renewable-energy percentage dashboard with simple text bar charts
- Show total generation by fuel type
- Open an interactive dashboard (colourful, tabbed, with renewable trend charts)
- Export a summary to a JSON file
- Clear all readings (with confirmation) to start fresh
- Friendly error handling for bad input, network/API problems, and broken files

## Install

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -e ".[dev]"
```

### API key (only needed for the history option)

The "latest snapshot" fetch uses a free public feed and needs no key. The
**5-year history** option uses the authenticated OpenElectricity API, so it
needs an API key. Put it in a `.env` file in the project root (see `.env.example`):

```text
OPENELECTRICITY_API_KEY=your_key_here
```

You can get a free key from <https://platform.openelectricity.org.au>. Everything
except the history option still works without a key.

## Run

```bash
python -m gridwatch.cli
```

Or, after installing, just:

```bash
gridwatch
```

You can run it from any folder — it always uses the project's `data/` file.

Navigation is arrow-key based throughout: use **up/down** and **Enter** for the
menu, and the prompts that follow (region, fuel, sort field, etc.) are also
pick-from-a-list rather than typed. On a terminal that does not support it, it
falls back to numbered prompts.

```text
1. Fetch latest data from API
2. Fetch 5 years of history from API
3. Load sample data
4. View all readings
5. Search by region
6. Search by fuel
7. Sort readings
8. Edit reading
9. Delete reading
10. Show renewable dashboard
11. Show generation by fuel
12. Open interactive dashboard
13. Export summary
14. Clear all readings
0. Exit
```

The interactive dashboard (option 12) opens a full-screen, colourful view with
tabs for renewable percentage, generation by fuel, a scrollable readings table,
and renewable-trend charts over time. A **timeframe** dropdown at the top lets
you focus on a single year or the last few months, and every tab updates to
match. Press `q` to return to the menu. You can also open it directly:

```bash
gridwatch-dashboard
```

A good demo with real data is:

```
2    # Fetch 5 years of history (needs an API key + internet)
12   # Open interactive dashboard (the showpiece)
10   # Show renewable dashboard (the simple text version)
13   # Export summary
```

No internet or no key? Use option **3** (load sample data) instead — the rest of
the demo works exactly the same. If a fetch fails, the program shows a friendly
message and keeps whatever is already saved.

## Test

```bash
pytest
```

## Example dashboard output

Built from a real 5-year history fetch (renewable share by region):

```text
GRIDWATCH AU — RENEWABLE ENERGY DASHBOARD
TAS  RENEWABLE %  98.5  |||||||||||||||||||||||||||||||||||||||   MW     69,737.0  EMISSIONS        495,641.9t
SA   RENEWABLE %  75.0  ||||||||||||||||||||||||||||||            MW     94,131.7  EMISSIONS      8,553,875.2t
VIC  RENEWABLE %  38.7  |||||||||||||||                           MW    362,505.4  EMISSIONS    189,218,278.1t
NSW  RENEWABLE %  34.0  ||||||||||||||                            MW    483,797.6  EMISSIONS    207,842,363.3t
QLD  RENEWABLE %  27.5  |||||||||||                               MW    448,602.8  EMISSIONS    202,039,289.7t
```

(MW is the sum of monthly average generation; emissions are the total tonnes of
CO₂ over the period. Tasmania is almost all hydro, so it tops the list.)

## Project structure

```text
src/gridwatch/
  __init__.py     # marks the package
  models.py       # EnergyReading class and validation
  api.py          # fetches latest + 5-year history from OpenElectricity
  storage.py      # JSON file storage
  manager.py      # main management logic (fetch, search, sort, edit, summaries)
  dashboard.py    # formatted terminal tables and bar charts (text)
  tui.py          # interactive Textual dashboard (colourful, tabbed)
  cli.py          # terminal menu (run this)

tests/
  test_models.py
  test_storage.py
  test_manager.py
  test_api.py     # API mapping tested with fake responses (no network)
  test_tui.py     # dashboard, run headless (no terminal needed)

data/
  readings.json         # your saved readings (created at runtime)
  example_readings.csv  # a small sample of the data format

.env.example      # copy to .env and add your API key for the history option
```

## Documentation

More detail about the project lives in the `docs/` folder:

- [docs/PRD.md](docs/PRD.md) — what the project is and what it must do
- [docs/TODO.md](docs/TODO.md) — remaining work and demo checklist
- [docs/DEVELOPMENT_LOG.md](docs/DEVELOPMENT_LOG.md) — how the project changed over time
- [docs/PRESENTATION_NOTES.md](docs/PRESENTATION_NOTES.md) — notes for the class demo

## A note on `legacy/`

Earlier on I explored bigger ideas — a Flask web app, a React-style dashboard,
and a more layered "pipeline" structure. They were more than this assignment
needed, so I moved them into `legacy/` as earlier exploration and possible future
directions.

I kept the interesting bits: fetching real electricity data from the
OpenElectricity API (`api.py`), and an interactive Textual dashboard (`tui.py`)
as an optional, prettier view. The core is still the simple terminal app in
`src/gridwatch/`.
