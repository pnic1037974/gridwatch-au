# GridWatch AU — Development Log

This is an honest record of how the project changed while I was building it. It
is not a polished story where everything went perfectly — it shows the real
decisions, including the ideas I dropped.

## 1. The starting idea

I wanted to do something with Australian electricity data. The basic question
that interested me was simple: *how much of each region's power is renewable?*
That felt useful and it fit the climate and clean-energy themes (SDG 7 and
SDG 13). So the first plan was "GridWatch AU — monitor Australian electricity
generation and show how green each region is."

## 2. Getting ambitious (maybe too ambitious)

Once I had the idea, I started imagining a full dashboard. I sketched and
experimented with:

- a **Flask web app** so the dashboard could run in a browser,
- a **React-style front end** with nicer charts,
- pulling **live data from a real electricity API**,
- and a more **layered code structure** with separate folders for data sources,
  storage, and the domain logic.

I actually got pieces of these working, and it was a good learning experience.
But the project was growing much faster than the assignment needed.

## 3. The reality check

This is **CST182.2 Project 2**, a Year 1 object-oriented programming assignment.
Looking at what I had, I realised a few things:

- The web/API parts were the hardest to explain in a short demo, and they were
  not really the OOP part — they were plumbing.
- A live API meant the program could break in the demo if the internet or the
  API key failed.
- The layered folder structure looked impressive but made the code harder to
  follow, which is the opposite of what a Year 1 project should be.

In short, I had built a lot, but it no longer matched the assignment. It was
time to cut back.

## 4. Simplifying

I decided to keep the *idea* but rebuild it as a clean, terminal-based program.
The useful core never changed:

- get electricity readings (from the API or sample data),
- work out the **renewable percentage** per region,
- and show clear, readable output.

The new version uses a small set of object-oriented classes that I can actually
explain in a presentation:

- `EnergyReading` — one reading, plus the rules that keep it valid,
- `OpenElectricity API helper` (`api.py`) — fetches real data and turns it into
  readings,
- `ReadingStore` — saves and loads readings as JSON,
- `GridWatchManager` — the main logic (fetch, search, sort, edit, summarise),
- `TerminalDashboard` — prints tables and simple text bar charts,
- `GridWatchCLI` — the menu the user interacts with.

Data is stored in a plain JSON file, which is easy to open and check by hand.

## 4b. Keeping the API (the part that was worth saving)

When I first cut the project down I removed the API completely and the program
only used typed-in or sample data. But the live-data idea was the most
interesting part, so I brought it back — just in the smallest possible form.

Instead of the old multi-file pipeline (separate data-source classes, an
event ledger, replay logic, and so on), the API is now **one module**, `api.py`.
It fetches the latest readings for a region and converts them straight into
`EnergyReading` objects. The hardest part of that module — turning the API's
response into our readings — is a plain function, so I can test it with a saved
fake response and never need the internet during testing.

The rule I set myself: the API adds data, but the JSON file is the dataset the
user actually manages, and the program must still run fine if the API is down.

## 4c. Adding real history (a meaningful amount of data)

A single snapshot is fine for a quick demo, but I wanted the program to manage a
*real* dataset, not five typed-in rows. The free feed only gives the last 7 days,
so I added a second fetch that uses OpenElectricity's authenticated API (with an
API key) to pull about **5 years of monthly data for every region** — roughly
1,500 readings in one action.

A couple of things I had to work out:

- The API only returns about 18 months per request, so the history fetch asks
  for the data in 12-month windows and joins them together.
- History comes back as energy (MWh) per month, but the rest of my app works in
  MW. So I convert each month's energy into an **average power (MW)** for that
  month. That keeps one consistent unit everywhere, and the renewable percentage
  still comes out right because it is just a ratio.
- The numbers got big (a region's emissions over 5 years is hundreds of millions
  of tonnes), so I widened the dashboard columns and added thousands separators.

I kept the key in a `.env` file that is not committed, and the program still runs
without it — only the history option needs it.

## 5. What happened to the old work

I did not want to throw away what I had learned, so I moved the earlier
experiments into a `legacy/` folder instead of deleting them:

- the Flask web app,
- the old layered code (data-source and storage classes),
- the old architecture notes,
- the old tests that were written for those advanced features,
- and some generated chart images and data files.

They are kept for reference and to show the direction I explored, but they are
**not** part of the final submitted program.

## 6. Where it ended up

The final project is small, testable, and runs in the terminal. It does one
thing well: it fetches real electricity data, stores it locally, and lets the
user manage it and see renewable-energy summaries clearly. I think it is a
stronger submission *because* it is simpler — I can explain every part of it, the
tests pass, and the demo still works offline using the sample data if the
internet or the API is having a bad day.

If I take this further later, the obvious next steps are fetching more than one
region at a time and drawing proper charts — but only once the simple version is
solid.

## 7. Two fixes after testing it for real

Once I had the history loaded I hit two annoying things and fixed them:

- **"No data" when run from another folder.** The data file path was relative to
  wherever I launched the program, so running it from a different folder looked
  in the wrong place and showed nothing. I changed it to find the project's
  `data/` folder from the code's own location, so it works from anywhere.
- **The menu now uses arrow keys.** Typing numbers worked but felt clunky, so I
  added the small `questionary` library to move through the menu with up/down
  arrows. If the terminal does not support it, it falls back to the numbered
  menu, so nothing breaks (and the tests still run with piped input).

## 8. An interactive dashboard

The plain text bars looked a bit flat, so I added an interactive dashboard with
the Textual library (`tui.py`): tabs for renewable percentage, generation by
fuel, a scrollable readings table, and — my favourite part — trend charts that
show renewable energy rising over the five years of history.

It does **not** add any new logic. It asks the same `GridWatchManager` for the
same summaries the text dashboard uses and just draws them with colour, so the
text dashboard still works on its own and this is an optional, prettier view. I
kept it testable too: Textual can run the app "headless" (no real screen), so a
test checks it builds and fills its table without needing a terminal.
