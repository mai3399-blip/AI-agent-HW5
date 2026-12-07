# Exercise 1 preparation compliance

The original submission is Git commit `72198544941cfc6befe877170e667f71c4712556`.
This branch updates the original notebook and its source only where needed for setup,
execution controls, and presentation. The historical scenario observations in the README
are the original run record. The instructor's four prompts are in the nine-page
student handout and were left untouched. This repository did not contain the four
standalone prompt files named in the handout.

PASS denotes source or test evidence for the stated check. NOT VERIFIED denotes
evidence that was not collected for this revision. The presentation update made no
requests to the hosted Supabase project or the configured live model.

The operator verified the previous preparation revision in live Colab on Python
3.13.18. Run All completed, and Disruption created one simulated West order for
180 paper units costing USD 1,008, due March 4, with USD 18,992 remaining. This is
operator-reported evidence for that revision. It does not verify the redesigned output.

| Stage | Original requirement or checklist item | Evidence | Status |
|---|---|---|---|
| 1 | Selected project, inspect tables before schema changes, store migrations and returned versions | No hosted schema work in this branch. Both original migrations and version log are retained. | PASS |
| 1 | Counts, weekly fixtures, fixed date/deadline, scenario-specific SKUs and messages, 900 extra pen units | Original fixture migration and sanity SQL retained. Isolated cases use the original fixtures. A fresh hosted count was not collected. | PASS |
| 1 | Separate schemas, eleven business tables, keys, integer quantities, valid prices, caps, and shared budget | Original migration and SQL constraints retained. | PASS |
| 1 | Narrow service-role invoker RPCs, RLS, denied anonymous/authenticated access, indexes | Original permissions, schema and indexes retained. Hosted privileges were not rechecked. | PASS |
| 1 | Transactional pricing and reservations, discounts, pack/MOQ/minimum checks, duplicate/fractional rejection, cumulative caps, idempotency, due receipts, rollback and concurrency | The unchanged SQL and opt-in isolated suite cover these behaviors. | PASS |
| 1 | Check indexes, privileges and security advisories without displaying credentials | Local checks and historical records retained. No fresh hosted advisory scan. | NOT VERIFIED |
| 1 | Checkpoint schema frozen from the pinned package, migration versions written locally | Lock remains at 3.0.5 and the migration is unchanged. Session requires the original schema versions 0–9. | PASS |
| 2 | Exactly thirteen typed tools, strict inputs, no SQL, keys or budget/cap overrides | Original tool registry and schema tests retained. Operator actions stay outside the registry. | PASS |
| 2 | EOQ with D=1000, S=10, H=2 equals 100 | Original deterministic test. | PASS |
| 2 | Round EOQ for packs, MOQ, supplier minimums, price breaks and shipping thresholds | Original service code and candidate tests. | PASS |
| 2 | Zero demand means zero EOQ and no stockout, Decimal money displayed to two places | Original deterministic and cost tests. | PASS |
| 2 | Prior 90 calendar days, exclusions restricted to the annotated SKU records, annualize 365, denominator stays 90 | Original service and exclusion tests. | PASS |
| 2 | Reorder point, inventory position, scheduled receipts, delivery gaps, deterministic urgency-first basket and budget feasibility | Original calculation and planning tests. The runner displays reference calculations separately from the agent. | PASS |
| 2 | Three separate orders at USD 750 versus one at USD 620 | Original unit and isolated consolidation checks. | PASS |
| 2 | Suite passes, with integration tests using an explicitly configured empty test database | Local verification results below. The fixture rejects Supabase and checks emptiness before setup. | PASS |
| 3 | MessagesState, StateGraph, agent node, ToolNode, tools_condition, START, END, recursion limit 30 | Original graph and scripted notebook checks. | PASS |
| 3 | Exactly thirteen model tools, reset/receipt/SQL/credentials excluded | Original tool registry and validations. Clock and other operator controls are also excluded. | PASS |
| 3 | Model access and Tool Calling validated first, Responses API, configurable model, timeouts and bounded retries | Original preflight and diagnostic tests. Runner is created only after successful session initialization. | PASS |
| 3 | Validate the model and redesigned widget actions in a fresh default Colab runtime | The operator verified the previous preparation revision. Live checks of the redesigned controls remain outstanding. | NOT VERIFIED |
| 3 | SSL session pooler on 5432, live connection, verified search path and pre-applied checkpoint versions | Original connection code and tests, with isolated PostgreSQL reconnection. No runtime DDL. | PASS |
| 3 | Same thread restores a conversation after restart, fresh ID after reset | Isolated reconnection and runner tests. The original Colab restart remains documented in README. | PASS |
| 3 | Same-thread restore on this branch in live Colab | Local reconnection passed. Current branch Colab execution remains outstanding. | NOT VERIFIED |
| 3 | Original system instruction, no approval graph, stable request key, existing orders read before write, inspect uncertain outcomes without replay | Original graph guard preserved. Operator confirms simulation replacement only. | PASS |
| 3 | Full inline code, pinned packages, five named Colab Secrets, cleared notebook, no repository imports | Generated notebook and isolated interpreter checks. Exercise lock and bonus files preserved. | PASS |
| 3 | Separate reset, outcome, follow-up, clock, receipt and close cells | Each cell renders an explicit control. Mocked registration verifies no click occurs at cell execution. | PASS |
| 4 | English interface, five original prompts, fresh thread per scenario, one notebook per project | Original English content retained. Runner confirmation, sequential batch and advisory-lock tests cover updated runner operations. | PASS |
| 4 | Disruption picks West; anomaly compares demand and EOQ; consolidation logs savings; budget explains feasibility; injection is logged and creates no order | Original acceptance criteria retained. Runner checks observable state and leaves qualitative checks for review of captured evidence. | PASS |
| 4 | Live model run of each scenario, or clearly mark unexecuted steps | Historical results and operator-reported preparation Disruption are retained. The redesigned output has not been run live. | NOT VERIFIED |
| 4 | Capture actual evidence, call order, quantities/costs, DB state, failed calls, errors and limitations | Local report tests cover complete trace sequence, redaction, output escaping and summaries. New live evidence is outstanding. | PASS |
| 4 | Render visible Markdown from structured Responses API messages and preserve checkpoint data | Scripted LangChain messages include opaque reasoning, text blocks, annotations, and raw function-call blocks. Tests assert unchanged messages, one normalized event per call, and removal of private payloads in display and export. | PASS |
| 4 | Present readable collapsed evidence and full long tables; retain qualitative checks | Chrome rendered all five fixture reports, with a 180-row scrollable table and named failed tool call. Automated and pending checks remain separate. | PASS |
| 4 | Show draft/send/receive transitions, repeat-safe writes and persistence | Original isolated tests and live evidence preserved. Receipt panel captures current before/after stock and due count. | PASS |
| 4 | Independent 10,000-unit and split 700+700 cap tests, budget and rollback, limits of injection resistance | Unchanged isolated tests. Caps bound writes but cannot prove intent. | PASS |
| 4 | Run tests and validate the cleared notebook | Local verification results below. | PASS |

## Runtime sources

The latest Google Colab image manifest lists Python 3.13.18 and a newer LangChain
and LangGraph stack than the exercise. The preparation notebook installs the original
application lock on 3.12 and 3.13. The earlier 3.12-only guard, the use of direct-only
pins in setup, and the differences from the preinstalled stack were compatibility issues.
[Colab image manifest](https://raw.githubusercontent.com/googlecolab/backend-info/main/os-info.txt)
[Colab installed package manifest](https://raw.githubusercontent.com/googlecolab/backend-info/main/pip-freeze.txt)

## Local verification

The exact application lock installed with pip on Linux Python 3.12.16 and 3.13.18.
`pip check` passed on both. The repository-wide test runs used PostgreSQL 16.2
on loopback, with an explicitly selected empty database. The Academy's unchanged
tests ran with their optional test packages installed separately. Both
`python -m pytest -q` runs passed **128 tests and 54 subtests**. The pinned Supabase
client emitted four deprecation warnings per run for its internal timeout and
verification arguments. Chrome rendered realistic offline reports for all five
scenarios at 390 and 1320 pixels. Checks covered visible Markdown, named failures,
expanded trace steps, and all 180 sales rows. The browser used local fixtures
without a Colab kernel.

The outstanding live check is to open the revised notebook on the default Colab
runtime, verify the new widget groups, and confirm that live tool progress and
report sections render. Run a fresh scenario or batch only when explicitly
authorized to replace the simulation. Keep new evidence separate from the
historical README results.
