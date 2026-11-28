# תוכנית המימוש · האקדמיה לסוכן המלאי

## עברית וכיווניות באב־הטיפוס ובהמשך

ברירת המחדל לכל מסך לימודי היא עברית עם `lang="he"` ו־`dir="rtl"`. תפריט הניווט נמצא בצד ימין במסך רחב ומעל התוכן במסך צר. כותרות והתראות בעברית, ומספרים עם יחידות מוצגים כך שסדר הקריאה נשמר. קוד, SQL, מזהים, נוסחאות ושדות מספריים מבודדים בכיוון משמאל לימין. נתוני ההתקדמות שומרים את אותם שמות שדות ב־JSON כדי שייצוא מהגרסה הקודמת יישאר קריא.

לפני פרסום כל מודול חדש ומבחן הסיום יש לבדוק עברית וכיווניות גם בתרגילי טקסט, במשוב שגיאות ובחלופה הידנית. בדיקות הדפדפן בודקות את מיקום הסרגל, כיוון הקוד והיעדר גלילה אופקית של המסך ברוחב צר. בדיקת Colab ידנית נדרשת כדי לוודא שהתצוגה המוטמעת והתרגול הידני עובדים בתוך המחברת בפועל.

Build a self-contained teaching notebook in Colab. Keep the homework submission at commit `72198544941cfc6befe877170e667f71c4712556` as the reference for examples, excerpts, and verified outcomes.

## Proposed architecture

```text
Inline fictional fixtures and labeled excerpts
                 ↓
Deterministic Python functions and scripted event traces
                 ↓
Notebook controls → session state → charts, tables and explanations
                                 ↘ quizzes → score and review suggestions
```

- **Lessons and fixtures.** Embed English explanations, small fixture tables, question data, and source excerpts in generated cells. Keep a manifest of the original file, symbol, and submission commit used for each excerpt. Label a simplified fixture when it omits behavior from the source. Use three consistent evidence labels: **Academy simulation**, **Original Colab observation**, and **Original automated test**.
- **Local computation.** Use Python's standard-library `Decimal`, dates, and data classes for calculations and state. Use a deterministic step engine for the order lifecycle, budget interleaving, and the scripted graph trace. It should be possible to test the engine without a notebook front end. Inputs enter through defined fields, and the explorer shows table rows without a free-form SQL console.
- **Presentation.** Start with notebook-native markdown and standard widgets for module selection, controls, progress, and feedback. Show heading, goal, activity, and explanation in the same order throughout. Give plots a table equivalent, label units and states, use contrast and textual status cues, and make an ordered text transcript available for each animation. Prefer keyboard-operable buttons, dropdowns, and numeric inputs.
- **Isolation.** The academy should run with no OpenAI or Supabase configuration. Embed sample data and any required non-code assets. Avoid importing the original runtime modules in the student notebook. Any optional widget or plotting package must be pinned in a bonus-only dependency file after validation. Keep a standard-library/text path available when the rich controls fail.

## Features and expected behavior

| Feature | Modules | Proposed behavior and fallback |
|---|---|---|
| Learning dashboard | All | Module navigation and explicit completed/attempted indicators. A numbered notebook outline and progress summary remain usable in text mode. |
| EOQ and inventory calculator | 3 | Plot raw EOQ, cost, feasible pack candidates, MOQ, discount tiers and budget/cap exclusions. Show reorder and stockout timelines separately. Provide exact values and feasible candidates in a table. |
| Consolidation simulator | 6 | Assign lines to baskets and show merchandise, fee, shipping and total per basket. Reproduce the USD 750 and USD 620 fixture quotes. |
| Database explorer | 2 | Read-only filters for orders, lines, SKU/offers and run state. Highlight key relationships and show a role-permission map explicitly labeled as illustrative. |
| Visual LangGraph debugger | 5 | Step through scripted node transitions, tool errors, and a terminal reply. Use the original graph structure and example trace labels. Display a step table when play controls are unavailable. |
| Shared-budget simulation | 7 | Interleave two clients deterministically. Compare a stale-read demonstration with the serialized outcome and cite the original PostgreSQL concurrency test. |
| Draft, send and receive simulator | 8 | Track reserved quantity, on hand, on order, simulated date and receipt count independently. Include early receipt and repeated operations. |
| Checkpoint and idempotency demo | 8 | Rehydrate local conversation state by thread ID, reconcile the order table, replay an identical request, then compare a changed request. Keep simulated checkpoints separate from simulated order records. |
| Prompt-injection lab | 9 | Replay the fictional supplier instruction and let the student select the justified response. Run separate 10,000- and 700-plus-700-unit cap cases. Describe observed behavior at each control layer. |
| Short animated lessons | 5, 7, 8 | Use discrete frames with Play, Pause, Previous, Next, and Reset. Motion starts only on request. Every frame has a text description. |
| Find-the-bug exercises | 4, 5, 8 | Use three actual issues: choosing the generic Supabase `ClientOptions` instead of the synchronous import, an unconditional notebook close cell, and a Decimal validation regex in the serialized EOQ tool schema. Use safe local stand-ins for each failure. Show the excerpt, the observable symptom, and the smallest correction. |
| Quizzes and final exam | All, 10 | Reveal an explanation immediately after a module answer. Score exam items deterministically using an explicit rubric and map missed topics to modules. Include at least one written self-check for explaining a trade-off. |

## Proposed file structure

```text
bonus/
  README.md
  learning_objectives.md
  implementation_plan.md
  build_academy.py           proposed generator
  inventory_agent_academy.ipynb
  academy/                   proposed local engines, lesson data and widget views
  tests/                     proposed lesson, engine and notebook checks
  requirements*.txt          proposed bonus-only pins, if needed
```

The first three files were the planning deliverables. See the bonus README for the prototype file list. A future generator would inline the
content and app code into one notebook for Colab, with cleared outputs. Tests would run
against the bonus engines and generated cells with repository imports and outbound
network access blocked during the exercises.

## Development stages and acceptance gates

1. **Compatibility prototype.** Verify standard controls, Plot/Table rendering, step buttons, and text-only operation in a fresh Colab session. Check whether widget initialization or a runtime restart is needed. Confirm the notebook opens with an empty outputs list and does not ask for credentials.
2. **Engines and parity cases.** Implement calculations and fixture-driven examples. Compare the known EOQ case (100), consolidation quote (USD 620 versus USD 750), stock transitions, budget race, and cap rejection with the original source and tests. Explicitly document where a teaching engine simplifies SQL or graph behavior.
3. **Modules and dashboard.** Build the ten modules, evidence labels, visual and text views, and explanatory quiz feedback. Use the traceability matrix to check coverage. Verify button labels, keyboard paths, and that animation can be paused.
4. **Exam and pilot.** Author the rubric, module review suggestions, and learner-facing fallback instructions. Test score calculations and progress restoration. Run the inline notebook in a fresh local environment and manually verify the flows in Colab. Record actual compatibility results separately from the earlier homework evidence.

## Compatibility limits and open decisions

| Area | Limit and proposed decision |
|---|---|
| Widgets | Jupyter provides suitable standard controls. Exact layout and callbacks still need a Colab pilot. Prefer standard controls over third-party custom widget renderers. Keep text and ordinary parameter cells as fallbacks. [Jupyter widget list](https://ipywidgets.readthedocs.io/en/stable/examples/Widget%20List.html) |
| Animations | Runtime-backed timers and rich outputs can be interrupted or slow. Use a small set of frames and keep manual step controls usable without playback. Prototype the playback mechanism before choosing a library. |
| Progress | Session state is the default. Colab virtual machines have a limited lifetime, so progress across restarts needs an explicit portable mechanism. The approved prototype uses optional, copyable JSON progress export and import. It stores current quiz selections and derives progress and scores from them. [Colab FAQ](https://research.google.com/colaboratory/faq.html) |
| Notebook packaging | Keep the notebook-native interface. A separately hosted dashboard would change the deployment model. Decide exact package pins after the compatibility prototype, then keep a non-widget path. |
| Final exam | The approved design is 20 questions with a suggested 80% passing score, unlimited attempts, explanatory feedback, and topic-based review links. |
| Evidence fidelity | Scripted traces teach causality but can omit real timing and failure details. Preserve the documented historical failures and the missing immediate pre-receipt snapshot. The pilot can verify notebook behavior and educational parity independently. |
