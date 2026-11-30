"""Read original submission blobs and resolve exact line references at build time."""

import json
from pathlib import Path
import subprocess

BASELINE = "72198544941cfc6befe877170e667f71c4712556"
REPOSITORY = Path(__file__).resolve().parents[2]
GITHUB = f"https://github.com/mai3399-blip/AI-agent-HW5/blob/{BASELINE}/"
FILES = {
    "sql": "migrations/01_inventory_stage_one.sql",
    "cp": "migrations/02_inventory_checkpoints.sql",
    "migrationLog": "migrations/README.md",
    "sanity": "sanity_orders.sql",
    "svc": "inventory_service.py",
    "tools": "inventory_tools.py",
    "agent": "inventory_agent.py",
    "builder": "build_notebook.py",
    "notebook": "inventory_agent_colab.ipynb",
    "unit": "tests/test_inventory.py",
    "pg": "tests/test_postgres.py",
    "readme": "README.md",
    "utilities": "notebook_utilities.py",
    "probe": "tests/notebook_probe.py",
    "pins": "requirements.txt",
    "checkpointChecks": "sanity_checkpoints.sql",
    "preflightTests": "tests/test_openai_preflight.py",
    "notebookTests": "tests/test_notebook.py",
}


def original(path):
    result = subprocess.run(
        ["git", "show", f"{BASELINE}:{path}"], cwd=REPOSITORY, check=True, capture_output=True
    )
    return result.stdout.decode("utf-8-sig")


def curriculum(root, extra_refs=()):
    content = json.loads((root / "academy" / "curriculum.json").read_text(encoding="utf-8-sig"))
    snapshots = {key: original(path).splitlines() for key, path in FILES.items()}
    notes = content.pop("notes")

    def reference(spec):
        key, symbol, first, last, focus = spec
        path, lines = FILES[key], snapshots[key]
        if not 1 <= first <= focus <= last <= len(lines):
            raise ValueError(f"Invalid source range: {spec}")
        start, end = max(1, first - 3), min(len(lines), last + 3)
        return {
            "file": path, "symbol": symbol, "first": first, "last": last, "focus": focus,
            "url": f"{GITHUB}{path}#L{first}-L{last}", "start": start,
            "lines": lines[start - 1:end],
            "note": notes.get(f"{key}:{focus}"),
        }

    content["cards"] = [
        {"id": f"c{number}", "chapter": chapter, "title": title, "body": body,
         "question": question, "answer": answer, "sources": [reference(spec) for spec in refs],
         "requirement": requirement, "calls": calls}
        for number, (chapter, title, body, question, answer, refs, requirement, calls)
        in enumerate(content["cards"])
    ]
    content["loop"] = [(title, body, reference(spec)) for title, body, spec in content["loop"]]
    content["extra_refs"] = [reference(spec) for spec in extra_refs]
    return content
