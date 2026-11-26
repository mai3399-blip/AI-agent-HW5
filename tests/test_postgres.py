"""Opt-in integration tests against a disposable, explicitly selected PostgreSQL database."""

from concurrent.futures import ThreadPoolExecutor
import os
from pathlib import Path
from threading import Event
from time import monotonic, sleep

import psycopg
from psycopg import sql
from psycopg.conninfo import conninfo_to_dict
from psycopg.types.json import Jsonb
import pytest


MIGRATIONS = Path(__file__).resolve().parents[1] / "migrations"
ROLES = ("anon", "authenticated", "service_role")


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
