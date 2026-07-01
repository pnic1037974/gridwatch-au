# GridWatch AU — Presentation Notes

Quick notes for demoing the project in class. Aim for about 5 minutes.

## One-sentence summary

"GridWatch AU is a terminal program that fetches real Australian electricity data
from an API, saves it locally, and shows how much of each region's power is
renewable."

## Why it matters (SDGs)

- **SDG 7 — Affordable and Clean Energy**: it highlights how much power comes
  from clean sources like solar, wind, and hydro.
- **SDG 13 — Climate Action**: it shows emissions alongside generation, so you
  can see the trade-off between regions.

## Before the demo

- [ ] Terminal open in the project folder.
- [ ] Virtual environment activated.
- [ ] `pip install -e ".[dev]"` already done.
- [ ] (Optional) delete `data/readings.json` so I start from a clean slate.
- [ ] Is internet + the API key set up? If yes, fetch real history (option 2).
      If not, use sample data (option 3). The demo works either way.

## Live demo order

1. `python -m gridwatch.cli` — show the menu.
2. **Option 2** — fetch 5 years of real history (needs internet + API key). Point
   out it downloaded ~1,500 monthly readings and skipped duplicates. If offline,
   use **Option 3** (sample data) instead.
3. **Option 12** — open the interactive dashboard. The showpiece: use the tabs
   (Renewable %, By fuel, Readings, Trends), scroll the readings table, and show
   the Trends tab where you can *see* renewable energy rising over five years.
   Change the **Timeframe** dropdown (e.g. to a single year) and point out that
   every tab updates. Tasmania is almost all green (hydro). Press `q` to come back.
4. **Option 10** — the text dashboard, to show it also works without the fancy
   view (good fallback on a basic terminal).
5. **Option 7** — sort readings (e.g. by generation) to show managing the data.
6. **Option 8** — edit a reading live. Press Enter on some fields to show it
   keeps the old value, and type a bad region (like `WA`) to show validation.
7. **Option 13** — export the summary, then open `data/summary.json`.

## The OOP part to highlight

Small classes/modules, each with one job:

- `EnergyReading` — one reading + validation rules.
- `api.py` — fetches the latest snapshot and 5-year history, turning both into
  readings (and converting monthly energy into average MW).
- `ReadingStore` — reads and writes the JSON file.
- `GridWatchManager` — the main logic (fetch, search, sort, edit, summarise).
- `TerminalDashboard` — prints tables and bar charts.
- `GridWatchDashboard` (tui.py) — the optional interactive Textual dashboard.
- `GridWatchCLI` — the menu loop.

Good line to say: "Each part only does one thing, so the program is easy to
follow and easy to test."

## Testing

- Run `pytest` to show it passes.
- Mention the tests cover validation, saving/loading, sorting/editing, and the
  API mapping — and that the API test uses a fake response, so no internet is
  needed to run the tests.

## If asked "why not a website?"

Be honest: I tried a Flask/React dashboard first, but that was too big for this
assignment and harder to explain. I simplified it to a clear terminal program and
moved those experiments into `legacy/`. I kept the genuinely useful part — the
live data fetch — as one small module. The full story is in
`docs/DEVELOPMENT_LOG.md`.

## Likely questions

- *Where is the data stored?* — In `data/readings.json`, a plain text JSON file.
- *What if the internet is down?* — Fetching shows a friendly message and your
  saved data is unchanged; the sample data still works.
- *What if I type something wrong?* — The program shows a message and keeps
  running.
- *Does fetching twice make duplicates?* — No. A duplicate is the same
  timestamp, region, and fuel, and those are skipped.
