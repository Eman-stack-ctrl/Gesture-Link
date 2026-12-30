import os

import matplotlib
# Save graphs as pictures, without opening a window
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from matplotlib.ticker import MaxNLocator

from data_storage import COLUMNS, CSV_FILE, DATA_FOLDER

GRAPH_FILE = os.path.join(DATA_FOLDER, "graph.png")


def read_data(filename):
    """Read a CSV file. Return an empty table if it cannot be read."""
    empty = pd.DataFrame(columns=COLUMNS)

    try:
        # Skip broken lines instead of losing the whole file
        data = pd.read_csv(filename, on_bad_lines="skip")
    except (OSError, ValueError):
        # Missing, empty or unreadable file (the Pandas errors are ValueErrors)
        return empty

    # A file with wrong headings is also not usable
    for column in COLUMNS:
        if column not in data.columns:
            return empty

    return data


def clean_data(data):
    data = data.copy()
    # A time that is not a real date becomes empty (NaT)
    data["time"] = pd.to_datetime(data["time"], errors="coerce", format="ISO8601")
    # Remove rows with missing values
    data = data.dropna(subset=["time", "gesture", "mode", "action"])
    # Fix extra spaces and capital letters
    for column in ["gesture", "mode"]:
        data[column] = data[column].astype(str).str.strip().str.title()
    # Remove repeated rows
    data = data.drop_duplicates()
    return data


def get_statistics():
    """Return the statistics as a dictionary."""
    data = clean_data(read_data(CSV_FILE))

    counts = data["gesture"].value_counts()
    values = counts.to_numpy()
    total = int(np.sum(values))
    average = 0
    rows = []

    if total > 0:
        average = round(float(np.mean(values)), 1)

    for gesture, count in counts.items():
        percent = round(count / total * 100, 1)
        rows.append((gesture, int(count), percent))

    return {"total": total, "average": average,
            "unique": sorted(set(data["gesture"])), "rows": rows,
            "modes": data["mode"].value_counts().to_dict()}


def draw_bars(axes, title, names, counts):
    """One horizontal bar chart, with the largest value at the top."""
    bars = axes.barh(names, counts, color="#FF9100", height=0.6)
    axes.bar_label(bars, padding=4, color="#F5F5F5")
    # Always leave room for 6 rows, so a few bars do not become very thick
    axes.set_ylim(max(len(names), 6) - 0.5, -0.5)
    axes.set_title(title, loc="left", color="#F5F5F5", fontweight="bold")
    axes.set_xlabel("Number of records", color="#B8B8B8")
    axes.xaxis.set_major_locator(MaxNLocator(nbins=5, integer=True))
    axes.margins(x=0.12)
    axes.set_facecolor("#171717")
    axes.tick_params(colors="#B8B8B8", length=0)
    axes.grid(axis="x", color="#303030")
    axes.set_axisbelow(True)
    for side in axes.spines.values():
        side.set_visible(False)


def make_graph(statistics, dpi=100):
    """Draw two graphs with Matplotlib and save them as one picture."""
    if statistics["total"] == 0:
        return False

    names = []
    counts = []

    for gesture, count, percent in statistics["rows"]:
        names.append(gesture)
        counts.append(count)

    figure, (left, right) = plt.subplots(1, 2, figsize=(10, 4.4), width_ratios=[3, 2],
                                         facecolor="#171717")
    draw_bars(left, "Gesture usage", names, counts)
    draw_bars(right, "Mode usage", list(statistics["modes"].keys()), list(statistics["modes"].values()))

    figure.tight_layout()
    figure.savefig(GRAPH_FILE, dpi=dpi)
    plt.close(figure)
    return True


# Run this file alone to print statistics and make the graph
if __name__ == "__main__":
    result = get_statistics()
    print(result)
    make_graph(result)
