# DeliverySignal

A handover desk for a project manager who runs several creative projects at once. It shows who promised what to whom, forecasts whether each client date still holds, and tests what can be done when one does not. The studio, clients and people are invented.

## Run it

Open `index.html` in a browser. There is nothing to install.

## Files

| File | What it does |
| --- | --- |
| `index.html` | The empty page: header buttons, the project strip, the main area and the side panel |
| `style.css` | Colours, spacing and layout |
| `engine.js` | Sample data and all the calculations. It never touches the screen |
| `app.js` | Draws the screen from the engine's results and reacts to clicks |

## Main functions in engine.js

| Function | Question it answers |
| --- | --- |
| `sample()` | What projects, people and handovers do we start with? |
| `forecast()` | On which day will each handover really land? |
| `spare()` | How many days are left between the last handover and the client date? |
| `room()` | How far can one handover slip before a client date breaks? |
| `followUps()` | Who should I contact today? |
| `options()` | What can still be done, and what does it do to every project? |
| `makePlan()` and `applyPlan()` | What changes, who must agree, and what happens once they do? |

Data is saved in the visitor's own browser. "Reset sample" brings the sample back.
