# GridWatch AU — TODO

A short, practical list to get the project ready for submission and the class
demo.

## Must finish before submission

- [ ] Double-check every menu option works by hand (fetch, sort, edit, delete).
- [ ] Make sure `pytest` passes with no failures.
- [ ] Make sure `ruff check src tests` is clean.
- [ ] Read through the comments and docstrings one more time for clarity.
- [ ] Confirm the README install/run/test steps work on a fresh checkout.
- [ ] Test the latest-snapshot fetch once with real internet (option 1, `SA`).
- [ ] Test the 5-year history fetch once (option 2) with the API key set.
- [ ] Test that fetching with no internet/key shows a friendly message, not a crash.

## Nice to have

- [ ] Add a short example of the "generation by fuel" output to the README.
- [ ] Tidy any leftover wording in the docs.

## Presentation / demo checklist

- [ ] Open a clean terminal in the project folder.
- [ ] Activate the virtual environment.
- [ ] Run `python -m gridwatch.cli`.
- [ ] Option 2 — fetch 5 years of history (if internet + key), or option 3 for
      sample data as a safe fallback.
- [ ] Option 10 — show the renewable dashboard (the best visual).
- [ ] Option 7 — sort readings (e.g. by generation) to show the data managing.
- [ ] Option 8 — edit a reading live to show validation and "keep old value".
- [ ] Option 12 — export the summary and open the JSON file.
- [ ] Explain the classes briefly: reading, api, store, manager, dashboard, CLI.

## Known limitations

- Data is stored in one JSON file, so it is meant for a few thousand readings.
- Only five regions are supported (NSW, QLD, VIC, SA, TAS).
- History is stored monthly (one reading per region/fuel/month), not finer.
- Mixing history with the latest snapshot mixes monthly and instant values, so
  for a clean dashboard it is best to use one source at a time (option 13 clears
  the data so you can switch sources cleanly).
- The renewable list is fixed in the code, not configurable by the user.
- The history option needs internet and an API key; without them, use sample data.

## Future ideas

- Let the user pick how many years of history to fetch.
- Draw real charts with a plotting library.
- Show how renewable percentage changes over time.
