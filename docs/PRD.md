# GridWatch AU — Product Requirements (PRD)

## Project title

GridWatch AU — a terminal-based management system for Australian electricity
generation readings.

## Assignment context

This project was built for **CST182.2 Project 2 — Custom Management System**.
The goal of the assignment is to design and build an object-oriented management
system that a single user can run and demonstrate.

This document describes a deliberately simple version. The project started as a
much bigger dashboard idea and was then reduced to a clear, terminal-based OOP
program that fits the Year 1 scope. It still keeps one useful piece of the
original plan — fetching real electricity data from an online API — but as an
optional data source, not a web platform. See
[DEVELOPMENT_LOG.md](DEVELOPMENT_LOG.md) for that story.

## Problem being solved

Australia's electricity comes from a mix of sources — some renewable (solar,
wind, hydro) and some not (coal, gas). It is hard to get a quick feel for how
"green" a region is just by looking at raw numbers. GridWatch AU lets a user
record generation readings and instantly see the renewable percentage for each
region in a clear table and bar chart.

## Target user

A student, teacher, or curious person who wants to keep a small set of
electricity readings and look at simple renewable-energy summaries. It is a
single-user program run from the terminal — no login, server, or website.

## Project goals

- Be easy to run with one command.
- Use clean object-oriented Python that a Year 1 student can explain.
- Store data in a simple, human-readable JSON file.
- Give clear, readable output in the terminal.
- Handle bad input gracefully instead of crashing.
- Include tests for the important logic.

## Data sources

There are three ways to get readings into the program:

- **Fetch latest from the API** — pull the most recent snapshot for one region
  from the free OpenElectricity feed (no API key needed).
- **Fetch history from the API** — pull about five years of monthly data for all
  regions from the authenticated OpenElectricity API (needs a free API key).
  This is how you get a large, real dataset to work with.
- **Sample data** — a built-in set of readings that works offline, so the
  program can always be demonstrated even without internet or a key.

Once readings are saved into the JSON file, that file is the local dataset the
user manages (view, search, sort, edit, delete, export).

To keep all the values in the same unit, monthly history (which the API returns
as energy in MWh) is stored as the **average power (MW) for that month**, the
same unit used by the snapshot fetch and the sample data.

## Core features

1. **Fetch latest data from the API** for a region and save the new readings.
2. **Fetch 5 years of history** for all regions and save the new monthly readings.
3. **Load sample data** as an offline fallback / demo source.
4. **Save and load** readings from a local JSON file, skipping duplicates.
5. **View all readings** in a formatted terminal table.
6. **Search** readings by region or by fuel type.
7. **Sort** readings by region, fuel, generation, emissions, or timestamp.
8. **Edit / update** a saved reading.
9. **Delete a reading** by the number shown in the table.
10. **Renewable dashboard** — renewable percentage per region, shown with simple
    text bar charts.
11. **Generation by fuel** — totals for each fuel type.
12. **Interactive dashboard** — a colourful, tabbed Textual view with renewable
    bars, a scrollable readings table, and renewable trend charts over time. An
    optional, prettier view of the same data; the text dashboard still works too.
13. **Export a summary** to a JSON file.
14. **Clear all readings** (with a confirmation) to start from an empty dataset.

## Non-goals

To keep the project inside the Year 1 scope, GridWatch AU intentionally does
**not** include:

- a web dashboard (Flask) or a React front end
- a real database server (SQLite, DuckDB, Parquet, etc.)
- scheduled jobs or automatic data publishing
- a layered "ports and adapters" / pipeline code structure

The API is used in the smallest possible way: one module that fetches data and
turns it into readings. Earlier, larger experiments (Flask, React, the layered
pipeline) were kept in the `legacy/` folder for reference but are not part of the
final app.

A duplicate reading is treated as the same **timestamp + region + fuel**, so
fetching the same region twice does not create copies.

## Data model

The program stores one type of object, an **EnergyReading**, which holds:

| Field             | Meaning                              | Example            |
| ----------------- | ------------------------------------ | ------------------ |
| `timestamp`       | when the reading was taken           | `2026-06-30 12:00` |
| `region`          | one of NSW, QLD, VIC, SA, TAS        | `VIC`              |
| `fuel`            | fuel type, e.g. solar, wind, coal    | `solar`            |
| `generation_mw`   | generation in megawatts (≥ 0)        | `500.0`            |
| `emissions_tonnes`| emissions in tonnes (≥ 0)            | `20.0`             |

Readings are saved as a list of these objects in `data/readings.json`.

## Error handling requirements

- Reject an unknown region (only NSW, QLD, VIC, SA, TAS are allowed).
- Reject negative generation or emissions.
- Reject a timestamp that is not in `YYYY-MM-DD HH:MM` format.
- Reject an empty fuel type.
- Give a clear message if the JSON file is missing or broken.
- If the API or network fails, show a friendly message, keep the saved data
  unchanged, and let the program carry on. The API is never required for the
  program to run.
- If the history option is used without an API key, explain clearly that a key
  is needed (in `OPENELECTRICITY_API_KEY` or a `.env` file).
- Give a clear message if the user tries to edit or delete a reading number that
  does not exist.

The program should show a friendly message and keep running, not crash.

## Testing approach

The project uses `pytest`. Tests cover the most important logic:

- **models** — valid readings are created, region codes like `VIC1` are
  accepted, and bad input raises a validation error.
- **storage** — readings can be saved and loaded back (round-trip), a missing
  file returns an empty list, and deleting and updating work.
- **manager** — searching, sorting, editing, and the duplicate-skipping on
  fetch all work, and the renewable percentage and fuel totals are correct.
- **api** — both the latest snapshot mapping and the monthly history mapping are
  tested with fake responses (no real network), including the MWh-to-MW
  conversion and the way the history is fetched in 12-month windows.

Tests use a temporary folder and fake fetchers, so they never touch the real
data file or the internet.

## Future improvements

These are ideas for later, not part of the current submission:

- let the user choose how many years of history to fetch
- draw proper charts with a plotting library
- compare renewable trends over time
- add more regions or more fuel detail
