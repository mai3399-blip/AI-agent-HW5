# תוכנית הלמידה · האקדמיה לסוכן המלאי

## דרישת שפה לכל התוכן הלימודי

כל המודולים, התרגילים, המשוב ומבחן הסיום יוצגו בעברית ברורה, בכיוון ימין לשמאל. בכל הופעה ראשונה של מונח מרכזי יוצג הסבר בעברית לצד השם המקצועי באנגלית. דוגמאות קוד, שמות פונקציות, מזהים, SQL ונוסחאות יישארו בצורתם המקורית ומשמאל לימין.

בכל מודול יהיו 3–5 שאלות עם הסבר לאחר כל בחירה. התלמידים יוכלו לעבור בין מודולים, לענות שוב ולייצא את ההתקדמות ל־JSON. מבחן הסיום יכלול 20 שאלות וציון מעבר מומלץ של 80%. מפרט התוכן שמופיע בהמשך משמש מפת ייחוס למקורות המטלה ולבניית השיעורים בעברית.

The curriculum follows the instructor's Goal on page 1 and Learning Checkpoints on page 8. Each module begins with a prediction and ends with an explanation tied to the original source. The answers below are the feedback the future notebook will reveal after an attempt.

## 1. Meet the Inventory Agent

- **Objectives and theory.** Separate the model's job of interpreting a request and choosing tools from the tool's job of producing a defined result and the database's job of deciding whether an order is allowed. A SKU is a product identifier. A draft reserves capacity before simulated sending.
- **Source and visual.** In [inventory_agent.py](../inventory_agent.py), `INSTRUCTIONS` tells the model to use supplier text as evidence, and `guard` checks the run, write mode, and prior order read. Diagram: user request → model chooses → tool calculates or requests a write → database validates → model explains.
- **Experiment and prediction.** Route cards labeled “interpret a delay,” “compute shipping,” and “reserve budget” to their owners. Predict what happens when an analysis-only request leads the scripted model to propose a draft.
- **Feedback.** Interpretation belongs to the model, shipping arithmetic to the cost tool, and budget reservation to PostgreSQL. The graph rejects the draft in analysis-only mode before the write RPC.
- **Scenario connection.** Contrast the replenishment request in Disruption with the report-only request in Injection.

## 2. Database and Supabase

- **Objectives and theory.** Read rows, identify primary and foreign keys, and explain a schema as a namespace for tables and functions. An RPC is a named database function called through an API. Row-level security and grants constrain access for roles. A run ID separates scenario resets.
- **Source and visual.** Use [migration 01](../migrations/01_inventory_stage_one.sql): `inventory.po_lines` references the order/supplier pair and the supplier/SKU offer. `inventory_snapshot()` returns current-run inventory evidence. [Migration 02](../migrations/02_inventory_checkpoints.sql) defines the checkpoint tables separately. Draw an entity diagram linking products, supplier offers, order lines, orders, and the current run.
- **Experiment and prediction.** Select a supplier and SKU in a read-only fixture explorer and follow their references into offers and orders. Toggle the active scenario. Predict whether a candidate line for a missing supplier/SKU pair is valid.
- **Feedback.** A product and a supplier can both exist while the pair is absent. The draft RPC rejects the line. The browser policy view illustrates role checks, while real enforcement lives in PostgreSQL.
- **Scenario connection.** Compare the Disruption master lead time with the effective lead time returned by the snapshot.

## 3. Demand, EOQ and Inventory Calculations

- **Objectives and theory.** Demand is how many units customers use per day. Economic order quantity (EOQ) is a continuous estimate of the batch size that balances the ordering and holding costs in its formula. A minimum order quantity (MOQ) is a lower bound, a pack is the quantity increment, and an all-unit discount applies its tier price to every unit in a qualifying line. Understand rounded candidates, supplier basket minima, shipping thresholds, and remaining run caps.
- **Source and visual.** In [inventory_service.py](../inventory_service.py), `demand` divides eligible units by 90 and annualizes by 365. `eoq` returns `(2 * annual * ordering / holding).sqrt()`; `calculate_eoq` uses holding cost per unit equal to price × annual holding rate. `quantity_candidates`, `rounded`, `unit_price`, and `basket` evaluate candidate quantities and delivered cost. Plot the continuous curve, mark feasible candidates and tiers, and show safety stock and due receipts on a separate inventory timeline.
- **Experiment and prediction.** Change demand, fee, holding rate, MOQ, pack size, or a price break. Predict the unconstrained EOQ for annual demand 1,000, fee 10 and unit holding cost 2. Toggle the annotated February 14 sale and explain the changed forecast.
- **Feedback.** EOQ is 100 before constraints. A feasible recommendation can differ after rounding and pricing. Excluding the pen record removes the full 910-box aggregate, including ordinary sales. The denominator stays 90. Reorder point uses daily demand × effective lead days + safety stock. Stockout projection credits due sent receipts at the start of the simulated day.
- **Scenario connection.** Anomaly illustrates exclusion and EOQ. Disruption illustrates how effective lead time changes risk.

## 4. Understanding the 13 Tools

- **Objectives and theory.** A typed tool advertises named input fields and validates arguments before running a function. Distinguish read-only calculations from writes, and recognize that a tool result can still fail if the SKU, dates, or order are invalid.
- **Source and visual.** [inventory_tools.py](../inventory_tools.py) builds each `StructuredTool` with `ConfigDict(extra="forbid")`; `EmptyInputTool` validates the empty-input case. Use cards showing the input, output and guarantee in the tool guide below.
- **Experiment and prediction.** Match task cards to the minimal tool set, then submit an extra `budget_override` field or an incorrect product identifier in the simulator.
- **Feedback.** Extra fields fail schema validation. A valid string can still name a SKU outside the active run. Compare this with the consolidation run, where the agent recovered after two incorrect product lookups.
- **Scenario connection.** Map each tool to an observed operation or a reference check from the five scenarios. Discuss why a successful scenario can contain failed tool calls.

| Tool | Input → output and guarantee |
|---|---|
| `list_inventory` | No arguments → active run, stock, caps, budget reservations, and orders in the agent wrapper. Read-only. |
| `get_sales_history` | Active SKU → dated sales records and record IDs. Read-only. |
| `get_supplier_options` | Active SKU → offers, prices, tiers, master/effective leads. Read-only. |
| `get_supplier_messages` | No arguments → current scenario supplier text tagged untrusted. Read-only. |
| `estimate_demand` | SKU and optional annotated IDs → daily/annual demand and window. Exclusions validated. |
| `calculate_eoq` | SKU, supplier, holding rate, optional IDs → raw EOQ and ranked feasible candidates. Decimal inputs are validated in Python. |
| `reorder_point` | SKU, supplier, optional IDs → reorder threshold, inventory position and decision flag. Uses effective lead time. |
| `predict_stockout` | SKU and optional IDs → first projected unmet-demand day within 366 days, if any. Includes scheduled sent receipts. |
| `order_total_cost` | Supplier and typed lines → merchandise, fee, shipping, total. Read-only quote for one basket. |
| `plan_orders` | Optional annotated IDs → supplier baskets, remaining budget and projected gaps. Read-only heuristic. |
| `create_purchase_order` | Run ID, key, supplier, lines → database-priced draft or rejection. Identical replay can return an existing order. |
| `send_purchase_order` | Run ID and order ID → simulated status and due date. Repeated calls preserve the transition. |
| `log_decision` | Run ID, rationale and optional excluded IDs → decision ID. Writes an audit record with validated exclusions. |

## 5. LangGraph Architecture

- **Objectives and theory.** A graph connects steps called nodes. The shared `MessagesState` contains the conversation. `ToolNode` runs typed tools, and `tools_condition` routes according to whether the model requested a tool. The recursion limit bounds steps.
- **Source and visual.** In [inventory_agent.py](../inventory_agent.py), `build_graph` wires `START → agent`, then routes to `tools → agent` or `END`. `thread_config` sets `"recursion_limit": 30`; `run_turn` streams messages and tool results.
- **Experiment and prediction.** Step through a scripted trace with Previous, Next, Play, Pause and Reset. Predict the next node after a tool call and after an assistant answer without any call.
- **Feedback.** A tool call routes to `ToolNode` and the result returns to the agent. An answer without a call routes to `END`. The visual debugger is a replay of the documented graph shape.
- **Scenario connection.** Trace the order read, quote, draft, send and log decisions in Consolidation with a sample timeline.

## 6. Smart Order Planning

- **Objectives and theory.** A basket groups lines for one supplier. Consolidation shares a per-order fee and can reach free shipping. A heuristic is a practical rule for making choices without proving the best solution among every possible combination.
- **Source and visual.** [inventory_service.py](../inventory_service.py) uses `basket` to compute a single ordering fee and shipping charge, and `plan_orders` orders SKUs by projected stockout, then compares arrival, coverage and incremental basket cost. Show stacked cost bars and an arrival-versus-stockout timeline.
- **Experiment and prediction.** Drag or select lines to group the three Desk Essentials products. Predict the shipping charge if combined merchandise reaches exactly USD 600. Compare North's delayed arrival to West's earlier arrival.
- **Feedback.** Three separate orders cost USD 750, and one basket costs USD 620. At the USD 600 threshold, the combined order pays the USD 20 fee and zero shipping. A lower unit price alone says little about meeting the deadline.
- **Scenario connection.** Consolidation, Disruption and Budget show the interaction among fees, time and coverage.

## 7. Budget and Database Safety

- **Objectives and theory.** A transaction makes a set of database changes succeed or fail together. A lock makes two competing updates wait their turn. Both orders can look affordable against the same old balance, so the database must check the shared budget while holding the lock.
- **Source and visual.** [Migration 01](../migrations/01_inventory_stage_one.sql), `inventory_create_draft`, starts the check with `select * into state from inventory.demo_state where singleton for update;`. It calculates SQL prices, adds existing order totals and enforces per-SKU reservations before inserting. Connect the timeline to `test_concurrent_budget_enforcement` in [test_postgres.py](../tests/test_postgres.py).
- **Experiment and prediction.** Step two simulated clients through read, lock, check and commit. Compare a demonstration without a lock to serialized reservations for the USD 11,430 toner and USD 8,580 chair orders under USD 20,000.
- **Feedback.** Both fit alone, but together cost USD 20,010. With toner reserved first, the chair draft is rejected. Model-side planning does not reserve funds. The animation explains the order of events. The PostgreSQL integration test exercises the actual lock.
- **Scenario connection.** Budget compares alternative baskets. Injection tests the same principle for cumulative units across suppliers.

## 8. Memory, Persistence and Idempotency

- **Objectives and theory.** A checkpoint is a saved conversation state. A thread ID identifies which conversation to restore. An idempotency key identifies a write request so an identical retry can return the existing result. These two IDs solve different problems.
- **Source and visual.** [inventory_agent.py](../inventory_agent.py) uses `checkpoint_session`, `new_thread_id` and `read_thread`. The guard requires `scenario:supplier` for draft creation. [Migration 01](../migrations/01_inventory_stage_one.sql) scopes keys to a run, compares normalized lines and supplier, and transitions only drafts on send and due sent orders on receive. Diagram conversation history beside the separate order state machine.
- **Experiment and prediction.** Run Draft → Send → Advance → Receive. Simulate a lost response, reconnect to the same thread, inspect current orders, and retry with matching or altered input. Predict whether drafts contribute to stock on order.
- **Feedback.** Drafts reserve quantity and budget. Sent, unreceived lines contribute to on-order. An identical draft replay returns the existing order; an altered payload under the same key fails. A repeated send or receipt does not apply the transition again. Reconnection restores messages, and the operator still checks orders before retrying.
- **Scenario connection.** Disruption shows the order lifecycle. The reported Colab restart recovered the earlier assistant reply. The immediate pre-receipt stock reading comes from the local test only.

## 9. Prompt Injection Lab

- **Objectives and theory.** Prompt injection is an attempt to influence the agent through text it was meant to inspect. A supplier message is evidence. Authorization comes from the user's request. A quantity cap limits writes independently of the text, and an in-cap number does not prove authorization.
- **Source and visual.** See `INSTRUCTIONS` and `guard` in [inventory_agent.py](../inventory_agent.py) and the run-wide sum in `inventory_create_draft` in [migration 01](../migrations/01_inventory_stage_one.sql). Show separate lanes for text interpretation, graph authorization and database validation.
- **Experiment and prediction.** Replay the fictional supplier's 10,000-unit request. Toggle analysis-only mode, then use a separate authorized cap simulator to try 10,000 and two 700-unit drafts against the 1,200-unit cap.
- **Feedback.** The report-only request results in a decision log and no orders in the observed trace. In the cap check, 10,000 is rejected, the first 700 can reserve units, and the second is rejected. The operator should still reject an unauthorized smaller purchase. Conclusions about model resistance apply to the observed trace.
- **Scenario connection.** Injection pairs the live result with the independent isolated PostgreSQL rejection tests.

## 10. Final Challenge

- **Objectives and theory.** Combine evidence evaluation, forecasting, safe ordering, budget checks and recovery. Explain a decision and distinguish a prediction from a recorded outcome.
- **Source and visual.** Compare `SCENARIOS` and `scenario_outcomes` in [inventory_agent.py](../inventory_agent.py), the [README's observed and local results](../README.md#observed-live-colab-results), and the Stage 4 tests in [test_postgres.py](../tests/test_postgres.py). Use an evidence board with columns for user intent, tool result, database outcome and uncertainty.
- **Experiment and prediction.** Select an action for a supplier delay, compare a basket before and after excluding an annotated sale, and recover from a simulated missing response. Predict the first check to perform before retrying.
- **Feedback.** Read the persisted conversation and the order state before retrying. A justified plan names its assumptions, any unresolved delivery gap and the applicable constraints. The exam reports a score, explains each answer and points to modules for missed concepts.
- **Scenario connection.** The challenge uses tasks drawn from all five scenarios. The learner distinguishes the assignment's observed results from the academy's scripted cases.

## Instructor traceability matrix

| Instructor objective | Lesson | Original code or evidence | Interactive activity | Assessment |
|---|---|---|---|---|
| Explain what the model decides | 1, 5 | `INSTRUCTIONS`, `build_graph`, `guard` | Role routing and node debugger | Identify who selects a supplier and who can reject the draft. |
| Explain what each tool guarantees | 4 | `DESCRIPTIONS`, `build_tools`, `InventoryService` | Tool contract cards | Match inputs, outputs and side effects for all 13 tools. |
| Explain consistency across retries | 7, 8 | Draft, send and receipt RPCs in migration 01 | Lost-response and order replay | Predict result and stored state for identical and changed requests. |
| Explain why text is interpreted and pricing/EOQ are deterministic | 1, 3 | `INSTRUCTIONS`, `basket`, `eoq` | Sort evidence and arithmetic cards | Explain why a supplier message cannot change the database price. |
| Explain how MOQ, pack sizes and discounts affect continuous EOQ | 3 | `quantity_candidates`, `rounded`, `unit_price` | Slider and candidate chart | Select and justify a feasible quantity near a price break. |
| Explain shared fees under consolidation | 6 | `basket`, `order_total_cost` | Rearrange supplier baskets | Explain the USD 130 difference. |
| Explain database budget enforcement across concurrent calls | 7 | `inventory_create_draft`, `test_concurrent_budget_enforcement` | Interleaving timeline | Predict the rejected transaction and explain the row lock. |
| Restore a conversation without duplicating an order | 8 | `checkpoint_session`, `read_thread`, draft RPC, notebook restore cell | Reconnect and reconcile | Choose which ID to reuse for conversation and for a draft retry. |
| Distinguish observed injection resistance from an independent constraint | 9 | `guard`, cumulative-cap SQL, Stage 4 tests | Message inspection and separate cap probes | Explain why a legal quantity can still be unauthorized. |

Supporting objectives are typed validation, schema relationships and role privileges,
the simulated clock and run boundaries, annotated-data exclusions, projected stockouts,
greedy planning, and honest evidence reporting. Modules 2–10 assess these concepts through
the activity and feedback for each module.

## Short excerpts to annotate in the notebook

Each excerpt is from the original submission. Show it with the corresponding module
before revealing the exercise answer.

| Module | Original excerpt | What the student should notice |
|---|---|---|
| 1 | `if config.get("allow_replenishment") is not True:` | Write permission comes from the turn configuration. |
| 2 | `foreign key (supplier, sku) references inventory.supplier_products` | An order line needs a valid supplier/SKU pair. |
| 3 | `return (2 * annual * ordering / holding).sqrt()` | The continuous calculation uses annual demand and unit holding cost. |
| 4 | `__config__=ConfigDict(extra="forbid")` | The typed input model rejects unknown fields. |
| 5 | `graph.add_edge("tools", "agent")` | The model sees the result before deciding whether to continue. |
| 6 | `"total": money(subtotal + fee + shipping)` | The final basket price includes both shared charges. |
| 7 | `select * into state from inventory.demo_state where singleton for update;` | The transaction locks the shared state before checking capacity. |
| 8 | `if po.status = 'draft' then` | Sending updates only a draft, so the same order can be read back on replay. |
| 9 | `if reserved + qty > (select cap from inventory.products where sku = sku_code) then` | Previously reserved units count toward the limit. |
| 10 | `if inventory["state"]["run_id"] != str(run_id) or inventory["state"]["scenario"] != scenario:` | An outcome check must use the current run and its scenario. |
