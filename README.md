# Inventory agent · Stage 1

The exercise uses the Supabase project `inventory-agent-hw5` (`fqztfufxfwsacmkthjsq`). Applied versions are listed in [migrations/README.md](migrations/README.md).

The active scenario starts on March 1, 2026, with a March 15 deadline and a shared USD 20,000 budget. Each reset issues a new run UUID.

| Scenario | Active SKUs |
|---|---|
| Disruption | paper |
| Anomaly | PEN-BLU |
| Consolidation | PEN-BLU, notebooks, markers |
| Budget | All 12 SKUs |
| Injection | paper |

## Database interface

- `inventory_snapshot()` reads active products, stock, reserved quantities, supplier offers, sales history, and the selected supplier message. Supplier messages are untrusted exercise data.
- `inventory_list_orders(run_id)` reads current-run orders and lines.
- `inventory_create_draft` takes a run UUID, idempotency key, supplier, and SKU/unit pairs. The database calculates prices and reserves budget and cumulative units under a row lock. Drafts reserve capacity. Only sent, unreceived lines contribute to on-order stock.
- `inventory_send_order` simulates sending and sets the due date. `inventory_receive_due` receives eligible orders once. `inventory_record_decision` records rationale and structured details for the current run.
- Sales records expose a stable `record_id` made from SKU and date. For an anomaly exclusion, log the ID and reason under the current run UUID. The February 14 record for `PEN-BLU` records 910 total boxes including 900 extra boxes.

## Operator and checkpoint connections

The notebook operator should invoke the fixed, parameterized calls `inventory.reset_demo(scenario)` and `inventory.advance_clock(run_id, days)` using an authorized database connection loaded from the runtime environment. Keep those controls outside the model tool registry. Reset restores inventory fixtures and clears orders and decisions. It leaves checkpoint rows intact.

Configure the pinned PostgresSaver's direct database connection with a role authorized for `inventory_checkpoints` and set that schema first in the connection search path. The frozen migration installs upstream schema versions 0–9. Use the run UUID as part of conversation thread IDs to separate reset runs. Keep database connection strings and API keys in the runtime environment.

## Verification

Run the rollback-only [order checks](sanity_orders.sql) and [checkpoint and scenario checks](sanity_checkpoints.sql) from an authorized SQL session. The latter tests the storage layout through SQL.

## Stage 2 · Python tools

Use Python 3.12. From this directory, install the pinned dependencies with `python -m pip install -r requirements.txt`. Configure `SUPABASE_URL` and `SUPABASE_KEY` in the environment or in Colab Secrets. The key must be authorized to call the exercise's service-role RPCs.

```python
from inventory_service import InventoryService
from inventory_tools import build_tools

service = InventoryService.from_environment()
tools = build_tools(service)
inventory = service.list_inventory()
```

Run notebook-only controls through `notebook_utilities`. Reset and clock advancement use the separate `SUPABASE_OPERATOR_DATABASE_URL` secret for the selected project. Receipt processing uses the existing receipt RPC. The tool registry excludes all three controls.

Demand counts the previous 90 calendar days, excluding the simulated current day. Missing or zero-sales days contribute zero. Excluding an annotated record removes the entire day's SKU aggregate, including ordinary sales, while keeping the denominator at 90. The estimate returns the excluded IDs, which can also be persisted through `log_decision`.

Stockout prediction applies sent-order receipts at the start of their due date. An overdue sent order is treated as available for receipt at the start of the current simulated day. Drafts reserve capacity but supply no stock. A projected stockout means the first day on which available units cannot meet the day's demand.

The planner prioritizes the earliest projected stockouts through the deadline and groups selected lines by supplier. It uses the effective lead time supplied by the scenario snapshot, searches feasible pack sizes, and reports any remaining delivery gap. It is a greedy heuristic. A proposed basket may become stale, so SQL recalculates prices and enforces current budget and cap reservations when the draft is created.

### Stage 2 tests

Run `python -m pytest -q`. PostgreSQL integration tests require an explicitly configured `TEST_DATABASE_URL` pointing to an empty, disposable standalone database and a test role that can create schemas and bootstrap the three Supabase-style roles. The fixture applies both exercise migrations and then removes its objects. The concurrency test observes a second connection waiting on the scenario lock before checking the shared budget after the first transaction commits. The integration suite skips when the variable is absent. Never use the hosted course or homework project as the test target.

## Stage 3 · Colab notebook

Open `inventory_agent_colab.ipynb` in Colab with Python 3.12. The notebook installs pinned
third-party packages and runs entirely from its inline cells. Configure the five Colab
Secrets listed in the notebook, including the selected project's SSL session-pooler URI
on port 5432. The preflight makes a small OpenAI tool-calling request before scenario runs.

Save the thread ID printed by a scenario reset. After a restart, open a new notebook
connection, skip reset, and restore that exact ID. Old conversations remain readable
after a reset. Inventory turns require a thread for the current run. Close the notebook
connection with the last cell when finished.

Regenerate from the matching Python sources with `python build_notebook.py`. Check
synchronization with `python build_notebook.py --check`. The scripted notebook test runs
inline cells in a separate Python interpreter with repository-local imports disabled.
The PostgreSQL test repeats the scripted interaction after closing and opening the
checkpoint connection. Both tests use a scripted model.
