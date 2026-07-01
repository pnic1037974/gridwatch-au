"""Print the tables and the text bar charts.

Bars are just rows of "|", so the charts work in any terminal.

GridWatch AU — CST182.2 Project 2
"""


class TerminalDashboard:
    """Prints tables and simple bar charts."""

    def make_bar(self, percent, width=40):
        # Clamp to 0-100 so the bar can't overflow the line.
        percent = max(0, min(100, percent))
        filled = round((percent / 100) * width)
        return "|" * filled

    def print_readings_table(self, readings):
        if not readings:
            print("\nNo readings found.\n")
            return

        # In the f-strings: "<" left-aligns, ">" right-aligns, the number is the width.
        print()
        print("=" * 98)
        print("GRIDWATCH AU — ALL READINGS")
        print("=" * 98)
        print(f"{'#':<4} {'Time':<17} {'Region':<8} {'Fuel':<15} {'MW':>12} {'Emissions (t)':>16}")
        print("-" * 98)

        for index, reading in enumerate(readings, start=1):
            print(
                f"{index:<4} "
                f"{reading.timestamp:<17} "
                f"{reading.region:<8} "
                f"{reading.fuel:<15} "
                f"{reading.generation_mw:>12,.1f} "
                f"{reading.emissions_tonnes:>16,.1f}"
            )

        print("=" * 98)
        print()

    def print_renewable_dashboard(self, summary):
        if not summary:
            print("\nNo readings available. Add or load sample data first.\n")
            return

        print()
        print("=" * 104)
        print("GRIDWATCH AU — RENEWABLE ENERGY DASHBOARD")
        print("=" * 104)

        # Greenest region at the top.
        sorted_regions = sorted(
            summary.items(),
            key=lambda item: item[1]["renewable_percent"],
            reverse=True,
        )

        for region, values in sorted_regions:
            percent = values["renewable_percent"]
            total_mw = values["total_mw"]
            emissions = values["emissions_tonnes"]
            bar = self.make_bar(percent)
            # Wide MW/emissions columns because the history totals get huge.
            print(
                f"{region:<4} "
                f"RENEWABLE % {percent:>5.1f}  "
                f"{bar:<40}  "
                f"MW {total_mw:>12,.1f}  "
                f"EMISSIONS {emissions:>16,.1f}t"
            )

        print("=" * 104)
        print()

    def print_fuel_totals(self, fuel_totals):
        if not fuel_totals:
            print("\nNo fuel totals available.\n")
            return

        # Total first, so each fuel can be shown as a share of it.
        total_generation = sum(fuel_totals.values())

        print()
        print("=" * 80)
        print("GRIDWATCH AU — GENERATION BY FUEL")
        print("=" * 80)

        # Biggest fuel first.
        sorted_fuels = sorted(fuel_totals.items(), key=lambda item: item[1], reverse=True)

        for fuel, generation in sorted_fuels:
            percent = (generation / total_generation) * 100 if total_generation > 0 else 0
            bar = self.make_bar(percent)
            print(f"{fuel:<15} {generation:>14,.1f} MW  {percent:>5.1f}%  {bar}")

        print("=" * 80)
        print()
