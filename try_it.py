"""
try_it.py
Runs the calculations without the screen, so you can see what the functions return.
Start it from the terminal with:  python try_it.py
Change a number, run it again, and see what moves.
"""

from data import create_sample_studio
from decisions import find_follow_ups, find_fixes
from forecast import count_days_it_can_wait, count_days_early, create_what_if, format_day, make_forecast

studio = create_sample_studio()

print("1. When will each Sunset Coffee task be finished?")
forecast = make_forecast(studio)
for task in studio["tasks"]:
    if task["project_id"] == "coffee" and task["status"] != "accepted":
        dates = forecast[task["id"]]
        print("  ", task["name"], "-", format_day(dates["start_day"]), "to", format_day(dates["end_day"]))

print("\n2. How many days early is each project? (a minus means late)")
print("  ", count_days_early(studio, forecast))

print("\n3. What if the label copy takes 2 more days?")
what_if = create_what_if()
what_if["extra_days"]["coffee-copy"] = 2  # try 1 or 3 here
print("  ", count_days_early(studio, make_forecast(studio, what_if)))

print("\n4. How many days can the label copy wait before a client deadline is missed?")
print("  ", count_days_it_can_wait(studio, "coffee-copy"), "days")

print("\n5. Who should I contact today?")
for follow_up in find_follow_ups(studio):
    print("  ", follow_up["task"]["name"], "-", follow_up["reason"])

print("\n6. How can we fix it if the label copy is 2 days late?")
days_early_if_nothing, options = find_fixes(studio, "coffee-copy", 2)
for option in options:
    print("  ", option["title"], option["days_early"])
