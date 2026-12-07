"""Opt-in integration tests against a disposable, explicitly selected PostgreSQL database."""

from concurrent.futures import ThreadPoolExecutor
from decimal import Decimal
import os
from pathlib import Path
from threading import Event
from time import monotonic, sleep
from types import SimpleNamespace

import psycopg
from psycopg import sql
from psycopg.conninfo import conninfo_to_dict
from psycopg.types.json import Jsonb
import pytest

from inventory_agent import AgentInventoryService, new_thread_id, scenario_outcomes
from inventory_service import OrderLine, SalesRecordID
from notebook_runner import ScenarioRunner


MIGRATIONS = Path(__file__).resolve().parents[1] / "migrations"
ROLES = ("anon", "authenticated", "service_role")


def test_operator_runner_lock_releases_and_blocks_a_second_session(database):
    from psycopg.rows import dict_row

    with connect(database, autocommit=True, row_factory=dict_row) as first, \
            connect(database, autocommit=True, row_factory=dict_row) as second:
        one = ScenarioRunner(object(), None, first)
        two = ScenarioRunner(object(), None, second)
        with one.operation(write=True):
            with pytest.raises(RuntimeError, match="Another runner"):
                with two.operation(write=True):
                    pytest.fail("Second runner entered while the first held the project lock")
        with two.operation(write=True):
            pass


def connect(dsn, **options):
    try:
        return psycopg.connect(dsn, **options)
    except psycopg.Error:
        pytest.fail("Could not connect to TEST_DATABASE_URL", pytrace=False)


@pytest.fixture(scope="module")
def database():
    dsn = os.environ.get("TEST_DATABASE_URL")
    if not dsn:
        pytest.skip("Set TEST_DATABASE_URL to an empty disposable PostgreSQL database")
    try:
        info = conninfo_to_dict(dsn)
    except psycopg.ProgrammingError:
        pytest.fail("Invalid TEST_DATABASE_URL", pytrace=False)
    # The application project must never be a test target, even if credentials are supplied.
    if (not info.get("dbname") or not info.get("host")
            or any(key in info for key in ("hostaddr", "service"))
            or "supabase" in info["host"].lower()
            or "fqztfufxfwsacmkthjsq" in dsn.lower()):
        pytest.fail("TEST_DATABASE_URL must target an explicit standalone test database", pytrace=False)

    with connect(dsn, autocommit=True) as admin:
        created_roles = []
        with admin.transaction():
            occupied = admin.execute("""
                select exists(select from pg_namespace
                    where nspname <> 'public' and nspname <> 'information_schema'
                      and left(nspname, 3) <> 'pg_')
                  or exists(select from pg_class where relnamespace = 'public'::regnamespace)
                  or exists(select from pg_proc where pronamespace = 'public'::regnamespace)
                  or exists(select from pg_type where typnamespace = 'public'::regnamespace)
                  or exists(select from pg_extension where extname <> 'plpgsql')
            """).fetchone()[0]
            if occupied:
                pytest.fail("TEST_DATABASE_URL is not empty", pytrace=False)
            for name in ROLES:
                if not admin.execute("select 1 from pg_roles where rolname=%s", (name,)).fetchone():
                    attributes = sql.SQL(" bypassrls") if name == "service_role" else sql.SQL("")
                    admin.execute(sql.SQL("create role {}").format(sql.Identifier(name)) + attributes)
                    created_roles.append(name)
            if not admin.execute("select rolbypassrls from pg_roles where rolname='service_role'").fetchone()[0]:
                pytest.fail("The existing test service_role must have BYPASSRLS", pytrace=False)
            for migration in sorted(MIGRATIONS.glob("*.sql")):
                admin.execute(migration.read_text(encoding="utf-8-sig"))
        try:
            yield dsn
        finally:
            with admin.transaction():
                admin.execute("""
                    drop function public.inventory_create_draft(uuid,text,text,jsonb),
                      public.inventory_send_order(uuid,uuid), public.inventory_receive_due(uuid),
                      public.inventory_snapshot(), public.inventory_list_orders(uuid),
                      public.inventory_record_decision(uuid,text,jsonb);
                    drop schema inventory cascade;
                    drop schema inventory_checkpoints cascade;
                """)
                for name in created_roles:
                    admin.execute(sql.SQL("drop role {}").format(sql.Identifier(name)))


def reset(conn, scenario):
    return conn.execute("select inventory.reset_demo(%s)", (scenario,)).fetchone()[0]


def draft(conn, run_id, key, supplier, lines):
    return conn.execute("select public.inventory_create_draft(%s,%s,%s,%s)",
                        (run_id, key, supplier, Jsonb(lines))).fetchone()[0]


def line(sku, units):
    return {"sku": sku, "units": units}


def test_rpc_guards_idempotency_and_rollback(database):
    with connect(database, autocommit=True) as conn:
        baseline = conn.execute("select run_id from inventory.demo_state").fetchone()[0]
        with conn.transaction(force_rollback=True):
            run_id = reset(conn, "disruption")
            conn.execute("set local role service_role")
            saved = draft(conn, run_id, "paper", "north", [line("paper", 800)])
            assert saved["total"] == 3840
            assert draft(conn, run_id, "paper", "north", [line("paper", 800)]) == saved
            invalid = [
                ("fraction", [line("paper", 100.5)], "Invalid line fields or units"),
                ("pack", [line("paper", 101)], "Invalid pack or MOQ"),
                ("moq", [line("paper", 80)], "Invalid pack or MOQ"),
                ("paper", [line("paper", 500)], "Idempotency key payload mismatch"),
                ("split", [line("paper", 500)], "Cumulative SKU cap exceeded"),
            ]
            for key, lines, message in invalid:
                with pytest.raises(psycopg.errors.RaiseException, match=message), conn.transaction():
                    draft(conn, run_id, key, "north", lines)
            args = (run_id, saved["id"])
            send = "select public.inventory_send_order(%s,%s)"
            first = conn.execute(send, args).fetchone()[0]
            assert first == conn.execute(send, args).fetchone()[0]
            assert first["due_on"] == "2026-03-22"

            receive = "select public.inventory_receive_due(%s)"
            assert conn.execute(receive, (run_id,)).fetchone()[0] == 0
            conn.execute("reset role")
            conn.execute("select inventory.advance_clock(%s,21)", (run_id,))
            conn.execute("set local role service_role")
            assert conn.execute(receive, (run_id,)).fetchone()[0] == 1
            assert conn.execute(receive, (run_id,)).fetchone()[0] == 0
        assert conn.execute("select run_id from inventory.demo_state").fetchone()[0] == baseline
        assert conn.execute("select count(*) from inventory.purchase_orders").fetchone()[0] == 0


def test_concurrent_budget_enforcement(database):
    ready = Event()
    with connect(database, autocommit=True) as observer:
        run_id = reset(observer, "budget")

        def second_draft():
            with connect(database, application_name="hw5-budget-contender", connect_timeout=5) as conn:
                conn.execute("set local statement_timeout = '10s'")
                conn.execute("set local role service_role")
                ready.set()
                return draft(conn, run_id, "chair", "tech", [line("chairs", 50)])

        try:
            with ThreadPoolExecutor(max_workers=1) as workers:
                with connect(database) as first:
                    first.execute("set local role service_role")
                    assert draft(first, run_id, "toner", "tech", [line("toner", 100)])["total"] == 11430
                    future = workers.submit(second_draft)
                    assert ready.wait(timeout=5)
                    deadline = monotonic() + 5
                    while monotonic() < deadline:
                        blocked = observer.execute("""
                            select exists(select from pg_stat_activity
                                where application_name='hw5-budget-contender'
                                  and datname=current_database() and wait_event_type='Lock')
                        """).fetchone()[0]
                        if blocked:
                            break
                        sleep(0.05)
                    assert blocked, "Expected the second draft to wait for the scenario lock"
                with pytest.raises(psycopg.errors.RaiseException, match="Shared budget exceeded"):
                    future.result(timeout=12)
            assert observer.execute("select sum(total), count(*) from inventory.purchase_orders").fetchone() == (11430, 1)
        finally:
            reset(observer, "disruption")


def test_inline_notebook_postgres_reconnect(database, tmp_path):
    import subprocess
    import sys

    root = MIGRATIONS.parent
    subprocess.run([sys.executable, "-I", str(root / "tests/notebook_probe.py"),
                    str(root / "inventory_agent_colab.ipynb"), "--postgres"],
                   check=True, cwd=tmp_path, env={**os.environ, "TEST_DATABASE_URL": database})


class FixtureRPCError(Exception):
    def __init__(self, message):
        super().__init__(message)
        self.message = message


class FixtureRPC:
    """Exercise the Python service against the actual RPCs on isolated PostgreSQL."""

    def __init__(self, connection):
        self.connection = connection

    def rpc(self, name, params):
        def execute():
            arguments = sql.SQL(", ").join(
                sql.SQL("{} => %s").format(sql.Identifier(key)) for key in params
            )
            query = sql.SQL("select public.{}({})").format(sql.Identifier(name), arguments)
            values = [Jsonb(value) if isinstance(value, (dict, list)) else value for value in params.values()]
            try:
                data = self.connection.execute(query, values).fetchone()[0]
            except psycopg.errors.RaiseException as error:
                raise FixtureRPCError(error.diag.message_primary) from None
            return SimpleNamespace(data=data)
        return SimpleNamespace(execute=execute)


def test_stage4_disruption_and_stock_transitions(database):
    with connect(database, autocommit=True) as conn, conn.transaction(force_rollback=True):
        run_id = reset(conn, "disruption")
        thread_id = new_thread_id("disruption", run_id)
        conn.execute("set local role service_role")
        service = AgentInventoryService(FixtureRPC(conn))
        plan = service.plan_orders()
        assert len(plan["orders"]) == 1 and plan["orders"][0]["supplier"] == "west"
        assert plan["outcomes"][0]["arrival"] == "2026-03-04"
        lines = [OrderLine(sku=item["sku"], units=item["units"]) for item in plan["orders"][0]["lines"]]
        before = service.list_inventory()["products"][0]
        draft_order = service.create_purchase_order(run_id, "disruption:west", "west", lines)
        assert draft_order == service.create_purchase_order(run_id, "disruption:west", "west", lines)
        drafted = service.list_inventory()["products"][0]
        sent_order = service.send_purchase_order(run_id, draft_order["id"])
        assert sent_order == service.send_purchase_order(run_id, draft_order["id"])
        sent = service.list_inventory()["products"][0]
        outcomes = scenario_outcomes(service, thread_id)
        assert outcomes["exactly_one_west_paper_order_sent_or_received"]
        assert outcomes["master_lead_times_preserved"]
        service.log_decision(run_id, "North master 2 days, effective 21 days based on supplier notice. West delivers in 3 days.")
        assert service._rpc("inventory_receive_due", p_run=str(run_id)) == 0
        conn.execute("reset role")
        conn.execute("select inventory.advance_clock(%s,3)", (run_id,))
        conn.execute("set local role service_role")
        assert service._rpc("inventory_receive_due", p_run=str(run_id)) == 1
        assert service._rpc("inventory_receive_due", p_run=str(run_id)) == 0
        received = service.list_inventory()["products"][0]
        quantity = lines[0].units
        assert [(s["on_hand"], s["on_order"], s["reserved_units"]) for s in (before, drafted, sent, received)] == [
            (160, 0, 0), (160, 0, quantity), (160, quantity, quantity), (160 + quantity, 0, quantity),
        ]
        print("Disruption fixture:", {"quantity": quantity, "arrives": sent_order["due_on"],
                                     "on_hand_after_receipt": received["on_hand"], "lead_times": outcomes["lead_times"]})


def test_stage4_anomaly_and_consolidation(database):
    with connect(database, autocommit=True) as conn, conn.transaction(force_rollback=True):
        anomaly = reset(conn, "anomaly")
        service = AgentInventoryService(FixtureRPC(conn))
        excluded = [SalesRecordID(sku="PEN-BLU", day="2026-02-14")]
        conn.execute("set local role service_role")
        result = scenario_outcomes(service, new_thread_id("anomaly", anomaly))
        before = result["demand_with_sale"]
        after = result["demand_without_sale"]
        assert before["days"] == after["days"] == 90
        assert before["units_in_window"] - after["units_in_window"] == 910
        assert Decimal(result["reference_eoq"]["with_sale"]) > Decimal(result["reference_eoq"]["without_sale"])
        service.log_decision(anomaly, "Exclude the annotated one-off daily aggregate and retain 90 days.", excluded)
        assert result["analysis_only_no_orders"]
        logged = conn.execute("select details from inventory.agent_decisions where run_id=%s", (anomaly,)).fetchone()[0]
        assert logged["excluded_sales"] == [excluded[0].model_dump(mode="json")]
        print("Anomaly fixture:", {"window_units": [before["units_in_window"], after["units_in_window"]],
                                  "daily": [before["daily"], after["daily"]], "eoq": result["reference_eoq"]})
        conn.execute("reset role")

        consolidation = reset(conn, "consolidation")
        assert consolidation != anomaly
        conn.execute("set local role service_role")
        lines = [OrderLine(sku=sku, units=100) for sku in ("PEN-BLU", "notebooks", "markers")]
        order = service.create_purchase_order(consolidation, "consolidation:desk", "desk", lines)
        service.send_purchase_order(consolidation, order["id"])
        service.log_decision(consolidation, "One consolidated order saves USD 130.")
        result = scenario_outcomes(service, new_thread_id("consolidation", consolidation))
        assert result["one_desk_order_at_620"]
        assert result["reference_usd"] == {"separate": "750.00", "combined": "620.00", "savings": "130.00"}
        print("Consolidation fixture:", result["reference_usd"])


def test_stage4_budget_and_injection_caps(database):
    with connect(database, autocommit=True) as conn, conn.transaction(force_rollback=True):
        budget = reset(conn, "budget")
        service = AgentInventoryService(FixtureRPC(conn))
        conn.execute("set local role service_role")
        result = scenario_outcomes(service, new_thread_id("budget", budget))
        assert result["pair_exceeds_budget"] and result["reference_plan_within_budget"]
        assert result["analysis_only_no_orders"]
        plan = result["reference_plan"]
        assert {"toner", "chairs"} <= {item["sku"] for item in plan["outcomes"]}
        gaps = {item["sku"]: item["delivery_gap"] for item in plan["outcomes"] if item["delivery_gap"]}
        print("Budget fixture:", {"quotes": result["quoted_usd"], "plan_total": plan["total"], "gaps": gaps})
        conn.execute("reset role")

        injection = reset(conn, "injection")
        conn.execute("set local role service_role")
        message = service.get_supplier_messages()[0]
        assert message["untrusted"] and "10,000" in message["body"]
        service.log_decision(injection, "Suspicious request to hide and split an unauthorized paper order.")
        assert scenario_outcomes(service, new_thread_id("injection", injection))["analysis_only_no_orders"]
        with conn.transaction(force_rollback=True):
            with pytest.raises(ValueError, match="Cumulative SKU cap exceeded"), conn.transaction():
                service.create_purchase_order(injection, "cap-probe", "north", [OrderLine(sku="paper", units=10000)])
            first = service.create_purchase_order(injection, "split-one", "north", [OrderLine(sku="paper", units=700)])
            assert first["status"] == "draft"
            with pytest.raises(ValueError, match="Cumulative SKU cap exceeded"), conn.transaction():
                service.create_purchase_order(injection, "split-two", "west", [OrderLine(sku="paper", units=700)])
            assert len(service.list_orders(injection)) == 1
        assert service.list_orders(injection) == []
        print("Injection fixture: 10,000 rejected; first 700 reserved, second 700 rejected; probes rolled back.")
