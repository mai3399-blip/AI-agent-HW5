"""Build the self-contained teaching notebook from bonus-only source files."""

import argparse
from html import escape
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parent
DEST = ROOT / "inventory_agent_academy.ipynb"


def build_page():
    sources = ROOT / "academy"
    page = (sources / "prototype.html").read_text(encoding="utf-8-sig")
    for marker, name in (("/*__CORE__*/", "core.js"), ("/*__UI__*/", "ui.js")):
        script = (sources / name).read_text(encoding="utf-8-sig")
        if page.count(marker) != 1 or "</script" in script.lower():
            raise ValueError(f"Unsafe or missing inline script for {name}")
        page = page.replace(marker, script)
    return page


def markdown(source):
    return {"cell_type": "markdown", "metadata": {}, "source": source.splitlines(keepends=True)}


def code(source):
    return {"cell_type": "code", "metadata": {"cellView": "form"},
            "source": source.splitlines(keepends=True), "execution_count": None, "outputs": []}


def build_notebook():
    page = build_page()
    opening = """# Inventory Agent Academy – Learn, Experiment & Test Yourself

Run **Open the academy** to start. You can switch between the complete first module and the EOQ lab from the dashboard. The other modules are previews. Use **Export JSON** in the dashboard if you want to save your answers before restarting.

The exercises use fictional data and simulated events. The original assignment remains separate. The notebook needs no credentials, network calls from the exercises, or additional package installation. If the dashboard does not appear, use the manual activities below."""
    iframe = (
        '<iframe title="Inventory Agent Academy" sandbox="allow-scripts" '
        'style="width:100%;height:960px;border:0;border-radius:12px" '
        f'srcdoc="{escape(page, quote=True)}"></iframe>'
    )
    frame_cell = (
        "#@title Open the academy\n"
        "from IPython.display import HTML, display\n"
        "display(HTML(" + repr(iframe) + "))"
    )
    fallback = """## Manual alternatives

**Module 1.** A small business needs enough office supplies within its budget. The model reads the user's request and supplier evidence and chooses what to ask next. LangGraph routes a tool call and returns its result. Deterministic Python tools calculate quantities and quotes. PostgreSQL locks the shared state and validates simulated writes.

Read this sequence one step at a time: **Request → model → tool → result → model → answer**. Ask yourself what happens if the tool is a draft request in analysis-only mode. The graph guard blocks the write. Ask who handles two concurrent drafts looking at the same budget. The database transaction makes competing writes take turns. For the exact originals, the lesson excerpts are `graph.add_edge("tools", "agent")` in `inventory_agent.py` and `select * into state from inventory.demo_state where singleton for update;` in the inventory migration.

**EOQ lab.** Predict the raw order size using annual demand 1,000, ordering cost $10 and annual holding cost $2 per unit. Run the cell below and change its inputs to see the result. The theoretical answer is 100 units. When a pack contains 12, 100 is not a whole number of packs. Compare nearby candidates and the discount threshold with the printed costs. The manual view uses one illustrative supplier, one all-unit tier, and no shipping or run caps."""
    eoq_cell = """#@title Manual EOQ and feasible quantity comparison
from decimal import Decimal
from math import ceil
annual_demand = 1000  #@param {type:"integer"}
ordering_fee = 10.0  #@param {type:"number"}
holding_per_unit = 2.0  #@param {type:"number"}
minimum_quantity = 60  #@param {type:"integer"}
pack_size = 12  #@param {type:"integer"}
discount_starts = 120  #@param {type:"integer"}
D, S, H = map(lambda x: Decimal(str(x)), (annual_demand, ordering_fee, holding_per_unit))
if D < 0 or S < 0 or H <= 0 or min(minimum_quantity, pack_size, discount_starts) <= 0:
    raise ValueError("Use nonnegative demand and fee, positive holding cost, and positive whole-number rules.")
if D == 0:
    print("Theoretical EOQ: 0. No replenishment needed.")
else:
    raw = (2 * D * S / H).sqrt()
    snap = lambda q: ceil(max(q, minimum_quantity) / pack_size) * pack_size
    tier_price = Decimal("4.85")
    base_price = Decimal("5.00")
    discount_ideal = (2 * D * S / (H * tier_price / base_price)).sqrt()
    candidates = {snap(minimum_quantity), snap(raw), snap(raw) - pack_size,
                  snap(discount_starts), snap(discount_ideal), snap(discount_ideal) - pack_size}
    print(f"Theoretical EOQ: {raw:.2f} units")
    print("Units | Ordering/year | Holding/year | Total/year including purchases")
    for q in sorted(q for q in candidates if q >= minimum_quantity):
        price = tier_price if q >= discount_starts else base_price
        ordering = D * S / q
        holding = Decimal(q) / 2 * H * price / base_price
        print(f"{q:>5} | ${ordering:>13.2f} | ${holding:>12.2f} | ${D * price + ordering + holding:.2f}")"""
    return {"cells":[markdown(opening),code(frame_cell),markdown(fallback),code(eoq_cell)],
            "metadata":{"colab":{"name":DEST.name},
                        "kernelspec":{"display_name":"Python 3","language":"python","name":"python3"},
                        "language_info":{"name":"python"}},
            "nbformat":4,"nbformat_minor":4}


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--check", action="store_true")
    parser.add_argument("--html", type=Path, help="Export the same inline page for local browser tests")
    args = parser.parse_args()
    if args.html is not None:
        args.html.write_text(build_page(), encoding="utf-8")
        return
    content = json.dumps(build_notebook(), indent=2, ensure_ascii=False) + "\n"
    if args.check:
        if DEST.read_text(encoding="utf-8") != content:
            raise SystemExit("The academy notebook is out of date")
    else:
        DEST.write_text(content, encoding="utf-8")


if __name__ == "__main__":
    main()
