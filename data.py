"""
data.py
The invented studio: its people, clients, projects and tasks.
To try your own example, this is the only file you need to change.
"""

from datetime import date, datetime, timedelta, timezone

# ---------- Working days ----------

# Every date is stored as a working-day number, so adding 1 always means "the next working day".
# Mon 5 Jan 2026 is day 0, Tue 6 Jan is day 1, Fri 9 Jan is day 4, Mon 12 Jan is day 5.
FIRST_MONDAY = date(2026, 1, 5)

MALAYSIA_TIME = timezone(timedelta(hours=8))  # 8 hours ahead of UTC, wherever the app is running


def working_day(date_text):
    """Turn a date such as "2026-01-13" into a working-day number, here 6."""
    chosen_date = date.fromisoformat(date_text)
    calendar_days = (chosen_date - FIRST_MONDAY).days
    full_weeks = calendar_days // 7  # // divides and rounds down: 8 // 7 is 1
    weekday = calendar_days % 7  # % gives what is left over: 8 % 7 is 1 (0 = Monday, 6 = Sunday)
    if weekday > 4:
        weekday = 4  # Saturday and Sunday count as Friday
    return full_weeks * 5 + weekday


def to_date(day_number):
    """The opposite of working_day(): turn 6 back into the date 13 Jan 2026."""
    full_weeks = day_number // 5
    weekday = day_number % 5
    return FIRST_MONDAY + timedelta(days=full_weeks * 7 + weekday)


def find_today():
    """Return today as a working-day number. On a weekend, return the next Monday."""
    today = datetime.now(MALAYSIA_TIME).date()
    day_number = working_day(str(today))
    if today.weekday() > 4:  # 5 = Saturday, 6 = Sunday
        day_number = day_number + 1  # working_day() gave the Friday, so one day later is Monday
    return day_number


# ---------- People ----------

# Skills decide who can take over whose work.
# Clients are listed too, because the team also waits for their feedback and sign-off.
PEOPLE = {
    "sarah": {"name": "Sarah", "role": "Copywriter", "skills": ["copy"], "is_client": False},
    "daniel": {"name": "Daniel", "role": "Packaging designer", "skills": ["layout", "brand"], "is_client": False},
    "rachel": {
        "name": "Rachel",
        "role": "Brand designer",
        "skills": ["brand", "layout", "ui"],
        "is_client": False,
    },
    "emily": {"name": "Emily", "role": "UI/UX designer", "skills": ["ui", "copy"], "is_client": False},
    "andrew": {"name": "Andrew", "role": "3D and motion artist", "skills": ["3d"], "is_client": False},
    "ben": {"name": "Ben", "role": "Web developer", "skills": ["web"], "is_client": False},
    "client_coffee": {"name": "Sunset Coffee", "role": "Client", "skills": [], "is_client": True},
    "client_pantry": {"name": "Green Pantry", "role": "Client", "skills": [], "is_client": True},
    "client_hotel": {"name": "Daybreak Hotel", "role": "Client", "skills": [], "is_client": True},
    "client_skincare": {"name": "Glow Skincare", "role": "Client", "skills": [], "is_client": True},
}


# ---------- The sample studio ----------


def create_sample_studio():
    """
    Return a fresh copy of the sample studio. The "Start over" button calls this again.
    All dates are counted from today: today - 1 is the last working day, today + 8 is 8 working days from now.
    """
    today = find_today()
    projects = {
        "coffee": {"name": "Sunset Coffee", "type": "Coffee packaging", "client_day": today + 8},
        "pantry": {
            "name": "Green Pantry",
            "type": "Grocery brand identity",
            "client_day": today + 12,
        },
        "hotel": {"name": "Daybreak Hotel", "type": "Hotel website", "client_day": today + 14},
        "skincare": {
            "name": "Glow Skincare",
            "type": "Skincare campaign site",
            "client_day": today + 18,
        },
    }
    return {
        "today": today,
        "projects": projects,
        "tasks": create_sample_tasks(today),
        "plans": [],  # plans the project manager has chosen
        "log": [],  # everything that happened, newest first
        "next_number": 1,  # used to number new plans and tasks
        "priority_project_id": None,  # set when one project is put first for everyone
    }


def create_task(task_id, project_id, name, owner_id, skill, days_left, due_day, needs, status, last_update_day):
    """Return one task as a dictionary."""
    return {
        "id": task_id,
        "project_id": project_id,
        "name": name,
        "owner_id": owner_id,  # who does it
        "skill": skill,  # the skill it needs (empty for clients, whose work can't be reassigned)
        "days_left": days_left,  # working days of work still to do
        "due_day": due_day,  # the day it should be finished
        "needs": needs,  # ids of the tasks that must arrive before this one can start
        "status": status,  # "open" = being worked on, "sent" = not checked yet, "accepted" = receiver can use it
        "last_update_day": last_update_day,  # the last day the project manager heard about it
        # These three are only used when someone agrees to send the first half early.
        "half_planned": False,
        "half_received": False,
        "half_due_day": None,
    }


def create_sample_tasks(today):
    return [
        # Sunset Coffee
        create_task(
            task_id="coffee-direction",
            project_id="coffee",
            name="Design direction approval",
            owner_id="client_coffee",
            skill="",
            days_left=0,
            due_day=today - 2,
            needs=[],
            status="accepted",
            last_update_day=today - 2,
        ),
        create_task(
            task_id="coffee-copy",
            project_id="coffee",
            name="Label copy",
            owner_id="sarah",
            skill="copy",
            days_left=1,
            due_day=today - 1,
            needs=["coffee-direction"],
            status="open",
            last_update_day=today - 2,
        ),
        create_task(
            task_id="coffee-layout",
            project_id="coffee",
            name="Label layout, 3 flavours",
            owner_id="daniel",
            skill="layout",
            days_left=3,
            due_day=today + 2,
            needs=["coffee-copy"],
            status="open",
            last_update_day=today - 1,
        ),
        create_task(
            task_id="coffee-mockups",
            project_id="coffee",
            name="3D pouch mockups",
            owner_id="andrew",
            skill="3d",
            days_left=2,
            due_day=today + 4,
            needs=["coffee-layout"],
            status="open",
            last_update_day=today - 1,
        ),
        create_task(
            task_id="coffee-signoff",
            project_id="coffee",
            name="Client sign-off",
            owner_id="client_coffee",
            skill="",
            days_left=2,
            due_day=today + 6,
            needs=["coffee-mockups"],
            status="open",
            last_update_day=today - 2,
        ),
        create_task(
            task_id="coffee-print",
            project_id="coffee",
            name="Print-ready files",
            owner_id="daniel",
            skill="layout",
            days_left=1,
            due_day=today + 7,
            needs=["coffee-signoff"],
            status="open",
            last_update_day=today - 1,
        ),
        # Green Pantry
        create_task(
            task_id="pantry-routes",
            project_id="pantry",
            name="Logo routes",
            owner_id="rachel",
            skill="brand",
            days_left=0,
            due_day=today - 3,
            needs=[],
            status="accepted",
            last_update_day=today - 3,
        ),
        create_task(
            task_id="pantry-feedback",
            project_id="pantry",
            name="Logo feedback",
            owner_id="client_pantry",
            skill="",
            days_left=1,
            due_day=today,
            needs=["pantry-routes"],
            status="open",
            last_update_day=today - 3,
        ),
        create_task(
            task_id="pantry-logo",
            project_id="pantry",
            name="Final logo and colours",
            owner_id="rachel",
            skill="brand",
            days_left=3,
            due_day=today + 3,
            needs=["pantry-feedback"],
            status="open",
            last_update_day=today - 1,
        ),
        create_task(
            task_id="pantry-voice",
            project_id="pantry",
            name="Tagline and voice guide",
            owner_id="sarah",
            skill="copy",
            days_left=2,
            due_day=today + 5,
            needs=["pantry-routes"],
            status="open",
            last_update_day=today - 2,
        ),
        create_task(
            task_id="pantry-guidelines",
            project_id="pantry",
            name="Brand guidelines",
            owner_id="rachel",
            skill="brand",
            days_left=3,
            due_day=today + 8,
            needs=["pantry-logo", "pantry-voice"],
            status="open",
            last_update_day=today - 1,
        ),
        create_task(
            task_id="pantry-signoff",
            project_id="pantry",
            name="Client sign-off",
            owner_id="client_pantry",
            skill="",
            days_left=2,
            due_day=today + 10,
            needs=["pantry-guidelines"],
            status="open",
            last_update_day=today - 3,
        ),
        create_task(
            task_id="pantry-assets",
            project_id="pantry",
            name="Final asset pack",
            owner_id="rachel",
            skill="brand",
            days_left=1,
            due_day=today + 11,
            needs=["pantry-signoff"],
            status="open",
            last_update_day=today - 1,
        ),
        # Daybreak Hotel
        create_task(
            task_id="hotel-sitemap",
            project_id="hotel",
            name="Sitemap",
            owner_id="emily",
            skill="ui",
            days_left=0,
            due_day=today - 2,
            needs=[],
            status="accepted",
            last_update_day=today - 2,
        ),
        create_task(
            task_id="hotel-design",
            project_id="hotel",
            name="Homepage and room pages",
            owner_id="emily",
            skill="ui",
            days_left=2,
            due_day=today + 1,
            needs=["hotel-sitemap"],
            status="open",
            last_update_day=today - 1,
        ),
        create_task(
            task_id="hotel-copy",
            project_id="hotel",
            name="Website copy",
            owner_id="sarah",
            skill="copy",
            days_left=3,
            due_day=today + 3,
            needs=["hotel-sitemap"],
            status="open",
            last_update_day=today - 2,
        ),
        create_task(
            task_id="hotel-build",
            project_id="hotel",
            name="Front-end build",
            owner_id="ben",
            skill="web",
            days_left=5,
            due_day=today + 8,
            needs=["hotel-design", "hotel-copy"],
            status="open",
            last_update_day=today - 1,
        ),
        create_task(
            task_id="hotel-review",
            project_id="hotel",
            name="Client review",
            owner_id="client_hotel",
            skill="",
            days_left=2,
            due_day=today + 10,
            needs=["hotel-build"],
            status="open",
            last_update_day=today - 2,
        ),
        create_task(
            task_id="hotel-launch",
            project_id="hotel",
            name="Fixes and launch",
            owner_id="ben",
            skill="web",
            days_left=2,
            due_day=today + 13,
            needs=["hotel-review"],
            status="open",
            last_update_day=today - 1,
        ),
        # Glow Skincare
        create_task(
            task_id="skincare-photos",
            project_id="skincare",
            name="Product photos",
            owner_id="client_skincare",
            skill="",
            days_left=0,
            due_day=today,
            needs=[],
            status="sent",
            last_update_day=today,
        ),
        create_task(
            task_id="skincare-animation",
            project_id="skincare",
            name="Product animation",
            owner_id="andrew",
            skill="3d",
            days_left=4,
            due_day=today + 7,
            needs=["skincare-photos"],
            status="open",
            last_update_day=today - 1,
        ),
        create_task(
            task_id="skincare-design",
            project_id="skincare",
            name="Campaign page design",
            owner_id="emily",
            skill="ui",
            days_left=3,
            due_day=today + 6,
            needs=["skincare-photos"],
            status="open",
            last_update_day=today - 1,
        ),
        create_task(
            task_id="skincare-copy",
            project_id="skincare",
            name="Campaign copy",
            owner_id="sarah",
            skill="copy",
            days_left=2,
            due_day=today + 8,
            needs=["skincare-photos"],
            status="open",
            last_update_day=today - 2,
        ),
        create_task(
            task_id="skincare-build",
            project_id="skincare",
            name="Page build",
            owner_id="ben",
            skill="web",
            days_left=3,
            due_day=today + 12,
            needs=["skincare-animation", "skincare-design", "skincare-copy"],
            status="open",
            last_update_day=today - 1,
        ),
        create_task(
            task_id="skincare-signoff",
            project_id="skincare",
            name="Client sign-off",
            owner_id="client_skincare",
            skill="",
            days_left=1,
            due_day=today + 14,
            needs=["skincare-build"],
            status="open",
            last_update_day=today,
        ),
        create_task(
            task_id="skincare-launch",
            project_id="skincare",
            name="Launch",
            owner_id="ben",
            skill="web",
            days_left=1,
            due_day=today + 16,
            needs=["skincare-signoff"],
            status="open",
            last_update_day=today - 1,
        ),
    ]
