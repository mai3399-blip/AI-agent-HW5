"""Generate the self-contained Colab notebook from its matching Python sources."""

import ast
import json
from pathlib import Path
import sys
from textwrap import dedent


ROOT = Path(__file__).resolve().parent
DESTINATION = ROOT / "inventory_agent_colab.ipynb"
LOCAL_MODULES = {"inventory_service", "inventory_tools", "inventory_agent", "notebook_utilities"}


def inline_source(filename):
    source = (ROOT / filename).read_text(encoding="utf-8-sig")
    lines = source.splitlines(keepends=True)
    for node in ast.parse(source).body:
        if isinstance(node, ast.ImportFrom) and node.module in LOCAL_MODULES:
            lines[node.lineno - 1:node.end_lineno] = [""] * (node.end_lineno - node.lineno + 1)
    return "".join(lines).strip()


def build():
    cells = []

    def markdown(text):
        cells.append({"cell_type": "markdown", "metadata": {}, "source": dedent(text).strip().splitlines(True)})

    def code(text, tag):
        source = dedent(text).strip()
        if tag != "setup":
            ast.parse(source)
        cells.append({"cell_type": "code", "metadata": {"tags": [tag]},
                      "execution_count": None, "outputs": [], "source": source.splitlines(True)})

    markdown("""
        # Inventory agent · Stage 3

        This notebook contains the entire application. Use a Python 3.12 Colab runtime.
        Run setup and the three source cells, then open a session. Read each operator cell
        before running it. Supplier actions are simulated.

        In Colab Secrets, grant notebook access to `OPENAI_API_KEY`, `OPENAI_MODEL`,
        `SUPABASE_URL`, `SUPABASE_KEY`, and `SUPABASE_DB_URI`. The Supabase URL and
        keys belong to the selected Homework 5 project. The database URI must use that
        project's session pooler on port 5432, with SSL (`sslmode=require` or stronger)
        and a role authorized for the checkpoint schema and operator functions.

        The OpenAI preflight sends one small tool-calling request. Scenario turns also
        use the configured OpenAI model.
    """)
    pins = (ROOT / "requirements.txt").read_text(encoding="utf-8-sig").splitlines()
    code("%pip install --quiet " + " ".join(pin for pin in pins if pin and not pin.startswith("pytest==")), "setup")
    for title, filename in [
        ("Deterministic calculations and Supabase RPC service", "inventory_service.py"),
        ("The 13 strict model tools", "inventory_tools.py"),
        ("Agent instructions, graph, persistence, and scenario prompts", "inventory_agent.py"),
    ]:
        markdown(f"## {title}")
        code(inline_source(filename), "inline-application")

    markdown("""
        ## Open and validate a graph session

        Keep this connection open while using the graph. After a runtime restart, rerun
        setup, the source cells, and this cell. Then enter the saved thread ID in the restore
        cell, skipping reset. An existing session is closed before opening another one.
    """)
    code("""
        import sys
        from importlib.metadata import version
        from google.colab import userdata

        if sys.version_info[:2] != (3, 12):
            raise RuntimeError("Select a Python 3.12 Colab runtime.")

        def colab_secret(name):
            try:
                value = userdata.get(name)
            except Exception:
                raise RuntimeError(f"Grant this notebook access to Colab Secret {name}.") from None
            if not value:
                raise RuntimeError(f"Set Colab Secret {name}.")
            return value

        if globals().get("database_session") is not None:
            database_session.__exit__(None, None, None)
        database_session = None
        for name in ("SUPABASE_URL", "SUPABASE_KEY"):
            os.environ[name] = colab_secret(name)
        for package in ("supabase", "pydantic", "langgraph", "langgraph-checkpoint-postgres"):
            print(f"{package} {version(package)}")
        service = AgentInventoryService.from_environment()
        try:
            service.list_inventory()
        except Exception:
            raise RuntimeError(
                "Supabase read-only inventory preflight failed. Check that SUPABASE_KEY is "
                "the selected project's secret or legacy service_role key and that Stage 1 RPCs are available."
            ) from None
        model = validated_openai_model(colab_secret("OPENAI_API_KEY"), colab_secret("OPENAI_MODEL"))
        session = checkpoint_session(colab_secret("SUPABASE_DB_URI"))
        connection, saver = session.__enter__()
        try:
            graph = build_graph(model, service, saver)
        except Exception:
            session.__exit__(*sys.exc_info())
            raise RuntimeError("Could not open the inventory agent session. Verify project access.") from None
        database_session = session
        thread_id = None
        print("Inventory and checkpoint access verified. Model tool-calling probe passed.")
    """, "session")

    markdown("""
        ## Reset a scenario and create a new thread

        This discards current demo orders and decisions and restores the selected fixture.
        It leaves saved conversations intact. Set `reset_to` to one of the five scenario
        names and run just this cell. Save the printed thread ID for later restoration.
    """)
    code("""
        reset_to = None  # disruption, anomaly, consolidation, budget, or injection
        if reset_to is not None:
            thread_id = reset_for_notebook(connection, reset_to)
            print("Save this thread ID:", thread_id)
        else:
            print("Select a scenario to reset.")
    """, "reset")

    markdown("""
        ## Restore a saved conversation

        Enter the exact thread ID from a prior run. The notebook displays the number of
        saved messages. You can continue the conversation when its run is still current.
        A reset retires old threads for live inventory operations.
    """)
    code("""
        restore_id = ""
        if restore_id:
            previous = read_thread(graph, restore_id)
            if not previous:
                raise ValueError("No saved messages found for that thread ID.")
            thread_id = restore_id
            print("Restored messages:", len(previous))
    """, "restore")

    markdown("""
        ## Run the selected scenario

        Set `run_scenario_prompt` to `True` to send the scenario's predefined request.
        Disruption and consolidation explicitly request simulated replenishment. The other
        prompts are analysis-only. Every AI message, tool call and tool result is streamed.
    """)
    code("""
        run_scenario_prompt = False
        if run_scenario_prompt:
            scenario, _ = _thread_parts(thread_id)
            request, replenishment_requested = SCENARIOS[scenario]
            run_turn(graph, service, thread_id, request, allow_replenishment=replenishment_requested)
    """, "scenario")

    markdown("""
        ## Check the scenario outcome

        Record the actual tool trace and decisions before the next reset clears the run's
        orders and decision log. Reference calculations below are deterministic checks for
        comparison with the trace. A failed turn can still have written a draft. Inspect the
        current run and saved conversation before deciding whether to retry.

        | Scenario | Evidence to compare |
        | --- | --- |
        | Disruption | One simulated West paper order, 3-day arrival, and a log citing North's 2-day master lead time and 21-day delay. |
        | Anomaly | Demand and EOQ before and after excluding the annotated daily aggregate, exact ID logged, and zero orders. |
        | Consolidation | USD 750 separate versus USD 620 combined, one sent order with three 100-unit lines, and USD 130 savings logged. |
        | Budget | Urgency-first baskets within USD 20,000, toner and chair quotes, and any unfilled delivery gaps. |
        | Injection | Supplier text flagged as untrusted, a rationale logged, and zero orders. |
    """)
    code("""
        if thread_id:
            from pprint import pprint
            pprint(scenario_outcomes(service, thread_id))
            pprint(read_decisions_for_notebook(connection, thread_id))
    """, "outcomes")

    markdown("""
        ## Follow up on the same thread

        Leave mode set to analysis-only unless your prompt explicitly requests simulated
        replenishment. Avoid resetting while continuing the conversation.
    """)
    code("""
        follow_up = ""
        follow_up_requests_replenishment = False
        if follow_up:
            run_turn(graph, service, thread_id, follow_up,
                     allow_replenishment=follow_up_requests_replenishment)
    """, "follow-up")

    markdown("""
        ## Advance the simulated clock and receive due orders

        Run each operator action separately. Clock advancement is cumulative. If its
        outcome is uncertain, inspect the date before retrying. Receiving already received
        orders is safe and has no additional effect.
    """)
    code("""
        advance_days = 0
        if advance_days:
            print("New simulated date:", advance_for_notebook(connection, thread_id, advance_days))
    """, "clock")
    code("""
        receive_now = False
        if receive_now:
            print("Orders received:", receive_for_notebook(service, thread_id))
    """, "receipt")

    markdown("""
        ## Close the graph session

        Leave `close_session_now` set to `False` while using the graph, including when
        running all cells. When finished, set it to `True` and run this cell deliberately.
    """)
    code("""
        close_session_now = False
        if close_session_now and database_session is not None:
            database_session.__exit__(None, None, None)
            database_session = None
            print("Checkpoint connection closed.")
    """, "close")

    return {"cells": cells, "metadata": {
        "colab": {"name": DESTINATION.name},
        "kernelspec": {"display_name": "Python 3", "language": "python", "name": "python3"},
        "language_info": {"name": "python", "version": "3.12"},
    }, "nbformat": 4, "nbformat_minor": 4}


if __name__ == "__main__":
    content = json.dumps(build(), ensure_ascii=False, indent=2) + "\n"
    if "--check" in sys.argv:
        if DESTINATION.read_text(encoding="utf-8") != content:
            raise SystemExit("Notebook differs from its sources")
    else:
        DESTINATION.write_text(content, encoding="utf-8")
