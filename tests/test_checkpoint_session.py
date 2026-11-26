"""Checkpoint URI, connection, and session diagnostics without hosted access."""

from types import SimpleNamespace
from urllib.parse import quote

import psycopg
import pytest

import inventory_agent


HOST = "aws-0-eu-central-1.pooler.supabase.com"
USER = "postgres.fqztfufxfwsacmkthjsq"
SYNTHETIC_PASSWORD = "dummy" + "@/%?#& +"


def pooler_uri(host=HOST, port="5432", user=USER, database="postgres", query="sslmode=require",
               password=None):
    encoded = quote(SYNTHETIC_PASSWORD, safe="") if password is None else password
    return f"postgresql://{user}:{encoded}@{host}:{port}/{database}?{query}"


@pytest.mark.parametrize(("uri", "expected"), [
    ("", "PostgreSQL URI"),
    ("host=localhost", "PostgreSQL URI"),
    (pooler_uri(password="bad%ff"), "URI parsing failed"),
    (pooler_uri(query="sslmode=require&hostaddr=127.0.0.1"), "overrides"),
    (pooler_uri(host=f"elsewhere.invalid,{HOST}"), "one shared"),
    (pooler_uri(host=f"{HOST}.invalid"), "one shared"),
    (pooler_uri(host="db.fqztfufxfwsacmkthjsq.supabase.co"), "one shared"),
    (pooler_uri(user="postgres"), "selected project"),
    (pooler_uri(port="6543"), "port 5432"),
    (pooler_uri(port=""), "port 5432"),
    (pooler_uri(database="other"), "postgres database"),
    (pooler_uri(query="sslmode=prefer"), "Require SSL"),
    (pooler_uri(query=""), "Require SSL"),
    (pooler_uri(password=""), "database password"),
], ids=[
    "empty", "non-uri", "bad-percent-encoding", "host-override", "multiple-hosts",
    "host-suffix", "direct-host", "wrong-user", "transaction-port", "implicit-port",
    "wrong-database", "weak-tls", "missing-tls", "empty-password",
])
def test_bad_checkpoint_uri_is_rejected_before_driver(monkeypatch, uri, expected):
    def unexpected_connection(*args, **kwargs):
        pytest.fail("Invalid URI reached driver")

    monkeypatch.setattr(inventory_agent.psycopg, "connect", unexpected_connection)
    with pytest.raises(RuntimeError, match=expected) as caught, inventory_agent.checkpoint_session(uri):
        pytest.fail("Invalid URI opened a session")
    assert SYNTHETIC_PASSWORD not in str(caught.value)
    assert "postgresql://" not in str(caught.value)


@pytest.mark.parametrize(("driver_error", "expected"), [
    (psycopg.errors.InvalidPassword("synthetic"), "authentication failed"),
    (psycopg.OperationalError("FATAL: Tenant or user not found"), "pooler rejected"),
    (psycopg.OperationalError("password authentication failed for dummy"), "authentication failed"),
    (psycopg.errors.InvalidCatalogName("synthetic"), "requested database"),
    (psycopg.OperationalError("could not translate host name"), "could not resolve"),
    (psycopg.OperationalError("server does not support SSL"), "encrypted connection failed"),
    (psycopg.OperationalError("certificate verify failed"), "encrypted connection failed"),
    (psycopg.errors.ConnectionTimeout("synthetic"), "connection timed out"),
    (psycopg.OperationalError("connection refused"), "could not reach"),
    (psycopg.OperationalError("synthetic unclassified"), "pooler connection"),
    (ValueError("synthetic driver details"), "Local database driver"),
], ids=[
    "sqlstate-password", "pooler-identity", "libpq-password", "sqlstate-database", "dns",
    "tls-refused", "tls-certificate", "timeout", "tcp-refused", "unclassified-driver", "local-driver",
])
def test_checkpoint_connection_diagnostics_are_redacted(monkeypatch, driver_error, expected):
    # Include sensitive-looking context in the driver error to verify redaction.
    driver_error.args = (f"{driver_error} | {SYNTHETIC_PASSWORD}",)

    def fail(**kwargs):
        raise driver_error

    monkeypatch.setattr(inventory_agent.psycopg, "connect", fail)
    with pytest.raises(RuntimeError, match=expected) as caught, inventory_agent.checkpoint_session(pooler_uri()):
        pytest.fail("Driver failure opened a session")
    assert SYNTHETIC_PASSWORD not in str(caught.value)
    assert HOST not in str(caught.value)
    assert caught.value.__suppress_context__


class RecordingConnection:
    def __init__(self, *, active="inventory_checkpoints", versions=range(10), fail_set=False):
        self.active = active
        self.versions = versions
        self.fail_set = fail_set
        self.events = []
        self.cursor = self.make_cursor

    def make_cursor(self):
        from contextlib import nullcontext

        return nullcontext(self)

    def execute(self, sql):
        self.events.append(sql)
        if sql.startswith("SET") and self.fail_set:
            raise psycopg.OperationalError(SYNTHETIC_PASSWORD)

    def fetchall(self):
        return [{"v": version} for version in self.versions]

    def fetchone(self):
        return {"schema": self.active}

    def close(self):
        self.events.append("close")


def test_checkpoint_session_initializes_after_connect_and_retains_connection(monkeypatch):
    conn = RecordingConnection()
    observed = {}

    def connect(**kwargs):
        observed.update(kwargs)
        return conn

    def saver(connection):
        assert connection is conn
        conn.events.append("construct saver")
        return SimpleNamespace(connection=connection)

    monkeypatch.setattr(inventory_agent.psycopg, "connect", connect)
    monkeypatch.setattr(inventory_agent, "_DiagnosticPostgresSaver", saver)
    with inventory_agent.checkpoint_session(" " + pooler_uri() + "\n") as (active, checkpointer):
        assert active is conn is checkpointer.connection
        assert observed["password"] == SYNTHETIC_PASSWORD
        assert observed["sslmode"] == "require" and observed["port"] == "5432"
        assert observed["connect_timeout"] == 10 and observed["prepare_threshold"] is None
        assert observed["options"] == "" and observed["autocommit"] is True
        assert conn.events == [
            "SET search_path TO inventory_checkpoints, pg_catalog",
            "select v from inventory_checkpoints.checkpoint_migrations order by v",
            "select current_schema() as schema",
            "construct saver",
        ]
    assert conn.events[-1] == "close"


@pytest.mark.parametrize(("settings", "expected"), [
    ({"active": "public"}, "verification failed"),
    ({"versions": range(9)}, "verification failed"),
    ({"fail_set": True}, "setup failed"),
], ids=["wrong-schema", "wrong-versions", "set-failed"])
def test_checkpoint_session_closes_failed_initialization(monkeypatch, settings, expected):
    conn = RecordingConnection(**settings)
    monkeypatch.setattr(inventory_agent.psycopg, "connect", lambda **kwargs: conn)
    with pytest.raises(RuntimeError, match=expected) as caught, inventory_agent.checkpoint_session(pooler_uri()):
        pytest.fail("Invalid checkpoint schema opened a session")
    assert SYNTHETIC_PASSWORD not in str(caught.value)
    assert conn.events[-1] == "close"


@pytest.mark.parametrize(("state", "expected", "queries"), [
    ("closed", "connection is closed", []),
    ("broken", "connection is closed", []),
    ("health-check-failed", "connection check failed", ["SELECT 1"]),
])
def test_unhealthy_checkpoint_blocks_turn_before_model_or_tools(state, expected, queries, capsys):
    from uuid import UUID

    calls = []

    def query(statement):
        calls.append(statement)
        raise psycopg.OperationalError(SYNTHETIC_PASSWORD)

    def unexpected(*args, **kwargs):
        pytest.fail("An unhealthy checkpoint connection must stop the turn before any work")

    connection = SimpleNamespace(closed=state == "closed", broken=state == "broken", execute=query)
    graph = SimpleNamespace(checkpointer=inventory_agent.PostgresSaver(connection), stream=unexpected)
    service = SimpleNamespace(list_inventory=unexpected)
    thread_id = inventory_agent.new_thread_id("anomaly", UUID(int=1))
    assert inventory_agent.run_turn(graph, service, thread_id, "Check inventory.") is False
    assert calls == queries
    output = capsys.readouterr().out
    assert expected in output
    assert "No turn started." in output
    assert SYNTHETIC_PASSWORD not in output


def test_failure_after_turn_starts_does_not_reopen_or_replay(capsys):
    from uuid import UUID

    run_id = UUID(int=1)
    calls = []

    def stream(*args, **kwargs):
        calls.append("stream")
        raise psycopg.OperationalError(SYNTHETIC_PASSWORD)

    connection = SimpleNamespace(closed=False, broken=False, execute=calls.append)
    graph = SimpleNamespace(checkpointer=inventory_agent.PostgresSaver(connection), stream=stream)
    service = SimpleNamespace(list_inventory=lambda: {"state": {"scenario": "anomaly", "run_id": str(run_id)}})
    thread_id = inventory_agent.new_thread_id("anomaly", run_id)
    assert inventory_agent.run_turn(graph, service, thread_id, "Check inventory.") is False
    assert calls == ["SELECT 1", "stream"]
    output = capsys.readouterr().out
    assert "Some writes may have completed" in output
    assert SYNTHETIC_PASSWORD not in output


@pytest.mark.parametrize(("method", "arguments", "expected"), [
    ("get_tuple", (), "Checkpoint load failed"),
    ("put", ({"id": "fixture", "channel_values": {}}, {}, {}), "Checkpoint save failed"),
    ("put_writes", ([], "fixture"), "Checkpoint pending-write save failed"),
])
def test_checkpoint_failure_names_operation_without_raw_error(monkeypatch, method, arguments, expected):
    saver = inventory_agent._DiagnosticPostgresSaver(None)

    def fail(**kwargs):
        raise psycopg.errors.InsufficientPrivilege(SYNTHETIC_PASSWORD)

    monkeypatch.setattr(saver, "_cursor", fail)
    config = {"configurable": {"thread_id": "fixture", "checkpoint_ns": "", "checkpoint_id": "fixture"}}
    with pytest.raises(RuntimeError, match=expected) as caught:
        getattr(saver, method)(config, *arguments)
    assert "SQLSTATE 42501" in str(caught.value)
    assert SYNTHETIC_PASSWORD not in str(caught.value)


def test_checkpoint_serialization_failure_has_distinct_label(monkeypatch):
    from contextlib import nullcontext

    class Unserializable:
        pass

    saver = inventory_agent._DiagnosticPostgresSaver(None)
    monkeypatch.setattr(saver, "_cursor", lambda **kwargs: nullcontext(SimpleNamespace(executemany=lambda *args: None)))
    config = {"configurable": {"thread_id": "fixture", "checkpoint_ns": "", "checkpoint_id": "fixture"}}
    with pytest.raises(RuntimeError, match="Checkpoint pending-write save serialization failed"):
        saver.put_writes(config, [("fixture", Unserializable())], "fixture")
