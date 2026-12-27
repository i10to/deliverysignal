"""
timeline.py
Draws the timeline chart (also called a Gantt chart) with Plotly.
Each task is one row. The bar starts on the first day of work and stops on the last day.
"""

import plotly.graph_objects as go

from data import PEOPLE, to_date
from forecast import count_days_early, format_day

BLUE = "#8fb4ff"
RED = "#ff7461"
WHITE = "#f3f4f7"
GREY = "#9aa1b0"
DARK_GREY = "#3a3f4b"
LINE_GREY = "#2a2e37"

BAR_HEIGHT = 0.6  # 1 would fill the whole row
GAP_BETWEEN_PROJECTS = 0.6
SPACE = "\u00a0" * 3  # three spaces that Plotly doesn't remove, between the names and the bars


def draw_timeline(studio, forecast_shown, forecast_now):
    """
    forecast_shown may include a delay that is being tested. forecast_now is what is true today.
    Rows are counted from the top: row 0 is the first project name.
    """
    chart = go.Figure()
    days_early = count_days_early(studio, forecast_shown)
    first_day = studio["today"]
    last_day = find_last_day(studio, forecast_shown)
    row_numbers = []
    row_labels = []
    row = 0

    for project_id, project in studio["projects"].items():
        first_row = row
        row_numbers.append(row)
        is_late = days_early[project_id] < 0
        row_labels.append(write_project_label(project, is_late))
        row = row + 1

        for task in studio["tasks"]:
            if task["project_id"] == project_id and task["status"] != "accepted":
                row_numbers.append(row)
                row_labels.append(write_task_label(task))
                shown = forecast_shown[task["id"]]
                now = forecast_now[task["id"]]
                if shown != now:
                    add_old_position(chart, row, now)
                add_bar(chart, row, task, shown)
                row = row + 1

        add_deadline_line(chart, project["client_day"], first_row, row - 1, is_late)
        row = row + GAP_BETWEEN_PROJECTS

    add_today(chart, studio["today"])
    set_up_axes(chart, row_numbers, row_labels, first_day, last_day + 1)
    return chart


def find_last_day(studio, forecast):
    """Return the last day the chart has to show: the latest deadline or the latest task."""
    last_day = studio["today"]
    for project in studio["projects"].values():
        last_day = max(last_day, project["client_day"])
    for task in studio["tasks"]:
        last_day = max(last_day, forecast[task["id"]]["end_day"])
    return last_day


def write_project_label(project, is_late):
    """Return the project name in bold with its deadline behind it, in red if the project will be late."""
    colour = GREY
    if is_late:
        colour = RED
    deadline = f"<span style='color:{colour}'>deadline {format_day(project['client_day'])}</span>"
    return f"<b>{project['name']}</b>  {deadline}{SPACE}"


def write_task_label(task):
    """Return the task name with the person behind it in grey, such as "Label copy  Sarah"."""
    owner = PEOPLE[task["owner_id"]]
    owner_name = owner["name"]
    if owner["is_client"]:
        owner_name = "Client"
    return f"{task['name']}  <span style='color:{GREY}'>{owner_name}</span>{SPACE}"


def add_bar(chart, row, task, task_forecast):
    colour = BLUE
    if task_forecast["end_day"] > task["due_day"]:
        colour = RED

    start_text = format_day(task_forecast["start_day"])
    end_text = format_day(task_forecast["end_day"])
    chart.add_bar(
        orientation="h",  # h = horizontal
        y=[row],
        base=[task_forecast["start_day"]],  # where the bar begins
        x=[task_forecast["end_day"] - task_forecast["start_day"] + 1],  # how long it is
        width=BAR_HEIGHT,
        marker={"color": colour, "cornerradius": 4},
        hovertext=[f"{task['name']}: {start_text} to {end_text}, due {format_day(task['due_day'])}"],
        hoverinfo="text",
    )


def add_old_position(chart, row, task_forecast):
    """Dark grey bar that shows where the task was before the delay being tested."""
    chart.add_shape(
        type="rect",
        x0=task_forecast["start_day"],
        x1=task_forecast["end_day"] + 1,
        y0=row - BAR_HEIGHT / 2,
        y1=row + BAR_HEIGHT / 2,
        fillcolor=DARK_GREY,
        line={"width": 0},
        layer="below",  # behind the bars
    )


def add_deadline_line(chart, client_day, first_row, last_row, is_late):
    """Vertical line at the end of the deadline day, beside this project's rows only."""
    colour = WHITE
    if is_late:
        colour = RED
    line_position = client_day + 1
    chart.add_shape(
        type="line",
        x0=line_position,
        x1=line_position,
        y0=first_row + 0.5,
        y1=last_row + 0.5,
        line={"color": colour, "width": 2},
    )


def add_today(chart, today):
    """Lighter column behind the bars that marks today."""
    chart.add_vrect(x0=today, x1=today + 1, fillcolor="rgba(143, 180, 255, 0.10)", line_width=0, layer="below")


def set_up_axes(chart, row_numbers, row_labels, first_day, end_day):
    # Only today and the Mondays get a date on top, so the dates don't crowd each other.
    date_positions = [first_day + 0.5]  # + 0.5 is the middle of the day
    date_labels = ["<b>Today</b>"]
    for day in range(first_day + 1, end_day):
        is_monday = day % 5 == 0  # day 0 was a Monday, and a working week has 5 days
        if is_monday:
            chart.add_vline(x=day, line={"color": LINE_GREY, "width": 1}, layer="below")
        if is_monday and day - first_day >= 2:  # a Monday right after today would touch the word "Today"
            monday = to_date(day)
            date_positions.append(day + 0.5)
            date_labels.append(f"{monday.day} {monday.strftime('%b')}")  # %b = Jan

    chart.update_xaxes(
        range=[first_day, end_day + 0.2],
        tickvals=date_positions,
        ticktext=date_labels,
        tickangle=0,
        side="top",
        showgrid=False,
        zeroline=False,
        tickfont={"size": 12},
        fixedrange=True,  # switches off zooming by accident
    )
    last_row = row_numbers[-1]
    chart.update_yaxes(
        range=[last_row + 0.6, -0.6],  # from large to small, so row 0 is at the top
        tickvals=row_numbers,
        ticktext=row_labels,
        automargin=True,  # makes room for the names on the left
        showgrid=False,
        zeroline=False,
        fixedrange=True,
    )
    chart.update_layout(
        height=int(60 + 30 * last_row),
        margin={"l": 0, "r": 0, "t": 30, "b": 0},
        showlegend=False,
        barmode="overlay",
        plot_bgcolor="rgba(0,0,0,0)",  # the last 0 means fully see-through
        paper_bgcolor="rgba(0,0,0,0)",
        font={"color": WHITE, "size": 14},
    )
