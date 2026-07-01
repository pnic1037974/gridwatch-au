"""The terminal menu — this is what you run.

Arrow keys when the terminal supports it (via questionary), otherwise a plain
numbered menu so it still works anywhere (and with piped input in tests).

GridWatch AU — CST182.2 Project 2
"""

import sys

from gridwatch.api import ApiError
from gridwatch.dashboard import TerminalDashboard
from gridwatch.manager import GridWatchManager
from gridwatch.models import VALID_REGIONS, ValidationError
from gridwatch.storage import StorageError

# Common fuels to offer when editing, on top of whatever is in the data.
COMMON_FUELS = {"solar", "wind", "hydro", "coal", "gas", "distillate", "bioenergy"}


class GridWatchCLI:
    """The menu and the prompts for each action."""

    # The menu in one place: (label, method to call). Both menu styles use this.
    MENU = [
        ("Fetch latest data from API", "fetch_latest_data"),
        ("Fetch 5 years of history from API", "fetch_history_data"),
        ("Load sample data", "load_sample_data"),
        ("View all readings", "view_all_readings"),
        ("Search by region", "search_by_region"),
        ("Search by fuel", "search_by_fuel"),
        ("Sort readings", "sort_readings"),
        ("Edit reading", "edit_reading"),
        ("Delete reading", "delete_reading"),
        ("Show renewable dashboard", "show_renewable_dashboard"),
        ("Show generation by fuel", "show_fuel_totals"),
        ("Open interactive dashboard", "open_interactive_dashboard"),
        ("Export summary", "export_summary"),
        ("Clear all readings", "clear_all_readings"),
    ]

    def __init__(self):
        # The CLI just collects input; the manager and dashboard do the work.
        self.manager = GridWatchManager()
        self.dashboard = TerminalDashboard()

    def run(self):
        while True:
            action = self.choose_action()
            if action is None:  # Exit, or the menu was cancelled
                print("\nGoodbye from GridWatch AU.\n")
                break
            getattr(self, action)()

    def choose_action(self):
        """Pick an option; return the method name to call (None = Exit)."""
        # Arrow-key menu only on a real terminal.
        if sys.stdin.isatty():
            try:
                import questionary

                # "exit" sentinel: questionary turns a None value back into the
                # label, so I can't use None to mean Exit here.
                choice = questionary.select(
                    "GRIDWATCH AU — choose an option (use arrow keys):",
                    choices=[
                        questionary.Choice(title=label, value=method)
                        for label, method in self.MENU
                    ]
                    + [questionary.Choice(title="Exit", value="exit")],
                ).ask()

                # None = Ctrl+C / Esc, treat like Exit.
                if choice is None or choice == "exit":
                    return None
                return choice
            except ImportError:
                pass  # no questionary -> numbered menu

        return self._numbered_choice()

    def _numbered_choice(self):
        print()
        print("=" * 50)
        print("GRIDWATCH AU — TERMINAL MANAGEMENT SYSTEM")
        print("=" * 50)
        for number, (label, _method) in enumerate(self.MENU, start=1):
            print(f"{number}. {label}")
        print("0. Exit")
        print("=" * 50)

        while True:
            choice = input("Choose an option: ").strip()
            if choice == "0":
                return None
            if choice.isdigit() and 1 <= int(choice) <= len(self.MENU):
                return self.MENU[int(choice) - 1][1]
            print("Invalid choice. Please choose a number from the menu.")

    # ----- small input helpers (arrow keys on a real terminal) -----------

    def _select(self, message, choices, default=None):
        """Pick one of `choices` with arrow keys. Returns None if cancelled."""
        if not choices:
            return None
        if sys.stdin.isatty():
            try:
                import questionary

                return questionary.select(message, choices=choices, default=default).ask()
            except ImportError:
                pass
        # Fallback for piped input: a numbered prompt.
        print(f"\n{message}")
        for number, choice in enumerate(choices, start=1):
            print(f"  {number}. {choice}")
        raw = input("> ").strip()
        if raw.isdigit() and 1 <= int(raw) <= len(choices):
            return choices[int(raw) - 1]
        return raw or default

    def _text(self, message, default=""):
        """Free-text prompt that keeps `default` when left blank."""
        if sys.stdin.isatty():
            try:
                import questionary

                answer = questionary.text(message, default=str(default)).ask()
                return default if answer is None else answer
            except ImportError:
                pass
        raw = input(f"{message} [{default}]: ")
        return raw or default

    def _confirm(self, message):
        if sys.stdin.isatty():
            try:
                import questionary

                return bool(questionary.confirm(message, default=False).ask())
            except ImportError:
                pass
        return input(f"{message} (y/N): ").strip().lower() == "y"

    def _present_regions(self):
        return sorted({r.region for r in self.manager.get_all_readings()})

    def _present_fuels(self):
        return sorted({r.fuel for r in self.manager.get_all_readings()})

    def _show_readings(self, readings, title="Readings", sort_field="timestamp", reverse=False):
        """Open the interactive table on a terminal; plain text otherwise."""
        if not readings:
            print("\nNo readings found.\n")
            return

        if sys.stdin.isatty():
            try:
                from gridwatch.tui import ReadingsViewer

                ReadingsViewer(readings, title, sort_field, reverse).run()
                return
            except ImportError:
                pass  # no textual -> fall back to the text table
            except Exception as error:  # e.g. not a real terminal
                print(f"\n(Could not open the table view: {error})")

        self.dashboard.print_readings_table(readings)

    def _pick_reading(self, title):
        """Let the user choose one reading. Returns the reading, or None."""
        try:
            readings = self.manager.get_all_readings()
        except StorageError as error:
            print(f"\nStorage error: {error}\n")
            return None
        if not readings:
            print("\nNo readings to choose from.\n")
            return None

        # On a terminal: pick from the interactive table (Enter selects a row).
        if sys.stdin.isatty():
            try:
                from gridwatch.tui import ReadingsViewer

                return ReadingsViewer(readings, title, pick=True).run()
            except ImportError:
                pass
            except Exception as error:
                print(f"\n(Could not open the picker: {error})")

        # Fallback: numbered text table, then type the number.
        self.dashboard.print_readings_table(readings)
        raw = input("Enter reading number: ").strip()
        if raw.isdigit() and 1 <= int(raw) <= len(readings):
            return readings[int(raw) - 1]
        print("\nNo reading selected.\n")
        return None

    def fetch_latest_data(self):
        region = self._select("Region to fetch:", sorted(VALID_REGIONS))
        if region is None:
            return

        # On any API/network problem, keep the saved data and just say so.
        try:
            added = self.manager.fetch_latest(region)
            if added:
                print(f"\nFetched and saved {added} new readings.\n")
            else:
                print("\nNo new readings — the latest data is already saved.\n")
        except ApiError as error:
            print(f"\nCould not fetch from the API: {error}")
            print("Your saved data has not changed.\n")
        except (ValidationError, StorageError) as error:
            print(f"\nError: {error}\n")

    def fetch_history_data(self):
        print("\nFetch History")
        print("About 5 years of monthly data for all regions.")
        print("Needs internet and may take a few seconds...")

        try:
            added = self.manager.fetch_history()
            if added:
                print(f"\nFetched and saved {added} new monthly readings.\n")
            else:
                print("\nNo new readings — the history is already saved.\n")
        except ApiError as error:
            print(f"\nCould not fetch history: {error}")
            print("Your saved data has not changed.\n")
        except (ValidationError, StorageError) as error:
            print(f"\nError: {error}\n")

    def load_sample_data(self):
        count = self.manager.load_sample_data()
        if count:
            print(f"\nLoaded {count} sample readings.\n")
        else:
            print("\nSample data is already loaded.\n")

    def view_all_readings(self):
        try:
            self._show_readings(self.manager.get_all_readings(), "All readings")
        except StorageError as error:
            print(f"\nStorage error: {error}\n")

    def search_by_region(self):
        try:
            regions = self._present_regions()
        except StorageError as error:
            print(f"\nStorage error: {error}\n")
            return
        if not regions:
            print("\nNo readings yet — fetch or load data first.\n")
            return

        region = self._select("Search which region?", regions)
        if region is None:
            return
        self._show_readings(self.manager.search_by_region(region), f"Region: {region}")

    def search_by_fuel(self):
        try:
            fuels = self._present_fuels()
        except StorageError as error:
            print(f"\nStorage error: {error}\n")
            return
        if not fuels:
            print("\nNo readings yet — fetch or load data first.\n")
            return

        fuel = self._select("Search which fuel?", fuels)
        if fuel is None:
            return
        self._show_readings(self.manager.search_by_fuel(fuel), f"Fuel: {fuel}")

    def sort_readings(self):
        field = self._select("Sort by:", list(self.manager.SORT_KEYS))
        if field is None:
            return
        order = self._select("Order:", ["Low to high", "High to low"])
        if order is None:
            return

        try:
            readings = self.manager.get_all_readings()
        except StorageError as error:
            print(f"\nStorage error: {error}\n")
            return
        self._show_readings(readings, "All readings", field, reverse=(order == "High to low"))

    def edit_reading(self):
        # Pick the reading from the interactive table (no numbers to remember).
        current = self._pick_reading("Select a reading to edit")
        if current is None:
            return
        number = self.manager.find_number(current)
        if number is None:
            print("\nThat reading is no longer saved.\n")
            return

        print(f"\nEditing {current.region} / {current.fuel} ({current.timestamp}).")
        # Region and fuel are picked from a list; the rest is typed (Enter keeps).
        region = self._select("Region:", sorted(VALID_REGIONS), default=current.region)
        fuel_choices = sorted(set(self._present_fuels()) | COMMON_FUELS | {current.fuel})
        fuel = self._select("Fuel:", fuel_choices, default=current.fuel)
        if region is None or fuel is None:
            print("\nCancelled — nothing changed.\n")
            return

        timestamp = self._text("Timestamp:", current.timestamp)
        generation_mw = self._text("Generation MW:", current.generation_mw)
        emissions_tonnes = self._text("Emissions tonnes:", current.emissions_tonnes)

        try:
            updated = self.manager.update_reading(
                str(number), timestamp, region, fuel, generation_mw, emissions_tonnes
            )
            print(f"\nUpdated reading for {updated.region} / {updated.fuel}.\n")
        except ValidationError as error:
            print(f"\nInput error: {error}\n")
        except (ValueError, StorageError) as error:
            print(f"\nEdit error: {error}\n")

    def delete_reading(self):
        reading = self._pick_reading("Select a reading to delete")
        if reading is None:
            return
        number = self.manager.find_number(reading)
        if number is None:
            print("\nThat reading is no longer saved.\n")
            return

        if not self._confirm(f"Delete {reading.region} / {reading.fuel} ({reading.timestamp})?"):
            print("\nCancelled — nothing was deleted.\n")
            return

        try:
            deleted = self.manager.delete_reading(str(number))
            print(f"\nDeleted {deleted.region} / {deleted.fuel} reading.\n")
        except (ValueError, StorageError) as error:
            print(f"\nDelete error: {error}\n")

    def show_renewable_dashboard(self):
        try:
            self.dashboard.print_renewable_dashboard(self.manager.summary_by_region())
        except StorageError as error:
            print(f"\nStorage error: {error}\n")

    def show_fuel_totals(self):
        try:
            self.dashboard.print_fuel_totals(self.manager.fuel_totals())
        except StorageError as error:
            print(f"\nStorage error: {error}\n")

    def open_interactive_dashboard(self):
        # Textual takes over the terminal, then hands it back on quit.
        try:
            from gridwatch.tui import GridWatchDashboard
        except ImportError:
            print("\nThe interactive dashboard needs 'textual': pip install textual\n")
            return
        try:
            GridWatchDashboard(self.manager).run()
        except Exception as error:  # e.g. not a real terminal
            print(f"\nCould not open the interactive dashboard: {error}\n")

    def export_summary(self):
        try:
            path = self.manager.export_summary()
            print(f"\nSummary exported to {path}\n")
        except StorageError as error:
            print(f"\nStorage error: {error}\n")

    def clear_all_readings(self):
        # Useful before switching between history and snapshot data.
        try:
            count = len(self.manager.get_all_readings())
        except StorageError as error:
            print(f"\nStorage error: {error}\n")
            return

        if count == 0:
            print("\nThere are no readings to clear.\n")
            return

        # Defaults to No, since this can't be undone.
        if not self._confirm(f"Delete all {count} saved readings?"):
            print("\nCancelled — nothing was deleted.\n")
            return

        try:
            removed = self.manager.clear_readings()
            print(f"\nCleared {removed} readings. The dataset is now empty.\n")
        except StorageError as error:
            print(f"\nStorage error: {error}\n")


def main():
    GridWatchCLI().run()


if __name__ == "__main__":
    main()
