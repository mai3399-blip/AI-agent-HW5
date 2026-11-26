"""Operator-only entry points. Keep this module outside the model tool registry."""

from uuid import UUID

import psycopg
from psycopg.conninfo import conninfo_to_dict

from inventory_service import InventoryService, secret


def _operator_connection():
    dsn = secret("SUPABASE_OPERATOR_DATABASE_URL")
    try:
        info = conninfo_to_dict(dsn)
        host = info.get("host", "")
        direct = host == "db.fqztfufxfwsacmkthjsq.supabase.co"
        pooler = host.endswith(".pooler.supabase.com") and info.get("user", "").endswith(".fqztfufxfwsacmkthjsq")
        if not (direct or pooler) or any(key in info for key in ("hostaddr", "service")):
            raise ValueError
        return psycopg.connect(dsn)
    except Exception:
        raise RuntimeError("Configure an operator connection to the selected Homework 5 project") from None


def reset_scenario(scenario: str) -> UUID:
    """Restore a scenario and return the new run UUID."""
    with _operator_connection() as conn:
        try:
            return conn.execute("select inventory.reset_demo(%s)", (scenario,)).fetchone()[0]
        except psycopg.Error:
            raise RuntimeError("Scenario reset failed") from None


def advance_clock(run_id: UUID, days: int):
    """Advance the simulated clock by a positive whole number of days."""
    if type(days) is not int or days < 1:
        raise ValueError("Advance by positive whole days")
    with _operator_connection() as conn:
        try:
            return conn.execute("select inventory.advance_clock(%s,%s)", (run_id, days)).fetchone()[0]
        except psycopg.Error:
            raise RuntimeError("Clock advancement failed") from None


def receive_due(service: InventoryService, run_id: UUID) -> int:
    """Receive due orders once, after the operator advances the clock."""
    return service._rpc("inventory_receive_due", p_run=str(run_id))
