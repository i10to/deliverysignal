"""
app.py
Draws the whole screen. Start it from the terminal with:  streamlit run app.py
"""

import streamlit as st

import actions
from data import PEOPLE, to_date, working_day
from decisions import find_follow_ups, find_fixes, write_message
from forecast import (
    can_start,
    count_days,
    count_days_it_can_wait,
    count_days_early,
    create_what_if,
    find_task,
    find_missed_projects,
    find_waiting_for,
    format_day,
    make_forecast,
)
from timeline import draw_timeline

# ---------- Small helpers ----------


def person_name(person_id):
    """Return the name, with "(client)" behind it for clients."""
    person = PEOPLE[person_id]
    if person["is_client"]:
        return f"{person['name']} (client)"
    return person["name"]


def names_waiting(studio, task_id):
    """Return the names of everyone waiting for a task, each name once."""
    names = []
    for waiting in find_waiting_for(studio, task_id):
        name = person_name(waiting["owner_id"])
        if name not in names:
            names.append(name)
    return names


def describe_result(days_early):
    if days_early < 0:
        return f"{count_days(abs(days_early))} late"
    if days_early == 0:
        return "Just on time"
    return f"{count_days(days_early)} early"


def give_advice(days_early):
    if days_early < 0:
        return "Will miss the deadline"
    if days_early == 0:
        return "Any delay makes it late"
    if days_early == 1:
        return "Keep an eye on it"
    return "Going well"


# ---------- Top of the page ----------


def show_header(studio):
    title, today, next_day, undo, reset = st.columns([4, 2, 2, 1, 2], vertical_alignment="center")
    title.markdown("## DeliverySignal")
    today.markdown(f"**Today: {format_day(studio['today'])}**")

    # on_click gets the name of the function without (), because Streamlit calls it later.
    next_day.button("Go to next day", on_click=actions.go_to_next_day, width="stretch")
    nothing_to_undo = len(st.session_state["undo_steps"]) == 0
    undo.button("Undo", on_click=actions.undo, disabled=nothing_to_undo, width="stretch")
    reset.button("Start over", on_click=actions.reset_sample, width="stretch")


def show_project_strip(studio, forecast_shown, forecast_now):
    days_early_shown = count_days_early(studio, forecast_shown)
    days_early_now = count_days_early(studio, forecast_now)
    columns = st.columns(len(studio["projects"]))

    # zip() walks through two lists side by side: column 1 with project 1, and so on.
    for column, project_id in zip(columns, studio["projects"]):
        project = studio["projects"][project_id]
        shown = days_early_shown[project_id]
        now = days_early_now[project_id]

        headline = describe_result(shown)
        if shown < 0:
            headline = f":red[{headline}]"  # Streamlit's way to colour text
        elif shown == 0:
            headline = f":orange[{headline}]"
        advice = give_advice(shown)
        if shown != now:
            # A delay is being tested, so remind the reader what is true today.
            advice = f"Without this delay: {describe_result(now).lower()}"
        if is_delivered(studio, project_id):
            headline = "Delivered"
            advice = "All tasks are done"

        with column.container(border=True):
            st.markdown(f"**{project['name']}**")
            st.caption(f"{project['type']}  \nDeadline {format_day(project['client_day'])}")  # \n = new line
            st.markdown(f"### {headline}")
            st.caption(advice)


def is_delivered(studio, project_id):
    for task in studio["tasks"]:
        if task["project_id"] == project_id and task["status"] != "accepted":
            return False
    return True


# ---------- Tab 1: Today ----------


def show_follow_ups(studio):
    show_waiting_plans(studio)
    st.subheader("Who to contact today")
    st.caption("Most urgent first.")

    follow_ups = find_follow_ups(studio)
    if not follow_ups:
        st.info("Nobody needs a message today.")

    # Put the tasks of one person together, so each name appears once.
    # Example: {"sarah": [label copy, website copy], "client_pantry": [logo feedback]}
    tasks_by_person = {}
    for follow_up in follow_ups:
        person_id = follow_up["person_id"]
        if person_id not in tasks_by_person:
            tasks_by_person[person_id] = []
        tasks_by_person[person_id].append(follow_up)

    for person_id, person_follow_ups in tasks_by_person.items():
        with st.container(border=True):
            st.markdown(f"**{PEOPLE[person_id]['name']}**, {PEOPLE[person_id]['role']}")
            for follow_up in person_follow_ups:
                show_follow_up(studio, follow_up)


def show_follow_up(studio, follow_up):
    """Draw one task: what it is, how long it can wait, and a button to open it."""
    task = follow_up["task"]
    project_name = studio["projects"][task["project_id"]]["name"]
    details = f"{follow_up['reason']}."
    waiting = names_waiting(studio, task["id"])
    if task["status"] == "sent":
        details = f"{details} Ask if the work is good enough."
    elif len(waiting) == 1:
        details = f"{details} {waiting[0]} is waiting."
    elif len(waiting) > 1:
        details = f"{details} {', '.join(waiting)} are waiting."

    can_wait = follow_up["can_wait"]
    can_wait_text = f"Can wait {count_days(can_wait)}"
    if can_wait == 0:
        can_wait_text = ":red[**Cannot wait**]"

    what, how_long, button = st.columns([5, 2, 1.4], vertical_alignment="center")
    what.markdown(f"{task['name']} for {project_name}")
    what.caption(details)
    how_long.markdown(can_wait_text)
    button.button(
        "Open",
        key=f"open-{task['id']}",  # every button needs its own key
        on_click=actions.select_task,
        args=[task["id"]],  # what select_task() receives
        width="stretch",
    )


def show_waiting_plans(studio):
    for plan in studio["plans"]:
        if plan["status"] == "waiting":
            answers = list(plan["agreed"].values())
            still_to_agree = answers.count(False)
            st.warning(
                f"Plan {plan['number']}: {plan['title']}. {still_to_agree} of {len(answers)} people still have to say yes."
            )


# ---------- Tab 2: Timeline ----------


def show_timeline(studio, forecast_shown, forecast_now):
    chart = draw_timeline(studio, forecast_shown, forecast_now)
    st.plotly_chart(chart, width="stretch", theme=None, config={"displayModeBar": False})
    st.caption(
        "Blue: on time. Red: finishes after its due date. Vertical line: the client's deadline. "
        "Dark grey: where the task was before the delay you are trying."
    )


# ---------- Tab 3: Responsibility ----------


def show_responsibility(studio, forecast):
    left, right = st.columns(2)
    cards_shown = 0
    for person_id in PEOPLE:
        person_tasks = []
        for task in studio["tasks"]:
            if task["owner_id"] == person_id and task["status"] != "accepted":
                person_tasks.append(task)
        if not person_tasks:
            continue

        # Take turns: first card left, second card right, third card left...
        column = left
        if cards_shown % 2 == 1:
            column = right
        with column.container(border=True):
            show_person(studio, person_id, person_tasks, forecast)
        cards_shown = cards_shown + 1


def show_person(studio, person_id, person_tasks, forecast):
    st.markdown(f"**{PEOPLE[person_id]['name']}**, {PEOPLE[person_id]['role']}")
    person_tasks.sort(key=lambda task: task["due_day"])  # earliest due date first

    rows = ["| Task | Due | Who needs it |", "| --- | --- | --- |"]
    waiting_on = []
    for task in person_tasks:
        due_text = format_day(task["due_day"])
        if forecast[task["id"]]["end_day"] > task["due_day"]:
            due_text = f":red[{due_text}]"
        project_name = studio["projects"][task["project_id"]]["name"]
        waiting_text = ", ".join(names_waiting(studio, task["id"]))
        if waiting_text == "":
            waiting_text = "Nobody, last step"
        elif waiting_text == PEOPLE[person_id]["name"]:
            waiting_text = "Same person"
        rows.append(f"| {task['name']} ({project_name}) | {due_text} | {waiting_text} |")

        for needed_id in task["needs"]:
            needed = find_task(studio, needed_id)
            needed_name = person_name(needed["owner_id"])
            is_someone_else = needed["owner_id"] != person_id
            if needed["status"] != "accepted" and is_someone_else and needed_name not in waiting_on:
                waiting_on.append(needed_name)

    st.markdown("\n".join(rows))  # join() glues the rows together, one per line
    if waiting_on:
        st.caption(f"Waiting for: {', '.join(waiting_on)}")
    else:
        st.caption("Not waiting for anyone")


# ---------- Tab 4: History ----------


def show_log(studio):
    st.subheader("What happened so far")
    if not studio["log"]:
        st.info("Nothing yet. Every update and decision will be listed here.")
    for entry in studio["log"]:
        st.markdown(f"**{format_day(entry['day'])}**: {entry['text']}")


# ---------- Tab 5: Add task ----------


def show_add_form(studio):
    project_ids = list(studio["projects"]) + ["new"]
    project_id = st.selectbox(
        "Project", project_ids, format_func=lambda choice: project_label(studio, choice), key="form_project"
    )
    is_new_project = project_id == "new"
    new_project_name = ""
    new_project_date = to_date(studio["today"] + 20)
    if is_new_project:
        new_project_name = st.text_input("New project name", max_chars=40)
        new_project_date = st.date_input("Client deadline", value=new_project_date)

    name = st.text_input("Task name", max_chars=60)
    owner_id = st.selectbox("Who does it", list(PEOPLE), format_func=person_name)
    days_left = st.number_input("Days of work", min_value=1, max_value=20, value=2)
    due_date = st.date_input("Due date", value=to_date(studio["today"] + 3))

    # Only tasks of the same project can come before or after this one.
    choices = [None]
    for task in studio["tasks"]:
        if task["project_id"] == project_id and task["status"] != "accepted":
            choices.append(task["id"])
    needs_id = st.selectbox(
        "What has to be finished first?",
        choices,
        format_func=lambda choice: task_label(studio, choice, "Nothing, it can start now"),
    )
    next_id = st.selectbox(
        "Which task comes after it?",
        choices,
        format_func=lambda choice: task_label(studio, choice, "None, this is the last step"),
    )

    form = {
        "project_id": project_id,
        "is_new_project": is_new_project,
        "new_project_name": new_project_name,
        "new_project_day": working_day(str(new_project_date)),  # str() turns the date into "2027-02-09"
        "name": name,
        "owner_id": owner_id,
        "days_left": days_left,
        "due_day": working_day(str(due_date)),
        "needs_id": needs_id,
        "next_id": next_id,
    }
    problem = actions.find_form_problem(form)
    if problem is not None:
        st.caption(problem)
    st.button("Add task", type="primary", disabled=problem is not None, on_click=actions.add_task, args=[form])


def project_label(studio, project_id):
    if project_id == "new":
        return "New project"
    return studio["projects"][project_id]["name"]


def task_label(studio, task_id, text_if_none):
    if task_id is None:
        return text_if_none
    return find_task(studio, task_id)["name"]


# ---------- The panel on the right ----------


def show_side_panel(studio, forecast_shown, forecast_now):
    task_ids = [task["id"] for task in studio["tasks"]]
    st.selectbox(
        "Task",
        task_ids,
        key="selected_id",  # Streamlit stores the choice in st.session_state["selected_id"]
        format_func=lambda task_id: full_label(studio, task_id),
        on_change=actions.reset_slider,
    )
    task = find_task(studio, st.session_state["selected_id"])
    show_task_facts(studio, task)

    if task["status"] == "accepted":
        st.success("Done. The next person can use it.")
        return  # nothing more to show

    plan = actions.find_active_plan(task["id"])
    if plan is not None and plan["status"] == "waiting":
        show_plan(studio, plan)
        return
    if plan is not None:
        st.success(f"Plan {plan['number']} is agreed: {plan['title']}.")

    if task["status"] == "sent":
        show_delivery_check(studio, task)
    else:
        show_update_buttons(studio, task)
        show_late_test(studio, task, forecast_shown, forecast_now)
        show_fixes(studio, task)

    st.markdown("#### Message you can send")
    st.code(write_message(studio, task), language=None, wrap_lines=True)


def full_label(studio, task_id):
    task = find_task(studio, task_id)
    project_name = studio["projects"][task["project_id"]]["name"]
    return f"{project_name}: {task['name']}"


def show_task_facts(studio, task):
    waiting = names_waiting(studio, task["id"])
    waiting_text = "This is the last step."
    if len(waiting) == 1:
        waiting_text = f"{waiting[0]} is waiting for it."
    elif len(waiting) > 1:
        waiting_text = f"{', '.join(waiting)} are waiting for it."
    owner = person_name(task["owner_id"])
    st.markdown(f"**{owner}** is doing this. Due {format_day(task['due_day'])}. {waiting_text}")


def show_update_buttons(studio, task):
    if not can_start(studio, task):
        missing = []
        for needed_id in task["needs"]:
            needed = find_task(studio, needed_id)
            if needed["status"] != "accepted":
                missing.append(f'{person_name(needed["owner_id"])} for "{needed["name"]}"')
        st.caption(f"This can't start yet. Waiting for {', '.join(missing)}.")
        return

    st.markdown("#### Update this task")
    number, save, sent = st.columns([2, 1, 2], vertical_alignment="bottom")
    days_left = number.number_input("Days of work left", min_value=1, max_value=20, value=task["days_left"])
    save.button("Save", on_click=actions.save_days_left, args=[task, days_left], width="stretch")
    sent.button("Work was sent", on_click=actions.mark_sent, args=[task], width="stretch")
    if task["half_planned"] and not task["half_received"]:
        st.button("First half arrived", on_click=actions.mark_half_received, args=[task], width="stretch")


def show_delivery_check(studio, task):
    waiting = names_waiting(studio, task["id"])
    receiver = "the client"
    if waiting:
        receiver = waiting[0]
    st.markdown("#### Was the work good enough?")
    st.markdown(f"The work was sent. Ask {receiver} before you mark it as done.")
    st.button(
        f"Yes, {receiver} can use it",
        type="primary",
        on_click=actions.accept_delivery,
        args=[task],
        width="stretch",
    )
    st.button("No, it needs 1 more day", on_click=actions.reject_delivery, args=[task], width="stretch")


def show_late_test(studio, task, forecast_shown, forecast_now):
    st.markdown("#### Late task update")
    late_days = st.slider(
        "Days late",
        min_value=0,
        max_value=5,
        key="test_late_days",
        label_visibility="collapsed",  # a slider must have a label, but this keeps it off the screen
    )

    if late_days == 0:
        can_wait = count_days_it_can_wait(studio, task["id"])
        if can_wait == 0:
            st.markdown("If this is even 1 day late, a client gets their work late.")
        else:
            st.markdown(f"This can be {count_days(can_wait)} late and every client still gets their work on time.")
        return

    days_early_now = count_days_early(studio, forecast_now)
    days_early_shown = count_days_early(studio, forecast_shown)
    missed_ids = find_missed_projects(days_early_now, days_early_shown)
    if missed_ids:
        names = [studio["projects"][project_id]["name"] for project_id in missed_ids]
        st.markdown(f":red[**These clients get their work late: {', '.join(names)}.**]")
    else:
        st.markdown("**Every client still gets their work on time.**")

    # Count the other tasks that end later than before.
    moved = 0
    moved_elsewhere = 0
    for other in studio["tasks"]:
        ends_later = forecast_shown[other["id"]]["end_day"] > forecast_now[other["id"]]["end_day"]
        if ends_later and other["id"] != task["id"]:
            moved = moved + 1
            if other["project_id"] != task["project_id"]:
                moved_elsewhere = moved_elsewhere + 1
    if moved > 0:
        text = f"This delays {moved} other tasks."
        if moved == 1:
            text = "This delays 1 other task."
        if moved_elsewhere > 0:
            text = f"{text} {moved_elsewhere} of them are in other projects, because they share the same people."
        st.markdown(text)


def show_fixes(studio, task):
    late_days = st.session_state["test_late_days"]
    days_early_if_nothing, options = find_fixes(studio, task["id"], late_days)
    if late_days == 0 and days_early_if_nothing[task["project_id"]] > 0:
        return  # there is nothing to fix

    if days_early_if_nothing[task["project_id"]] == 0 and late_days == 0:
        st.markdown("#### How to gain some time")  # nothing is late yet, but there is no time left over
    else:
        st.markdown("#### How to fix it")
    if options:
        show_option(studio, task, options[0], 0, days_early_if_nothing)
    if len(options) > 1:
        with st.expander(f"Other choices ({len(options) - 1})"):
            for number in range(1, len(options)):
                show_option(studio, task, options[number], number, days_early_if_nothing)


def show_option(studio, task, option, number, days_early_if_nothing):
    """Draw one way to fix the delay. Number 0 is the best one."""
    with st.container(border=True):
        st.markdown(f"**{option['title']}**")
        st.caption(option["note"])
        for project_id, days_early in option["days_early"].items():
            is_changed = days_early != days_early_if_nothing[project_id]
            text = f"{studio['projects'][project_id]['name']}: {describe_result(days_early).lower()}"
            if days_early < 0:
                st.markdown(f":red[{text}]")
            elif is_changed:
                st.markdown(text)

        button_type = "secondary"
        if number == 0:
            button_type = "primary"  # highlight the best choice
        st.button(
            "Choose this",
            key=f"plan-{number}",
            type=button_type,
            on_click=actions.choose_plan,
            args=[task, option],
        )


def show_plan(studio, plan):
    st.markdown(f"#### Plan {plan['number']}: waiting for everyone to agree")
    action_task = find_task(studio, plan["action_task_id"])
    part = ""
    if plan["action_is_first_half"]:
        part = "the first half of "
    with st.container(border=True):
        st.markdown(f"**{plan['title']}**")
        st.markdown(
            f"First step: {person_name(plan['action_owner_id'])} sends {part}"
            f'"{action_task["name"]}" by {format_day(plan["action_day"])}.'
        )

    st.markdown("#### New dates")
    rows = ["| Task | Who | Old date | New date |", "| --- | --- | --- | --- |"]
    for change in plan["changes"]:
        name = find_task(studio, change["task_id"])["name"]
        owner = person_name(change["owner_id"])
        rows.append(
            f"| {name} | {owner} | {format_day(change['old_due_day'])} | {format_day(change['due_day'])} |"
        )
    for project_id, new_client_day in plan["new_client_days"].items():
        project = studio["projects"][project_id]
        old_text = format_day(project["client_day"])
        rows.append(f"| {project['name']} deadline | Client | {old_text} | {format_day(new_client_day)} |")
    st.markdown("\n".join(rows))

    st.markdown("#### Who said yes?")
    for person_id, has_agreed in plan["agreed"].items():
        label = person_name(person_id)
        button_type = "secondary"
        if has_agreed:
            label = f"{label} said yes"
            button_type = "primary"
        st.button(
            label,
            key=f"agree-{person_id}",
            type=button_type,
            on_click=actions.toggle_agreement,
            args=[plan, person_id],
            width="stretch",
        )
    st.caption("Click each name after they agree. The dates only change when everyone has said yes.")
    st.button("Someone said no, cancel plan", on_click=actions.drop_plan, args=[plan])


# ---------- The page itself, from top to bottom ----------


def main():
    st.set_page_config(page_title="DeliverySignal", layout="wide")
    actions.start_session()
    studio = st.session_state["studio"]

    # While the slider is above 0, the screen shows what would happen instead of what is true today.
    forecast_now = make_forecast(studio)
    what_if = create_what_if()
    what_if["extra_days"][st.session_state["selected_id"]] = st.session_state["test_late_days"]
    forecast_shown = make_forecast(studio, what_if)

    show_header(studio)
    show_project_strip(studio, forecast_shown, forecast_now)

    main_column, side_column = st.columns([3, 2], gap="large")
    with main_column:
        tab_names = ["Today", "Timeline", "Responsibility", "History", "Add task"]
        today_tab, timeline_tab, responsibility_tab, history_tab, add_tab = st.tabs(tab_names)
        with today_tab:
            show_follow_ups(studio)
        with timeline_tab:
            show_timeline(studio, forecast_shown, forecast_now)
        with responsibility_tab:
            show_responsibility(studio, forecast_shown)
        with history_tab:
            show_log(studio)
        with add_tab:
            show_add_form(studio)
    with side_column:
        show_side_panel(studio, forecast_shown, forecast_now)

    st.caption(
        "The projects and people are made up. Weekends are skipped, public holidays are not. "
        "If nobody gives an update, the app assumes no work was done that day."
    )


main()
