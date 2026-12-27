# DeliverySignal

DeliverySignal shows which projects will be late, and how to fix them. It lists who has to finish what, works out if each client gets their work on time, and tries out ways to fix a delay. The studio, clients and people are invented.

It is written in Python. [Streamlit](https://docs.streamlit.io) turns the Python code into a web page, and Plotly draws the timeline.

## Run it

Open this folder in VS Code, open the terminal and type:

```
python -m pip install -r requirements.txt
python -m streamlit run app.py
```

The first line is only needed once. The second opens the app in your browser. Press Ctrl+C in the terminal to stop it.

## Read the code in this order

| File | What it does | Start with |
| --- | --- | --- |
| `try_it.py` | Prints the calculations in the terminal, without the screen | Run `python try_it.py` |
| `data.py` | The sample people, projects and tasks | `create_sample_tasks()` |
| `forecast.py` | Works out when each task will be finished | `make_forecast()` |
| `decisions.py` | Who to contact, how to fix a delay, who must agree | `find_follow_ups()` |
| `timeline.py` | Draws the timeline chart | `draw_timeline()` |
| `actions.py` | What happens after a click | `save_days_left()` |
| `app.py` | Draws the page | `main()`, at the bottom |

`data.py`, `forecast.py` and `decisions.py` hold all the thinking and never touch the screen. `requirements.txt` lists the packages to install, and `.streamlit/config.toml` holds the dark colours.

## How the forecast works

1. Plan the task with the earliest due date first.
2. It starts once everything it needs is finished.
3. It uses the first free days of its owner. Nobody does two things on one day.

Example, if today is Tue 12 Jan:

| Task | Owner | Days left | Needs | Forecast |
| --- | --- | --- | --- | --- |
| Label copy | Sarah | 1 | nothing | 12 Jan |
| Label layout | Daniel | 3 | Label copy | 13 to 15 Jan |
| 3D pouch mockups | Andrew | 2 | Label layout | 18 to 19 Jan |

If the label copy takes 2 more days, each of these ends 2 working days later.

**Days early** = the client deadline minus the day the last task is finished. 1 means one day early, 0 means just on time, and -1 means one day late.

**Can wait 3 days** = the task can be 3 days late and every client still gets their work on time. The code tries 1 extra day, then 2, then 3, until a deadline is missed.

## Good to know

The sample always starts on today's date, and its due dates move along with it. On a weekend it starts on the next Monday. This happens in `find_today()` in `data.py`.

Streamlit runs `app.py` again from top to bottom after every click. The data survives because it is kept in `st.session_state`. Reloading the browser page starts again with the sample.
