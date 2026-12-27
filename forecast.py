"""
forecast.py
Works out when each task will really arrive, and whether each client date still holds.
Nothing here touches the screen. Every function takes the studio data and returns an answer.
"""

from data import PEOPLE, to_date

# ---------- Small helpers ----------


def format_day(day_number):
    """Turn a working-day number into text: 6 becomes "Tue 13 Jan"."""
    day = to_date(day_number)
    weekday_and_month = day.strftime("%a {} %b")  # %a = Tue, %b = Jan
    return weekday_and_month.format(day.day)


def count_days(number):
    """Return "1 day" but "2 days"."""
    if number == 1:
        return "1 day"
    return f"{number} days"


def find_task(studio, task_id):
    for task in studio["tasks"]:
        if task["id"] == task_id:
            return task
    return None


def find_waiting_for(studio, task_id):
    """Return the tasks that are directly waiting for this one."""
    waiting = []
    for other in studio["tasks"]:
        if task_id in other["needs"] and other["status"] != "accepted":
            waiting.append(other)
    return waiting


def find_all_later(studio, task_id):
    """Return the ids of everything further down the chain: those waiting, those waiting for them, and so on."""
    later_ids = []
    ids_to_check = [task_id]
    while ids_to_check:  # an empty list counts as False, so this stops when nothing is left
        current_id = ids_to_check.pop()
        for waiting in find_waiting_for(studio, current_id):
            if waiting["id"] not in later_ids:
                later_ids.append(waiting["id"])
                ids_to_check.append(waiting["id"])
    return later_ids


def can_start(studio, task):
    """The owner can start if everything they need was accepted, or at least the first half has arrived."""
    for needed_id in task["needs"]:
        needed = find_task(studio, needed_id)
        if needed["status"] != "accepted" and not needed["half_received"]:
            return False
    return True


# ---------- The forecast ----------


def create_what_if():
    """
    A "what if" describes a change to test without touching the real data.
    Example: {"extra_days": {"coffee-copy": 2}} asks "what if the label copy takes 2 more days?"
    """
    return {
        "extra_days": {},  # task id -> how many days longer it takes
        "briefing_days": {},  # task id -> days a new owner needs to get up to speed
        "new_owners": {},  # task id -> person who takes it over
        "send_half_early": [],  # ids of tasks whose first half is sent ahead
        "priority_project_id": None,  # project that goes first for everyone
    }


def make_forecast(studio, what_if=None):
    """
    Return the forecast start and end day of every task:
        {"coffee-copy": {"start_day": 6, "end_day": 6}, ...}

    The rules:
        1. Plan the task with the earliest due date first.
        2. It can start once everything it needs has arrived.
        3. It uses the first free days of its owner. Nobody does two things on one day.
    """
    if what_if is None:
        what_if = create_what_if()

    forecast = {}
    to_plan = []
    for task in studio["tasks"]:
        if task["status"] == "accepted":
            # Finished work needs no planning.
            end_day = min(task["due_day"], studio["today"] - 1)
            forecast[task["id"]] = {"start_day": end_day, "end_day": end_day}
        else:
            to_plan.append(task)

    # The days each person is already booked. A set is like a list, but faster to search.
    busy_days = {}
    for person_id in PEOPLE:
        busy_days[person_id] = set()

    while to_plan:
        next_task = pick_next_to_plan(studio, to_plan, forecast, what_if)
        if next_task is None:
            break  # only happens if tasks wait for each other in a circle
        forecast[next_task["id"]] = plan_one_task(studio, next_task, forecast, busy_days, what_if)
        to_plan.remove(next_task)

    return forecast


def pick_next_to_plan(studio, to_plan, forecast, what_if):
    """Rule 1: of the tasks whose inputs are already planned, take the one due first."""
    priority_project_id = what_if["priority_project_id"] or studio["priority_project_id"]
    best = None
    best_rank = None

    for task in to_plan:
        inputs_are_planned = all(needed_id in forecast for needed_id in task["needs"])
        if not inputs_are_planned:
            continue  # skip it for now, it comes back in a later round

        rank = task["due_day"]
        if task["project_id"] == priority_project_id:
            rank = rank - 1000  # a big number, so this project always comes first

        if best is None or rank < best_rank:
            best = task
            best_rank = rank
    return best


def plan_one_task(studio, task, forecast, busy_days, what_if):
    task_id = task["id"]
    # .get(key, default) returns the default when the key is not in the dictionary.
    extra_days = what_if["extra_days"].get(task_id, 0)
    briefing_days = what_if["briefing_days"].get(task_id, 0)
    owner_id = what_if["new_owners"].get(task_id, task["owner_id"])

    # Sent work only needs checking, which we expect to happen today.
    if task["status"] == "sent" and extra_days == 0:
        return {"start_day": studio["today"], "end_day": studio["today"]}

    # Rule 2: find the first day it could start.
    earliest_start, earliest_end = find_date_limits(studio, task, forecast, what_if)

    # Rule 3: walk forward day by day and use the owner's free days.
    days_to_plan = max(1, task["days_left"] + extra_days + briefing_days)
    days_used = []
    day = earliest_start
    while len(days_used) < days_to_plan:
        # A client can review several things on one day, so only the studio's own people get booked.
        is_free = PEOPLE[owner_id]["is_client"] or day not in busy_days[owner_id]
        if is_free:
            days_used.append(day)
            busy_days[owner_id].add(day)
        day = day + 1

    # [0] is the first item in a list and [-1] is the last.
    return {"start_day": days_used[0], "end_day": max(days_used[-1], earliest_end)}


def find_date_limits(studio, task, forecast, what_if):
    """Return the first day a task can start and the first day it can end, based on what it needs."""
    earliest_start = studio["today"]
    earliest_end = studio["today"]

    for needed_id in task["needs"]:
        needed = find_task(studio, needed_id)
        needed_end = forecast[needed_id]["end_day"]
        is_accepted = needed["status"] == "accepted"
        half_is_planned = needed["half_planned"] or needed_id in what_if["send_half_early"]

        if needed["half_received"] and not is_accepted:
            # The first half is here, so work can start now. It can't end before the rest arrives.
            earliest_end = max(earliest_end, needed_end + 1)
        elif half_is_planned and not is_accepted:
            halfway_day = find_halfway_day(forecast[needed_id])
            earliest_start = max(earliest_start, halfway_day + 1)
            earliest_end = max(earliest_end, needed_end + 1)
        else:
            earliest_start = max(earliest_start, needed_end + 1)

    return earliest_start, earliest_end


def find_halfway_day(task_forecast):
    """Return the day the first half is ready. For work from day 6 to day 9, that is day 7."""
    length = task_forecast["end_day"] - task_forecast["start_day"] + 1
    half_length = (length + 1) // 2  # adding 1 first makes it round up: 3 days gives 2
    return task_forecast["start_day"] + half_length - 1


# ---------- What the forecast means ----------


def count_days_early(studio, forecast):
    """
    How many days before the client deadline is the project finished?
        2 = two days early, 0 = just on time, -1 = one day late
    Returns one number per project: {"coffee": 0, "pantry": 1, ...}
    """
    days_early = {}
    for project_id, project in studio["projects"].items():
        end_days = []
        for task in studio["tasks"]:
            if task["project_id"] == project_id:
                end_days.append(forecast[task["id"]]["end_day"])
        days_early[project_id] = project["client_day"] - max(end_days)
    return days_early


MOST_DAYS_TO_TRY = 12


def count_days_it_can_wait(studio, task_id):
    """
    How many days late can this task be before a client deadline is missed?
    It tries 1 extra day, then 2, then 3, until a deadline is missed.
    """
    days_early_now = count_days_early(studio, make_forecast(studio))

    for extra in range(1, MOST_DAYS_TO_TRY + 1):
        what_if = create_what_if()
        what_if["extra_days"][task_id] = extra
        days_early_after = count_days_early(studio, make_forecast(studio, what_if))
        if find_missed_projects(days_early_now, days_early_after):
            return extra - 1
    return MOST_DAYS_TO_TRY


def find_missed_projects(days_early_before, days_early_after):
    """Return the projects that end up late because of a change (or later than they already were)."""
    missed = []
    for project_id in days_early_after:
        is_late = days_early_after[project_id] < 0
        got_worse = days_early_after[project_id] < days_early_before[project_id]
        if is_late and got_worse:
            missed.append(project_id)
    return missed
