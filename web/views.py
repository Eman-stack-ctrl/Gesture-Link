import base64

from django.shortcuts import render

from analysis import GRAPH_FILE, get_statistics, make_graph


def statistics_page(request):
    statistics = get_statistics()

    # Put the graph picture inside the page as text
    if make_graph(statistics):
        with open(GRAPH_FILE, "rb") as file:
            statistics["graph"] = base64.b64encode(file.read()).decode()

    return render(request, "stats.html", statistics)
