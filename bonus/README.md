# Inventory Agent Academy – Learn, Experiment & Test Yourself

This optional bonus helps you explain and test the inventory agent you built in Homework 5. You'll predict what the agent will do, inspect the code responsible for the result, and explain which part of the system you can rely on and why.

## Learning experience

Start with a dashboard and choose one of ten short modules. Each module follows the same sequence: learn a concept, read a small excerpt from the assignment, predict an outcome, try a simulation, then check your answer. Text summaries accompany the charts and animations. A final challenge asks you to justify a plan and recover from an uncertain order result.

The proposed Colab notebook uses local fictional data, deterministic calculations, and scripted agent responses. It requires no model or database credentials, paid service, or live database. The assignment's live Colab observations appear as labeled case studies. Educational simulations and excerpts from the existing automated tests have their own labels.

| Document | What to review |
|---|---|
| [Curriculum and traceability](learning_objectives.md) | Ten modules, source excerpts, experiments, prediction prompts, answer feedback, and the mapping to the instructor's objectives. |
| [Implementation plan](implementation_plan.md) | Proposed Colab architecture, isolation boundaries, design and accessibility, development stages, and compatibility decisions. |

## Source baseline

The original submission is commit `72198544941cfc6befe877170e667f71c4712556`. The [original repository README](../README.md) records the observed Colab results and their limitations. For example, the disruption and consolidation scenarios completed despite tool-call errors, and the live receipt demonstration lacked an immediate pre-receipt inventory snapshot. The 90-test result belongs to the original suite.

## Prototype

Open `inventory_agent_academy.ipynb` in Colab and run **Open the academy**. Use the
sidebar to switch between all ten module entries. Module 1 and the Module 3 EOQ lab
are available. The other entries show previews. Module 1 counts as complete when all
four knowledge checks are correct. The EOQ lab has three practice questions and its
own progress count. Answers can be changed any number of times.

Use **Save or restore progress → Export JSON** to copy an optional progress snapshot.
In a new runtime, rerun **Open the academy**, paste the JSON, and select **Import JSON**.
The exported data records quiz answers for the two available sections. It excludes
identities, credentials, and inventory or conversation data. If the interactive panel
is unavailable, use the manual notebook lesson and EOQ cell.

The planned final exam will contain 20 questions with a suggested 80% passing score
and unlimited attempts. It will combine multiple choice, code reading, prediction,
debugging and scenario questions. The exam preview describes the plan. Exam scoring
and the remaining modules are outside this prototype.

| File | Purpose |
|---|---|
| `build_academy.py` | Generates the self-contained notebook. |
| `academy/prototype.html` and `academy/ui.js` | Dashboard, first lesson, animation, EOQ charts, controls and feedback. |
| `academy/core.js` | Offline fixtures, checks, EOQ calculations and progress handling. |
| `tests/` | Calculation, notebook artifact and browser interaction checks. |

From the homework repository root, build and run the dependency-free local checks with:

```text
python bonus/build_academy.py
python bonus/build_academy.py --check
python -m unittest discover -s bonus/tests
node --test bonus/tests/core.test.js
```

The optional browser test uses Playwright Core 1.55.0 and a local Chrome executable.
Install the test driver in a separate temporary directory. Generate a temporary HTML
page with `python bonus/build_academy.py --html <temporary-path>`. Set
`PLAYWRIGHT_CORE_PATH` to the test driver's package directory, `CHROME_PATH` to the browser
executable, and `ACADEMY_HTML` to that generated page. Run
`node --test bonus/tests/browser.test.js`. The browser test hosts the page in a
script-only sandbox and blocks external requests.

### Colab smoke test

1. Open the notebook in a fresh Colab runtime. Run **Open the academy** and confirm the panel opens without packages, credentials, or account connections.
2. Enter Module 1. Select a diagram step, then use Play, Pause and Next. Try an incorrect and a correct quiz answer and check both explanations.
3. Switch to the EOQ lab. Confirm the default theoretical EOQ is 100 units. Change demand and toggle the discount. Check the three graphs and candidate table refresh. Enter zero demand and check that the lab reports no order needed.
4. Export the progress JSON. Restart the runtime, reopen the academy, import the JSON and confirm that the answers and progress return.
5. Run **Manual EOQ and feasible quantity comparison** and confirm the fallback prints the result and candidate costs.

Colab browser execution has not been verified for this prototype. Browser output
sandbox support, chart rendering, and widget controls inside the actual notebook
remain part of the smoke test.
