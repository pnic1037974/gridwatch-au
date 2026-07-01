"""The interactive dashboard (Textual): a prettier view of the same data.

No new logic — it just asks GridWatchManager for the same summaries and draws
them with colour, tabs, a scrollable table, and trend charts. Run it from the
menu or on its own with `gridwatch-dashboard`.

GridWatch AU — CST182.2 Project 2
"""

from rich.table import Table
from rich.text import Text
from textual.app import App, ComposeResult
from textual.containers import Horizontal, Vertical, VerticalScroll
from textual.widgets import (
    DataTable,
    Footer,
    Header,
    Input,
    Label,
    Select,
    Sparkline,
    Static,
    TabbedContent,
    TabPane,
)

from gridwatch.manager import GridWatchManager
from gridwatch.models import RENEWABLE_FUELS

# Fixed region order for the trends tab.
_REGION_ORDER = ["NSW", "QLD", "VIC", "SA", "TAS"]


def _filter_by_timeframe(readings, timeframe):
    """Keep only the readings inside the chosen timeframe."""
    if timeframe == "All time":
        return readings
    if timeframe.startswith("Year "):
        year = timeframe.split()[1]
        return [r for r in readings if r.timestamp[:4] == year]
    if timeframe.startswith("Last "):
        # "Last 12 months" -> the 12 most recent months that exist in the data.
        count = int(timeframe.split()[1])
        months = sorted({r.timestamp[:7] for r in readings})
        keep = set(months[-count:])
        return [r for r in readings if r.timestamp[:7] in keep]
    return readings


def _timeframe_options(readings):
    """Build the list of timeframe choices from the years present in the data."""
    years = sorted({r.timestamp[:4] for r in readings}, reverse=True)
    labels = ["All time", "Last 12 months", "Last 24 months"]
    labels += [f"Year {year}" for year in years]
    return labels


def _bar(percent, width=30):
    # Colour by how green: green / yellow / red.
    percent = max(0.0, min(100.0, percent))
    filled = round(percent / 100 * width)
    colour = "green" if percent >= 60 else "yellow" if percent >= 35 else "red"
    return Text("█" * filled + "░" * (width - filled), style=colour)


def _renewable_trend(readings, region):
    # Monthly renewable % for one region, oldest month first.
    by_month = {}
    for reading in readings:
        if reading.region != region:
            continue
        month = reading.timestamp[:7]  # YYYY-MM
        totals = by_month.setdefault(month, [0.0, 0.0])  # [renewable, total]
        totals[1] += reading.generation_mw
        if reading.fuel in RENEWABLE_FUELS:
            totals[0] += reading.generation_mw

    months = sorted(by_month)
    return [
        (by_month[m][0] / by_month[m][1] * 100) if by_month[m][1] > 0 else 0.0
        for m in months
    ]


class GridWatchDashboard(App):
    """Interactive dashboard for the saved readings."""

    TITLE = "GridWatch AU"
    SUB_TITLE = "Australian electricity — interactive dashboard"

    CSS = """
    Screen { background: $surface; }
    #controls { height: auto; padding: 0 2; }
    #tf-label { padding: 1 1 0 0; width: auto; }
    #timeframe { width: 24; }
    TabPane { padding: 1 2; }
    DataTable { height: 1fr; }
    .panel { padding: 1 0; }
    .region-label { text-style: bold; color: $accent; padding-top: 1; }
    .hint { color: $text-muted; }
    Sparkline { height: 3; margin-bottom: 1; }
    Sparkline > .sparkline--max-color { color: $success; }
    Sparkline > .sparkline--min-color { color: $warning; }
    """

    BINDINGS = [
        ("q", "quit", "Quit"),
        ("r", "refresh_data", "Refresh"),
    ]

    def __init__(self, manager=None):
        super().__init__()
        # Same manager and saved data as the rest of the app.
        self.manager = manager or GridWatchManager()
        self.timeframe = "All time"
        self._all_readings = self.manager.get_all_readings()
        self._initialised = False  # ignore the Select's change event during mount
        self._load()

    def _load(self):
        # Everything is computed from the readings inside the chosen timeframe.
        self.readings = _filter_by_timeframe(self._all_readings, self.timeframe)
        self.summary = self.manager.summary_by_region(self.readings)
        self.fuels = self.manager.fuel_totals(self.readings)

    def compose(self) -> ComposeResult:
        yield Header(show_clock=True)
        with Horizontal(id="controls"):
            yield Label("Timeframe:", id="tf-label")
            yield Select(
                [(label, label) for label in _timeframe_options(self._all_readings)],
                value=self.timeframe,
                allow_blank=False,
                id="timeframe",
            )
        with TabbedContent(initial="tab-renew"):
            with TabPane("Renewable %", id="tab-renew"):
                yield VerticalScroll(Static(self._renewable_panel(), classes="panel"))
            with TabPane("By fuel", id="tab-fuel"):
                yield VerticalScroll(Static(self._fuel_panel(), classes="panel"))
            with TabPane("Readings", id="tab-table"):
                yield DataTable(id="readings-table", zebra_stripes=True, cursor_type="row")
            with TabPane("Trends", id="tab-trend"):
                yield VerticalScroll(*self._trend_widgets(), id="trend-body")
        yield Footer()

    def on_mount(self):
        # Fill the table once the widgets exist.
        self._fill_table()
        self._initialised = True

    # ----- panels --------------------------------------------------------

    def _renewable_panel(self):
        if not self.summary:
            return Text("No readings yet — fetch or load data from the menu first.", style="dim")

        table = Table(title="Renewable energy by region", expand=True)
        table.add_column("Region", style="bold")
        table.add_column("Renewable", justify="right")
        table.add_column("Share")
        table.add_column("Avg MW", justify="right")
        table.add_column("Emissions (t)", justify="right")

        ordered = sorted(
            self.summary.items(),
            key=lambda item: item[1]["renewable_percent"],
            reverse=True,
        )
        for region, values in ordered:
            percent = values["renewable_percent"]
            table.add_row(
                region,
                f"{percent:.1f}%",
                _bar(percent),
                f"{values['total_mw']:,.0f}",
                f"{values['emissions_tonnes']:,.0f}",
            )
        return table

    def _fuel_panel(self):
        if not self.fuels:
            return Text("No readings yet — fetch or load data from the menu first.", style="dim")

        total = sum(self.fuels.values()) or 1.0
        table = Table(title="Generation by fuel", expand=True)
        table.add_column("Fuel", style="bold")
        table.add_column("Avg MW", justify="right")
        table.add_column("Share", justify="right")
        table.add_column("")

        for fuel, mw in sorted(self.fuels.items(), key=lambda item: item[1], reverse=True):
            percent = mw / total * 100
            colour = "green" if fuel in RENEWABLE_FUELS else "red"
            table.add_row(
                Text(fuel, style=colour),
                f"{mw:,.0f}",
                f"{percent:.1f}%",
                _bar(percent),
            )
        return table

    def _trend_widgets(self):
        # One labelled sparkline per region.
        if not self.readings:
            return [Static(Text("No readings yet — fetch or load data first.", style="dim"))]

        widgets = [Static(Text("Renewable % over time (each region)", style="bold"))]
        regions = [r for r in _REGION_ORDER if any(rd.region == r for rd in self.readings)]
        for region in regions:
            series = _renewable_trend(self.readings, region)
            latest = series[-1] if series else 0.0
            widgets.append(Label(f"{region} — now {latest:.0f}% renewable", classes="region-label"))
            # A flat line needs at least two points to draw, so pad if needed.
            widgets.append(Sparkline(series if len(series) > 1 else series * 2))
        return [Vertical(*widgets)]

    def _fill_table(self):
        # Every reading into the scrollable table.
        table = self.query_one("#readings-table", DataTable)
        table.clear(columns=True)
        table.add_columns("Time", "Region", "Fuel", "MW", "Emissions (t)")
        for reading in self.readings:
            fuel_colour = "green" if reading.fuel in RENEWABLE_FUELS else "red"
            table.add_row(
                reading.timestamp,
                reading.region,
                Text(reading.fuel, style=fuel_colour),
                f"{reading.generation_mw:,.1f}",
                f"{reading.emissions_tonnes:,.1f}",
            )

    # ----- actions -------------------------------------------------------

    async def _redraw(self):
        # Update every tab from the currently loaded (timeframe-filtered) data.
        self.query_one("#tab-renew Static", Static).update(self._renewable_panel())
        self.query_one("#tab-fuel Static", Static).update(self._fuel_panel())
        self._fill_table()
        body = self.query_one("#trend-body")
        await body.remove_children()
        await body.mount(*self._trend_widgets())

    async def on_select_changed(self, event):
        # The timeframe dropdown changed: re-filter and redraw.
        if not self._initialised:
            return
        self.timeframe = event.value
        self._load()
        await self._redraw()

    async def action_refresh_data(self):
        # Re-read from disk in case the data changed, then redraw.
        self._all_readings = self.manager.get_all_readings()
        self._load()
        await self._redraw()


class ReadingsViewer(App):
    """A scrollable, sortable, filterable table of readings.

    Scroll with the arrow keys / PgUp / PgDn, sort with the number keys, reverse
    with 'o', and filter by typing in the box ('/' to jump to it). 'q' goes back.
    """

    TITLE = "GridWatch AU"

    CSS = """
    #filter { dock: top; margin: 0 1; }
    DataTable { height: 1fr; }
    """

    BINDINGS = [
        ("q", "quit", "Back"),
        ("slash", "focus_filter", "Filter"),
        ("escape", "focus_table", "Table"),
        ("o", "toggle_order", "Reverse"),
        ("1", "sort('region')", "Region"),
        ("2", "sort('fuel')", "Fuel"),
        ("3", "sort('generation')", "Gen"),
        ("4", "sort('emissions')", "Emissions"),
        ("5", "sort('timestamp')", "Time"),
    ]

    SORT_GETTERS = {
        "region": lambda r: r.region,
        "fuel": lambda r: r.fuel,
        "generation": lambda r: r.generation_mw,
        "emissions": lambda r: r.emissions_tonnes,
        "timestamp": lambda r: r.timestamp,
    }

    def __init__(
        self, readings, title="Readings", sort_field="timestamp", reverse=False, pick=False
    ):
        super().__init__()
        self.all_readings = readings
        self.view_title = title
        self.sort_field = sort_field
        self.reverse = reverse
        self.filter_text = ""
        self.pick = pick  # when True, Enter selects a row and returns it
        self._current_rows = []

    def compose(self) -> ComposeResult:
        yield Header()
        yield Input(placeholder="Filter by region or fuel — press / to type here", id="filter")
        yield DataTable(id="table", zebra_stripes=True, cursor_type="row")
        yield Footer()

    def on_mount(self):
        table = self.query_one("#table", DataTable)
        table.add_columns("Time", "Region", "Fuel", "MW", "Emissions (t)")
        self._refresh()
        table.focus()

    def _visible_rows(self):
        rows = self.all_readings
        if self.filter_text:
            needle = self.filter_text.lower()
            rows = [r for r in rows if needle in r.region.lower() or needle in r.fuel.lower()]
        return sorted(rows, key=self.SORT_GETTERS[self.sort_field], reverse=self.reverse)

    def _refresh(self):
        table = self.query_one("#table", DataTable)
        table.clear()
        rows = self._visible_rows()
        self._current_rows = rows  # keep the displayed order so Enter can map back
        for reading in rows:
            fuel = Text(reading.fuel, style="green" if reading.fuel in RENEWABLE_FUELS else "red")
            table.add_row(
                reading.timestamp,
                reading.region,
                fuel,
                f"{reading.generation_mw:,.1f}",
                f"{reading.emissions_tonnes:,.1f}",
            )
        arrow = "down" if self.reverse else "up"
        hint = " · Enter selects" if self.pick else ""
        self.sub_title = f"{self.view_title} · {len(rows)} rows · {self.sort_field} ({arrow}){hint}"

    def on_data_table_row_selected(self, event):
        # In pick mode, Enter on a row returns that reading to the caller.
        if not self.pick:
            return
        row = self.query_one("#table", DataTable).cursor_row
        if 0 <= row < len(self._current_rows):
            self.exit(self._current_rows[row])

    def action_sort(self, field):
        self.sort_field = field
        self._refresh()

    def action_toggle_order(self):
        self.reverse = not self.reverse
        self._refresh()

    def action_focus_filter(self):
        self.query_one("#filter", Input).focus()

    def action_focus_table(self):
        self.query_one("#table", DataTable).focus()

    def on_input_changed(self, event):
        # Live filter as the user types.
        self.filter_text = event.value
        self._refresh()

    def on_input_submitted(self, event):
        # Enter returns to the table so the sort/scroll keys work again.
        self.query_one("#table", DataTable).focus()


def main():
    GridWatchDashboard().run()


if __name__ == "__main__":
    main()
