"""
decisions.py
Uses the forecast to answer three questions:
    A. Who should I follow up with today?
    B. What can still be done about a late task?
    C. What has to change, and who must agree to it?
"""

from data import PEOPLE
from forecast import (
    can_start,
    count_days,
    count_days_it_can_wait,
    count_days_early,
    create_what_if,
    find_all_later,
    find_halfway_day,
    find_task,
    find_waiting_for,
    format_day,
    make_forecast,
)

# ---------- A. Who to follow up with today ----------


def find_follow_ups(studio):
    """Return the follow-ups, most urgent first."""
    forecast = make_forecast(studio)
    follow_ups = []

    for task in studio["tasks"]:
        # Skip finished work, and skip people who can't start yet:
        # the person blocking them has their own line in the list.
        if task["status"] == "accepted" or not can_start(studio, task):
            continue

        reason = find_follow_up_reason(studio, task, forecast[task["id"]])
        if reason is not None:
            follow_ups.append(
                {
                    "task": task,
                    "reason": reason,
                    "person_id": find_person_to_ask(studio, task),
                    "waiting": find_waiting_for(studio, task["id"]),
                    "can_wait": count_days_it_can_wait(studio, task["id"]),
                }
            )

    follow_ups.sort(key=follow_up_order)
    return follow_ups


def follow_up_order(follow_up):
    """What can wait the fewest days goes first. In a tie, the earliest due date goes first."""
    return (follow_up["can_wait"], follow_up["task"]["due_day"])


def find_follow_up_reason(studio, task, task_forecast):
    """Say why this needs a follow-up, or return None if it doesn't."""
    today = studio["today"]
    due_day = task["due_day"]
    days_since_update = today - task["last_update_day"]
    waiting_for_first_half = task["half_planned"] and not task["half_received"]

    if task["status"] == "sent":
        return "Sent, but not checked yet"
    if waiting_for_first_half and task["half_due_day"] <= today:
        return f"First half was due {format_day(task['half_due_day'])}"
    if due_day < today:
        return f"Was due {format_day(due_day)}, now {count_days(today - due_day)} late"
    if due_day == today:
        return "Due today"
    if task_forecast["end_day"] > due_day:
        return f"Due {format_day(due_day)}, but likely to finish {format_day(task_forecast['end_day'])}"
    if due_day - today <= 3 and days_since_update >= 2:
        return f"Due {format_day(due_day)}, no news for {count_days(days_since_update)}"
    return None


def find_person_to_ask(studio, task):
    """Normally ask the owner. Once work is sent, ask the receiver if they can use it."""
    waiting = find_waiting_for(studio, task["id"])
    if task["status"] == "sent" and waiting:
        return waiting[0]["owner_id"]
    return task["owner_id"]


def write_message(studio, task):
    """Write a message the project manager can copy and send."""
    project_name = studio["projects"][task["project_id"]]["name"]
    waiting = find_waiting_for(studio, task["id"])
    person_id = find_person_to_ask(studio, task)
    person = PEOPLE[person_id]
    due_text = f"It is due {format_day(task['due_day'])}."
    if task["due_day"] < studio["today"]:
        due_text = f"It was due {format_day(task['due_day'])}."

    if task["status"] == "sent":
        return (
            f'Hi {person["name"]}, "{task["name"]}" for {project_name} was sent to you.\n\n'
            "Could you check it today and tell me if you can use it? If something is missing, I will ask for it now."
        )

    if person["is_client"]:
        return (
            f'Hi {person["name"]}, we need "{task["name"]}" from you to continue. {due_text}\n\n'
            "When can you send it? If anything is unclear, I am happy to help."
        )

    message = f'Hi {person["name"]}, how is "{task["name"]}" for {project_name} going? {due_text}\n\n'
    if waiting and waiting[0]["owner_id"] != person_id:
        next_person = PEOPLE[waiting[0]["owner_id"]]["name"]
        message = message + f'{next_person} needs it to start "{waiting[0]["name"]}". '
    if count_days_it_can_wait(studio, task["id"]) == 0:
        message = message + "If it takes longer than planned, we will miss a client deadline."
    return message.strip() + (
        "\n\n1. How many more days do you need?\n"
        "2. Is anything stopping you?\n"
        "3. Can you send the first part early?"
    )


# ---------- B. What can still be done ----------


def find_fixes(studio, task_id, late_days):
    """
    Test every possible move with the forecast and return the useful ones, best first.
    late_days is how late we expect the task to be.
    """
    # What happens if we do nothing?
    do_nothing = create_what_if()
    do_nothing["extra_days"][task_id] = late_days
    days_early_if_nothing = count_days_early(studio, make_forecast(studio, do_nothing))

    # Everything the functions below need to know, kept together in one dictionary.
    situation = {
        "studio": studio,
        "task_id": task_id,
        "project_id": find_task(studio, task_id)["project_id"],
        "late_days": late_days,
        "days_early_if_nothing": days_early_if_nothing,
        "days_missed_if_nothing": add_up_missed_days(days_early_if_nothing),
    }

    # Test each move by itself and keep the ones that help.
    moves = list_possible_moves(situation)
    single_options = []
    for move in moves:
        option = test_moves(situation, [move])
        if is_helpful(situation, option):
            single_options.append(option)
    single_options.sort(key=option_order)

    options = []
    best_pair = find_best_pair(situation, moves, single_options)
    if best_pair is not None:
        options.append(best_pair)

    # Show only the best option of each type, so the list stays short.
    types_shown = []
    for option in single_options:
        if option["type"] not in types_shown:
            options.append(option)
            types_shown.append(option["type"])
    options.sort(key=option_order)

    # Moving the client date is the last resort, so it always goes at the end.
    date_options = list_new_date_options(situation)
    date_options.sort(key=option_order)
    return days_early_if_nothing, options + date_options


def add_up_missed_days(days_early):
    """Add up how late all projects are. {"coffee": -2, "pantry": -1, "skincare": 4} gives 3."""
    total = 0
    for days in days_early.values():
        if days < 0:
            total = total + abs(days)  # abs() removes the minus sign
    return total


def option_order(option):
    """
    Sort by fewest missed days, then fewest other projects harmed, then most days gained.
    Python sorts from small to large, so the minus sign puts the biggest gain first.
    """
    return (option["days_missed"], option["projects_harmed"], -option["days_gained"])


def is_helpful(situation, option):
    """An option helps if fewer days are missed overall, or it is a tie and this project gains time."""
    if option["days_missed"] < situation["days_missed_if_nothing"]:
        return True
    is_tie = option["days_missed"] == situation["days_missed_if_nothing"]
    return is_tie and option["days_gained"] > 0


def list_possible_moves(situation):
    """List every move worth trying: a new owner, sending half early, or putting the project first."""
    studio = situation["studio"]
    moves = []

    for task in find_affected_tasks(situation):
        project_name = studio["projects"][task["project_id"]]["name"]
        full_name = f'"{task["name"]}" ({project_name})'

        for person_id, person in PEOPLE.items():
            if person_id != task["owner_id"] and task["skill"] in person["skills"]:
                moves.append(
                    {
                        "type": "change owner",
                        "task_id": task["id"],
                        "new_owner_id": person_id,
                        "title": f"Give {full_name} to {person['name']}",
                        "short_title": f"give it to {person['name']}",
                        "note": f"{person['name']} has the right skill, but needs 1 extra day to get started.",
                    }
                )

        days_of_work = task["days_left"]
        if task["id"] == situation["task_id"]:
            days_of_work = days_of_work + situation["late_days"]
        waiting = find_waiting_for(studio, task["id"])
        if waiting and days_of_work >= 2:  # one day of work is too short to split
            next_task = waiting[0]
            next_person = PEOPLE[next_task["owner_id"]]["name"]
            moves.append(
                {
                    "type": "send half early",
                    "task_id": task["id"],
                    "title": f"Send the first half of {full_name} early",
                    "short_title": "send the first half early",
                    "note": f'{next_person} can start "{next_task["name"]}" with the first half '
                    "while the rest is being finished.",
                }
            )

    project_name = studio["projects"][situation["project_id"]]["name"]
    moves.append(
        {
            "type": "put project first",
            "task_id": None,
            "title": f"Do {project_name} before other projects",
            "short_title": f"do {project_name} before other projects",
            "note": "Everyone finishes their work for this project first.",
        }
    )
    return moves


def find_affected_tasks(situation):
    """
    Return the open tasks worth changing: the late one, everything after it,
    and anything in other projects that would move because of it.
    """
    studio = situation["studio"]
    late_id = situation["task_id"]
    what_if = create_what_if()
    what_if["extra_days"][late_id] = situation["late_days"]
    forecast_now = make_forecast(studio)
    forecast_if_late = make_forecast(studio, what_if)
    later_ids = find_all_later(studio, late_id)

    affected = []
    for task in studio["tasks"]:
        task_id = task["id"]
        is_the_late_one = task_id == late_id
        comes_later = task_id in later_ids
        end_moves = forecast_if_late[task_id]["end_day"] != forecast_now[task_id]["end_day"]
        if task["status"] == "open" and (is_the_late_one or comes_later or end_moves):
            affected.append(task)
    return affected


def test_moves(situation, moves):
    """Run the forecast with one or two moves applied and describe the result."""
    what_if = create_what_if()
    what_if["extra_days"][situation["task_id"]] = situation["late_days"]

    for move in moves:
        task_id = move["task_id"]
        if move["type"] == "change owner":
            what_if["new_owners"][task_id] = move["new_owner_id"]
            what_if["briefing_days"][task_id] = 1
            if task_id == situation["task_id"]:
                # The delay belongs to the old owner, so it doesn't follow the work to the new one.
                what_if["extra_days"][task_id] = 0
        elif move["type"] == "send half early":
            what_if["send_half_early"].append(task_id)
        elif move["type"] == "put project first":
            what_if["priority_project_id"] = situation["project_id"]

    option_type = moves[0]["type"]
    title = moves[0]["title"]
    note = moves[0]["note"]
    if len(moves) == 2:
        option_type = "two moves"
        second_title = moves[1]["title"]
        second_title = second_title[0].lower() + second_title[1:]  # small first letter
        if moves[0]["task_id"] == moves[1]["task_id"]:
            second_title = moves[1]["short_title"]  # same task, so its name isn't needed twice
        title = f"{title}, and {second_title}"
        note = f"{note} {moves[1]['note']}"

    days_early = count_days_early(situation["studio"], make_forecast(situation["studio"], what_if))
    return create_option(situation, option_type, title, note, what_if, days_early, {})


def create_option(situation, option_type, title, note, what_if, days_early, new_client_days):
    """Collect everything about one option, including the numbers used to compare options."""
    days_early_if_nothing = situation["days_early_if_nothing"]
    projects_harmed = 0
    for project_id in days_early:
        if days_early[project_id] < days_early_if_nothing[project_id]:
            projects_harmed = projects_harmed + 1

    project_id = situation["project_id"]
    return {
        "type": option_type,
        "title": title,
        "note": note,
        "what_if": what_if,
        "new_client_days": new_client_days,  # project id -> new client date, usually empty
        "days_early": days_early,
        "days_missed": add_up_missed_days(days_early),
        "days_gained": days_early[project_id] - days_early_if_nothing[project_id],
        "projects_harmed": projects_harmed,
    }


def find_best_pair(situation, moves, single_options):
    """If no single move saves every client date, try all pairs of moves."""
    if situation["days_missed_if_nothing"] == 0:
        return None  # nothing is late, so one move is plenty
    if single_options and single_options[0]["days_missed"] == 0:
        return None  # one move already fixes everything

    pairs = []
    for i in range(len(moves)):
        for j in range(i + 1, len(moves)):  # start after i, so no pair is tested twice
            first = moves[i]
            second = moves[j]
            # The same task can't go to two different people.
            if first["task_id"] == second["task_id"] and first["type"] == second["type"]:
                continue
            pair = test_moves(situation, [first, second])
            if is_helpful(situation, pair):
                pairs.append(pair)

    if not pairs:
        return None
    best_pair = min(pairs, key=option_order)

    # Two moves are more work than one, so only suggest a pair if it really does better.
    if single_options and best_pair["days_missed"] >= single_options[0]["days_missed"]:
        return None
    return best_pair


def list_new_date_options(situation):
    """Offer a later deadline for every late project, and for this one if it is only just on time."""
    studio = situation["studio"]
    options = []

    for project_id, project in studio["projects"].items():
        days_early = situation["days_early_if_nothing"][project_id]
        is_late = days_early < 0
        is_this_one_just_on_time = project_id == situation["project_id"] and days_early == 0
        if not is_late and not is_this_one_just_on_time:
            continue

        # The new deadline is the day we expect to finish, plus one extra day to be safe.
        forecast_finish = project["client_day"] - days_early
        new_client_day = forecast_finish + 1

        what_if = create_what_if()
        what_if["extra_days"][situation["task_id"]] = situation["late_days"]
        days_early_after = situation["days_early_if_nothing"].copy()  # a copy, so the original stays unchanged
        days_early_after[project_id] = 1

        title = f"Ask {project['name']} for a later deadline: {format_day(new_client_day)}"
        note = "Last choice. Ask early, so the client has time to adjust."
        new_client_days = {project_id: new_client_day}
        options.append(
            create_option(situation, "new client date", title, note, what_if, days_early_after, new_client_days)
        )
    return options


# ---------- C. From a choice to an agreed plan ----------


def create_plan(studio, task_id, option):
    """
    List every due date that must change and everyone who has to say yes.
    The real dates stay as they are until apply_plan() runs.
    """
    what_if = option["what_if"]
    forecast = make_forecast(studio, what_if)
    changes = []

    for task in studio["tasks"]:
        if task["status"] != "open":
            continue
        this_id = task["id"]
        gets_new_owner = this_id in what_if["new_owners"]
        is_split = this_id in what_if["send_half_early"]
        misses_its_due_date = forecast[this_id]["end_day"] > task["due_day"]
        if this_id == task_id or gets_new_owner or is_split or misses_its_due_date:
            half_due_day = None
            if is_split:
                half_due_day = find_halfway_day(forecast[this_id])
            changes.append(
                {
                    "task_id": this_id,
                    "old_owner_id": task["owner_id"],
                    "owner_id": what_if["new_owners"].get(this_id, task["owner_id"]),
                    "old_due_day": task["due_day"],
                    "due_day": forecast[this_id]["end_day"],
                    "half_due_day": half_due_day,
                }
            )

    # The next action is about the work that gets a new owner, or is split, or is late.
    action_id = task_id
    if what_if["new_owners"]:
        action_id = list(what_if["new_owners"])[0]  # the first key in the dictionary
    elif what_if["send_half_early"]:
        action_id = what_if["send_half_early"][0]

    for change in changes:
        if change["task_id"] == action_id:
            action_change = change

    action_is_first_half = action_change["half_due_day"] is not None
    action_day = action_change["due_day"]
    if action_is_first_half:
        action_day = action_change["half_due_day"]

    plan = {
        "number": studio["next_number"],
        "task_id": task_id,
        "action_task_id": action_id,
        "action_owner_id": action_change["owner_id"],
        "action_is_first_half": action_is_first_half,
        "action_day": action_day,
        "title": option["title"],
        "what_if": what_if,
        "new_client_days": option["new_client_days"],
        "changes": changes,
        "agreed": list_people_to_ask(studio, task_id, changes, option["new_client_days"]),
        "status": "waiting",  # waiting -> agreed -> closed, or waiting -> dropped
    }
    studio["next_number"] = studio["next_number"] + 1
    return plan


def list_people_to_ask(studio, task_id, changes, new_client_days):
    """Return {"emily": False, "daniel": False, ...}. Each turns True when that person agrees."""
    agreed = {}
    for change in changes:
        agreed[change["owner_id"]] = False
        agreed[change["old_owner_id"]] = False
    for waiting in find_waiting_for(studio, task_id):
        agreed[waiting["owner_id"]] = False
    for task in studio["tasks"]:
        owner_is_client = PEOPLE[task["owner_id"]]["is_client"]
        if task["project_id"] in new_client_days and owner_is_client:
            agreed[task["owner_id"]] = False
    return agreed


def apply_plan(studio, plan):
    """Everyone said yes, so write the new owners and dates into the real data."""
    what_if = plan["what_if"]
    for change in plan["changes"]:
        task_id = change["task_id"]
        task = find_task(studio, task_id)
        extra_days = what_if["extra_days"].get(task_id, 0)
        briefing_days = what_if["briefing_days"].get(task_id, 0)

        task["days_left"] = task["days_left"] + extra_days + briefing_days
        task["owner_id"] = change["owner_id"]
        task["due_day"] = change["due_day"]
        task["last_update_day"] = studio["today"]
        if change["half_due_day"] is not None:
            task["half_planned"] = True
            task["half_due_day"] = change["half_due_day"]

    if what_if["priority_project_id"] is not None:
        studio["priority_project_id"] = what_if["priority_project_id"]
    for project_id, new_client_day in plan["new_client_days"].items():
        studio["projects"][project_id]["client_day"] = new_client_day
    plan["status"] = "agreed"
