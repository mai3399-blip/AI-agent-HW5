"""Structured Responses API and inventory report fixtures without live calls."""

from copy import deepcopy
import json
from pathlib import Path
from types import SimpleNamespace
from uuid import UUID

from langchain_core.messages import AIMessage, ToolMessage
import pytest

from inventory_agent import new_thread_id, run_turn
from notebook_runner import SCENARIO_LABELS, ScenarioRunner, presentation_event, scenario_html


OPAQUE = "opaque-reasoning-payload" * 300
REQUEST = "Use the available evidence."


def response_fixture():
    return [
        {"type": "reasoning", "id": "provider-reasoning-id", "summary": [{"type": "summary_text",
         "text": "private analysis"}], "encrypted_content": OPAQUE},
        {"type": "text", "text": "### Recommendation\n\n**Proceed** with the evidence.\n\n- First finding\n- Second finding",
         "annotations": [{"id": "provider-annotation-id", "encrypted_content": OPAQUE}]},
        {"type": "output_text", "text": "| Measure | Result |\n| --- | --- |\n| Test | Confirmed |"},
    ]


def evidence_trace():
    calls = [
        {"name": "get_supplier_options", "args": {"sku": "invalid"}, "id": "call-1"},
        {"name": "get_sales_history", "args": {"sku": "PEN-BLU"}, "id": "call-2"},
    ]
    initial = AIMessage(
        content=[{"type": "reasoning", "encrypted_content": OPAQUE},
                 *[{"type": "function_call", "name": call["name"], "call_id": call["id"],
                    "arguments": json.dumps(call["args"])} for call in calls]],
        tool_calls=calls,
    )
    rows = [{"day": f"2026-{1 + index // 25:02}-{1 + index % 25:02}", "units": index, "sku": "PEN-BLU",
             "nested": {"encrypted_content": OPAQUE} if index == 179 else {}}
            for index in range(180)]
    retry = AIMessage(content="Retrying with the correct SKU.", tool_calls=[
        {"name": "get_supplier_options", "args": {"sku": "paper"}, "id": "call-3"}])
    messages = [
        ("agent", [initial]),
        ("tools", [ToolMessage(name="get_supplier_options", tool_call_id="call-1", status="error",
                               content='{"message":"Unknown product","detail":{"encrypted_content":"private-result"}}'),
                   ToolMessage(name="get_sales_history", tool_call_id="call-2",
                               content=json.dumps(rows))]),
        ("agent", [retry]),
        ("tools", [ToolMessage(name="get_supplier_options", tool_call_id="call-3",
                               content='[{"supplier":"west","effective_lead_days":3}]')]),
        ("agent", [AIMessage(content=response_fixture())]),
    ]
    before = [message.model_dump() for _, batch in messages for message in batch]
    run_id = UUID(int=46)
    graph = SimpleNamespace(checkpointer=None, stream=lambda *args, **kwargs: (
        {node: {"messages": batch}} for node, batch in messages))
    service = SimpleNamespace(list_inventory=lambda: {"state": {"scenario": "disruption", "run_id": str(run_id)}})
    trace = []
    assert run_turn(graph, service, new_thread_id("disruption", run_id), REQUEST,
                    on_event=lambda event: trace.append(presentation_event(event)))
    assert before == [message.model_dump() for _, batch in messages for message in batch]
    return trace


def fixture_record(scenario):
    trace = evidence_trace()
    orders = []
    if scenario in {"disruption", "consolidation"}:
        orders = [{"supplier": "west" if scenario == "disruption" else "desk", "status": "sent",
                   "total": "1008.00" if scenario == "disruption" else "620.00",
                   "sent_on": "2026-03-01", "due_on": "2026-03-04",
                   "lines": [{"sku": "paper", "units": 180}]}]
    if scenario in {"disruption", "budget"}:
        trace.insert(-1, {"kind": "Tool result", "name": "plan_orders", "status": "success",
                          "content": {"total": "42.00", "outcomes": [{"delivery_gap": None}]}})
    if scenario == "anomaly":
        trace.insert(-1, {"kind": "Tool result", "name": "estimate_demand", "status": "success",
                          "content": {"daily": "11.9"}})
    return {"scenario": scenario, "completed": True, "status": "NOT VERIFIED", "request": REQUEST,
            "trace": trace, "checks": {"observed_state": True}, "review": {"Review rationale": None},
            "reference": {"reference_usd": {"savings": "130.00"}} if scenario == "consolidation" else {},
            "errors": [], "after": {"date": "2026-03-01", "orders": orders, "remaining_budget": "18992.00",
                                    "stock": [{"sku": "paper", "on_hand": 160}],
                                    "decisions": {"decisions": [{"rationale": "Fixture rationale"}]}}}


@pytest.mark.parametrize(("scenario", "expected"), [
    ("disruption", "Expected delivery"), ("anomaly", "Demand calculations"),
    ("consolidation", "Reference savings"), ("budget", "Tool plan total"), ("injection", "No"),
])
def test_record_layout_and_safe_evidence(scenario, expected):
    record = fixture_record(scenario)
    baseline = deepcopy(record)
    rendered = scenario_html(record)
    assert record == baseline
    for text in (expected, SCENARIO_LABELS[scenario][0], "Qualitative checks pending", "NOT VERIFIED",
                 "<strong>Proceed</strong>", "180 records", "Unknown product", "View complete trace",
                 "The same tool later succeeded", "Second finding"):
        assert text in rendered
    assert rendered.count("Tool call get_supplier_options") == 2
    assert rendered.count("Tool call get_sales_history") == 1
    assert "encrypted_content" not in rendered and "provider-annotation-id" not in rendered and OPAQUE not in rendered


def test_export_filters_agent_blocks_and_preserves_tool_data():
    runner = ScenarioRunner(None, None, None)
    record = fixture_record("disruption")
    record["trace"][-1]["content"] = response_fixture()
    source = deepcopy(record)
    runner.history["disruption"].append(record)
    export = runner.report()
    assert record == source
    assert OPAQUE not in json.dumps(export) and "encrypted_content" not in json.dumps(export)
    exported = export["runs"]["disruption"][0]["trace"]
    assert "**Proceed**" in exported[-1]["content"]
    sales = next(event for event in exported if event["kind"] == "Tool result" and event["name"] == "get_sales_history")
    assert len(json.loads(sales["content"])) == 180


if __name__ == "__main__":
    import sys

    Path(sys.argv[1]).write_text("<meta charset='utf-8'>" + "".join(
        scenario_html(fixture_record(key)) for key in SCENARIO_LABELS), encoding="utf-8")
