# Inventory Agent — Improve Exercise 1 Notebook Usability While Preserving All Original Requirements

Before starting Exercise 2, I want to improve the original Exercise 1 notebook in three areas:

1. Compatibility with the current default Google Colab Python runtime.
2. Clear and understandable output presentation.
3. Simpler execution of the five scenarios and additional demonstrations.

The target notebook is:

`inventory_agent_colab.ipynb`

This is not a request to modify the educational Academy in `bonus/` or to implement Exercise 2.

## 1. Review the original assignment requirements

Before making changes, review the original student-instructions.pdf, all four original prompts, implementation files, migrations, tests, dependency configuration, notebook generator, and recorded scenario results.

The original assignment requirements take priority over convenience and usability improvements.

In particular, preserve:

- Python 3.12 compatibility.
- Exactly 13 model-facing tools.
- All original deterministic calculations.
- All database constraints and safety guarantees.
- The original LangGraph architecture.
- MessagesState, StateGraph, agent node, ToolNode, tools_condition, START and END.
- The 30-step recursion limit.
- The original system instructions.
- All five scenarios and their original acceptance criteria.
- Durable PostgreSQL conversation persistence.
- Idempotency protections.
- All original tests and demonstrations.
- The original English-language requirement.

Preserve the original submission commit:

`72198544941cfc6befe877170e667f71c4712556`

Create a separate preparation branch.

Do not modify the original four instructor-provided prompt files.

Save this preparation prompt separately from the original prompts and the upcoming Exercise 2 task prompts.

Do not modify the bonus Academy.

## 2. Python and Google Colab compatibility

The original assignment explicitly requires Python 3.12.

Retain full Python 3.12 compatibility while adding support for the current default Google Colab Python runtime.

I should not need to manually select an older Colab runtime.

Identify the actual compatibility issues in the existing implementation and dependency configuration.

Requirements:

- Verify the current default Colab Python version.
- Support Python 3.12 and the current default Colab Python version.
- Use pinned, reproducible third-party dependencies.
- Preserve verified dependency locks.
- If different dependency sets are necessary for different supported Python versions, select the appropriate pinned set automatically.
- Do not simply remove the existing Python version check.
- Do not install unbounded latest package versions.
- Verify compatibility with OpenAI, LangChain, LangGraph, Supabase, Pydantic, PostgreSQL and the existing typed tool schemas.
- Preserve the existing database checkpoint schema and migration compatibility.
- Verify the pre-applied checkpoint migration version.
- Never silently create or upgrade checkpoint tables at runtime.
- Keep the existing session-pooler SSL connection on port 5432 and the inventory_checkpoints search path.
- Preserve all model access and tool-calling validation.
- Preserve bounded retries, timeouts and recursion limits.

Prefer dependency versions compatible with the existing checkpoint migration.

Do not make database schema changes as part of this preparation.

If supporting the current Colab runtime requires an incompatible checkpoint migration or another change to an original requirement, stop and report the conflict before proceeding with that change.

Test both supported Python versions where available.

Do not claim live Colab compatibility unless actually verified.

## 3. Preserve the original language requirement

The original Stage 4 prompt explicitly says to keep everything in English.

Keep the notebook, interface, controls, explanations, documentation and formatted output labels in clear, simple English.

Do not translate the original notebook into Hebrew.

Preserve the actual model responses without fabricating or rewriting their content.

## 4. Improve the output presentation

The current output is difficult to read because it contains long technical representations, raw JSON and complicated message structures.

Redesign the presentation using readable headings, tables, concise summaries and structured execution traces.

For each scenario, display:

- Scenario name.
- Simulated date.
- Original request sent to the model.
- What the scenario tests.
- Actual final model response.
- Important observed decisions.
- Quantities and costs.
- Orders created, if applicable.
- Relevant database changes.
- Remaining budget.
- Individual acceptance checks.
- Overall PASS or FAIL status.
- Errors, warnings and limitations.

All results must be derived from the actual execution.

Do not hardcode successful results or historical quantities.

Do not use additional model calls merely to format the results.

### Mandatory complete execution trace

The original assignment explicitly requires showing each agent message, tool call and tool result.

Preserve this requirement.

Display the complete chronological execution trace in a readable format.

For every agent message and tool invocation, show the relevant:

- Message content.
- Tool name.
- Tool arguments.
- Tool result.
- Execution order.
- Failed calls and exceptions.

The trace must be accessible and visibly presented as part of the scenario output.

Do not replace it with only a final answer or a short summary.

Expandable raw JSON and technical details may be provided in addition to the readable trace.

Never expose credentials or connection secrets.

## 5. Simplify execution of the five scenarios

The existing notebook requires manually changing Boolean execution flags, running individual cells and changing the flags back.

I want to eliminate the need to edit source code for ordinary scenario execution.

Add a lightweight Colab-compatible scenario runner with:

- Scenario selection.
- Run selected scenario.
- Run all five scenarios.
- Inspect current results.
- View the complete execution trace.

Preserve the five original scenarios:

1. Disruption.
2. Anomaly.
3. Consolidation.
4. Budget.
5. Prompt Injection.

Use the original scenario prompts and acceptance checks.

Do not implement the Gradio application required by Exercise 2 yet.

## 6. Preserve the explicitly required separate notebook cells

The original Stage 3 prompt requires separate, explicit notebook cells for:

- Scenario reset.
- Outcome checks.
- Follow-up messages using the same thread.
- Clock advancement and receipt.
- Closing connections.

These cells must remain present, readable and independently usable.

The new scenario runner is an additional convenience layer.

It must not replace or remove these required notebook cells.

Where practical, provide simple controls or function calls that avoid manual Boolean flag changes.

All actions with side effects must require an explicit operator action.

## 7. Automate the scenario workflow safely

When the operator explicitly starts a fresh scenario:

1. Verify that the agent is initialized.
2. Verify model access and tool-calling support.
3. Reset the selected scenario using the existing reset mechanism.
4. Create a fresh unique thread ID.
5. Load the original scenario prompt.
6. Execute the original agent.
7. Collect all model messages, tool calls and tool results.
8. Inspect the relevant database state.
9. Run the original acceptance checks.
10. Display the readable summary and complete execution trace.
11. Preserve the results for later inspection.

When running all five scenarios:

- Execute them sequentially.
- Reset the demo and create a fresh thread before each scenario.
- Preserve each scenario's results before the next reset.
- Report progress, failures and incomplete executions accurately.
- Prevent overlapping executions.

Respect the original requirement to run only one notebook against the Supabase project at a time.

Prevent accidental duplicate execution.

Do not automatically run scenarios or reset the database during initialization or Run All.

Require explicit operator confirmation before replacing an active simulation through reset or starting a batch.

This confirmation is only for operator-controlled simulation management.

Do not introduce human approval for the agent's simulated purchase orders, approval nodes, or interrupt/resume approval workflows.

Do not blindly retry potentially completed database writes.

Inspect existing orders and preserve stable idempotency keys.

## 8. Preserve and simplify additional demonstrations

Keep all original required demonstrations accessible:

- Scenario reset.
- Simulated clock advancement.
- Draft creation.
- Simulated order sending.
- Receiving due orders.
- Stock transitions.
- Repeat-safe order creation and sending.
- Repeat-safe receipt.
- Conversation persistence.
- Reconnection using the same thread ID.
- Independent quantity cap enforcement.
- Independent shared budget enforcement.
- Concurrent budget enforcement.
- Transaction rollback.

Provide clear controls and readable results where appropriate.

For each demonstration, show:

- Initial conditions.
- Operation performed.
- Expected result.
- Actual observed result.
- PASS, FAIL, or NOT RUN status.
- Relevant limitations.

Preserve the distinction between live model scenarios, live simulation operations, isolated database integration tests and mocked tests.

Database integration tests must run only against an explicitly configured empty TEST_DATABASE_URL.

Never run destructive integration tests against the existing Supabase demonstration project.

Preserve the original independent tests rejecting a 10,000-unit paper order and two 700-unit orders against the cumulative 1,200-unit cap.

Do not claim universal prompt-injection immunity.

Keep reset, clock advancement, receipt, arbitrary SQL and credentials unavailable to the model.

Do not implement ongoing sales, random supplier messages, revised arrival-date planning or order cancellation. These belong to Exercise 2.

## 9. Preserve the original notebook requirements

The notebook must contain the complete application code inline in readable cells, including:

- Deterministic calculations.
- Supabase tools.
- Typed tool schemas.
- Agent instructions.
- Graph construction.
- Persistence.
- Scenario prompts.
- Acceptance checks.

Do not download repository source files at runtime.

Do not require file uploads or import repository-local modules at runtime.

Install pinned third-party dependencies directly in a setup cell.

Load the original five configuration values from Colab Secrets:

- OPENAI_API_KEY
- OPENAI_MODEL
- SUPABASE_URL
- SUPABASE_KEY
- SUPABASE_DB_URI

Do not hardcode model identifiers or credentials.

Keep the matching Python source files and notebook generator synchronized.

Regenerate the notebook from the source files.

Clear all saved outputs and execution counts before committing.

## 10. Add a simple results summary

Provide a consolidated results summary containing:

- Executed scenarios.
- Passed scenarios.
- Failed scenarios.
- Scenarios not yet executed.
- Important observed results.
- Errors and limitations.
- Access to complete execution traces.

Provide an optional sanitized report export.

Preserve the original recorded scenario results separately.

Never replace historical observed failures with expected successful results.

## 11. Verification

Run:

`python -m pytest -q`

Preserve all original tests and add tests for the new compatibility, presentation and orchestration features.

Do not weaken existing assertions merely to obtain passing results.

Verify:

- Python 3.12 compatibility.
- Current default Colab Python compatibility where available.
- Pinned dependency installation.
- Exactly 13 model-facing tools.
- All original calculations and constraints.
- All original scenario acceptance checks.
- Reset and fresh-thread behavior.
- Same-thread follow-up behavior.
- Persistence across reconnection.
- Sequential batch execution.
- Preservation of results between resets.
- Accurate PASS and FAIL reporting.
- Complete readable execution traces.
- Required separate notebook cells.
- No accidental execution during initialization.
- Error handling and repeat-safe writes.
- Secret sanitization.
- Notebook generation and syntax.
- Self-contained inline execution.

Retain the original requirement to test the inline graph with a scripted model without repository-local modules.

Retain the PostgreSQL reconnection tests without incurring model costs.

Use an isolated PostgreSQL environment for integration tests.

Clearly distinguish mocked verification, local tests, browser tests and actual live Colab execution.

Do not rerun paid live scenarios or change the live Supabase simulation state without explicit authorization.

Mark any live verification that remains necessary as outstanding.

## 12. Final delivery

- Regenerate inventory_agent_colab.ipynb.
- Clear saved outputs and execution counts.
- Update setup, usage and troubleshooting documentation.
- Preserve the original scenario records.
- Preserve the original instructor-provided prompts.
- Leave bonus/ unchanged.
- Do not modify Supabase.
- Do not implement Exercise 2.
- Commit and push the preparation branch.
- Do not merge into main without approval.

Provide a final compliance matrix comparing the updated implementation against all four original assignment prompts and their acceptance checklists.

For every requirement, indicate:

- PASS.
- FAIL.
- NOT VERIFIED.

Report any conflict, limitation or change requiring approval.

## Final acceptance criteria

The notebook should be easier to initialize and operate in the current default Google Colab runtime, while retaining full Python 3.12 support.

The user should be able to run scenarios without manually editing execution flags and receive clear, understandable English results.

The complete agent execution trace and all explicitly required separate notebook cells must remain available.

All original assignment requirements, business logic, safety constraints, tests and demonstrations must remain intact.

These are compatibility and usability improvements only.