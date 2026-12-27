"""
actions.py
What happens when someone clicks a button.

Streamlit runs app.py again from top to bottom after every click.
st.session_state is a dictionary that survives between those runs, so that is where the data lives.
The pattern is always the same: change the data here, then Streamlit draws the new screen by itself.
"""

import copy

import streamlit as st

from data import PEOPLE, create_task, create_sample_studio
from decisions import apply_plan, create_plan
from forecast import count_days, find_all_later, find_task, format_day

# ---------- Starting up ----------


def start_session():
    """Create the data on the very first run. On later runs it is already there."""
    if "studio" not in st.session_state:
        st.session_state["studio"] = create_sample_studio()
        st.session_state["undo_steps"] = []  # older copies of the data, newest last
        st.session_state["selected_id"] = "coffee-copy"

    # Streamlit forgets the slider's value whenever the slider is not on the screen, so this has its own check.
    if "test_late_days" not in st.session_state:
        st.session_state["test_late_days"] = 0


# ---------- Small helpers ----------


def remember_for_undo():
    # deepcopy() copies the lists and dictionaries inside too, so later changes can't affect the copy.
    studio_copy = copy.deepcopy(st.session_state["studio"])
    st.session_state["undo_steps"].append(studio_copy)


def add_to_log(text):
    studio = st.session_state["studio"]
    studio["log"].insert(0, {"day": studio["today"], "text": text})  # position 0 = the top of the list


def reset_slider():
    st.session_state["test_late_days"] = 0


def find_active_plan(task_id):
    """Return the plan that is still running for a task, or None."""
    for plan in st.session_state["studio"]["plans"]:
        is_about_this = task_id in (plan["task_id"], plan["action_task_id"])
        if is_about_this and plan["status"] in ("waiting", "agreed"):
            return plan
    return None


# ---------- The buttons at the top ----------


def go_to_next_day():
    remember_for_undo()
    st.session_state["studio"]["today"] += 1
    reset_slider()


def undo():
    st.session_state["studio"] = st.session_state["undo_steps"].pop()  # pop() takes the last item out
    if find_task(st.session_state["studio"], st.session_state["selected_id"]) is None:
        st.session_state["selected_id"] = "coffee-copy"  # the selected task no longer exists
    reset_slider()


def reset_sample():
    remember_for_undo()
    st.session_state["studio"] = create_sample_studio()
    st.session_state["selected_id"] = "coffee-copy"
    reset_slider()


def select_task(task_id):
    st.session_state["selected_id"] = task_id
    reset_slider()


# ---------- Updates about one task ----------


def save_days_left(task, days_left):
    remember_for_undo()
    task["days_left"] = days_left
    task["last_update_day"] = st.session_state["studio"]["today"]
    owner_name = PEOPLE[task["owner_id"]]["name"]
    add_to_log(f'{owner_name}: {count_days(days_left)} left on "{task["name"]}".')
    reset_slider()


def mark_half_received(task):
    remember_for_undo()
    task["half_received"] = True
    task["last_update_day"] = st.session_state["studio"]["today"]
    add_to_log(f'First half of "{task["name"]}" arrived.')
    reset_slider()


def mark_sent(task):
    remember_for_undo()
    task["status"] = "sent"
    task["last_update_day"] = st.session_state["studio"]["today"]
    owner_name = PEOPLE[task["owner_id"]]["name"]
    add_to_log(f'{owner_name} sent "{task["name"]}". It still has to be checked.')
    reset_slider()


def accept_delivery(task):
    remember_for_undo()
    task["status"] = "accepted"
    for plan in st.session_state["studio"]["plans"]:
        if plan["action_task_id"] == task["id"] and plan["status"] == "agreed":
            plan["status"] = "closed"
    add_to_log(f'"{task["name"]}" is done. The next person can use it.')


def reject_delivery(task):
    remember_for_undo()
    task["status"] = "open"
    task["days_left"] = 1
    task["last_update_day"] = st.session_state["studio"]["today"]
    owner_name = PEOPLE[task["owner_id"]]["name"]
    add_to_log(f'"{task["name"]}" could not be used yet. {owner_name} needs 1 more day.')


# ---------- Plans ----------


def choose_plan(task, option):
    studio = st.session_state["studio"]
    remember_for_undo()
    plan = create_plan(studio, task["id"], option)
    studio["plans"].append(plan)
    add_to_log(f'New plan: {option["title"]}. Waiting for everyone to agree.')
    reset_slider()


def toggle_agreement(plan, person_id):
    remember_for_undo()
    plan["agreed"][person_id] = not plan["agreed"][person_id]  # True becomes False, False becomes True

    everyone_agreed = all(plan["agreed"].values())
    if everyone_agreed:
        apply_plan(st.session_state["studio"], plan)
        st.session_state["selected_id"] = plan["action_task_id"]
        names = [PEOPLE[agreed_id]["name"] for agreed_id in plan["agreed"]]
        add_to_log(f"Plan {plan['number']} agreed by {', '.join(names)}. The dates are updated.")


def drop_plan(plan):
    remember_for_undo()
    plan["status"] = "dropped"
    add_to_log(f"Plan {plan['number']} cancelled because someone said no.")


# ---------- Adding a task ----------


def find_form_problem(form):
    """Return a message if something is wrong with the form, or None if it is fine."""
    studio = st.session_state["studio"]
    if form["name"].strip() == "":  # strip() removes spaces at both ends
        return "Type a name for the task."
    if form["is_new_project"] and form["new_project_name"].strip() == "":
        return "Give the new project a name."

    # A can't wait for B while B waits for A.
    needs_id = form["needs_id"]
    next_id = form["next_id"]
    if needs_id is not None and next_id is not None:
        if needs_id == next_id or needs_id in find_all_later(studio, next_id):
            return "These two tasks would wait for each other forever. Pick a different one."
    return None


def add_task(form):
    """Add the task from the form. app.py has already checked it with find_form_problem()."""
    studio = st.session_state["studio"]
    remember_for_undo()
    new_id = f"added-{studio['next_number']}"
    studio["next_number"] += 1

    project_id = form["project_id"]
    if form["is_new_project"]:
        project_id = f"project-{new_id}"
        studio["projects"][project_id] = {
            "name": form["new_project_name"].strip(),
            "type": "New project",
            "client_day": form["new_project_day"],
        }

    needs = []
    if form["needs_id"] is not None:
        needs.append(form["needs_id"])

    skill = ""  # clients have no skill
    if PEOPLE[form["owner_id"]]["skills"]:
        skill = PEOPLE[form["owner_id"]]["skills"][0]  # assume the person's main skill

    new_task = create_task(
        task_id=new_id,
        project_id=project_id,
        name=form["name"].strip(),
        owner_id=form["owner_id"],
        skill=skill,
        days_left=form["days_left"],
        due_day=form["due_day"],
        needs=needs,
        status="open",
        last_update_day=studio["today"],
    )
    studio["tasks"].append(new_task)
    if form["next_id"] is not None:
        find_task(studio, form["next_id"])["needs"].append(new_id)

    owner_name = PEOPLE[form["owner_id"]]["name"]
    add_to_log(f'Added "{new_task["name"]}" for {owner_name}, due {format_day(form["due_day"])}.')
    select_task(new_id)
