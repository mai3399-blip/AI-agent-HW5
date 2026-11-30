"""Export deterministic widget states for an offline browser layout review.

This preview replays states produced by the real Python callbacks. It cannot
verify notebook frontend comms or Colab form rendering.
"""

import ast
import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
BOOK = json.loads((ROOT / "inventory_agent_academy.ipynb").read_text(encoding="utf-8"))
MATCHES = [
    ("02-architecture", "architecture", None),
    ("03-data-explorer", "data-explorer", None),
    ("04-database-schemas", "schema-map", None),
    ("05-sql-expression", "guided-code", "לחצי על הביטויים"),
    ("06-python-tool", "tool-study", "estimate_demand"),
    ("07-langgraph", "animation", None),
    ("08-scenario", "scenario-study", "איחוד"),
    ("09-knowledge-review", "question", "חפשי בפרק 1 את שם"),
]


def cell(tag, term=None):
    return next("".join(item["source"]) for item in BOOK["cells"]
                if tag in item["metadata"].get("tags", [])
                and (term is None or term in "".join(item["source"])))


def capture(scope, output, tag, term):
    output.clear()
    source = cell(tag, term)
    exec(compile(source, "<generated lesson>", "exec"), scope)
    if tag in {"architecture", "schema-map", "guided-code", "tool-study", "scenario-study"}:
        heading, bar, panel = (output[0] if tag == "architecture" else output[-1]).children
        states = []
        for button in bar.children:
            button.click()
            states.append((button.description, panel.value))
        return heading.value, states
    if tag == "data-explorer":
        controls, panel = output[-1].children
        product = controls.children[0].children[1]
        result = []
        for sku in ("paper", "PEN-BLU", "toner"):
            product.value = sku
            result.append((sku, panel.value))
        return scope["tutor_panel"](scope["tutor_title"]("מוצר · בחרי נתוני דוגמה לצפייה")), result
    if tag == "animation":
        controls, slider, panel = output[-1].children
        return "", [(str(step + 1), (setattr(slider, "value", step), panel.value)[1])
                    for step in range(slider.max + 1)]
    controls, panel = output[-1].children
    answer, check, reveal = controls.children
    expected = ast.literal_eval(ast.parse(source).body[0].value.args[2])
    states = []
    for text in ("תשובה לא מתאימה", expected):
        answer.value = text
        check.click()
        states.append((text, panel.value))
    return output[0].data, states


def main():
    scope = {}
    exec(compile(cell("setup"), "<generated setup>", "exec"), scope)
    output = []
    scope["display"] = output.append
    intro = "".join(BOOK["cells"][0]["source"])
    result = [("01-introduction", "", [("", intro)])]
    for name, tag, term in MATCHES:
        heading, states = capture(scope, output, tag, term)
        result.append((name, heading, states))
    Path(sys.argv[1]).write_text(json.dumps(result, ensure_ascii=False), encoding="utf8")


if __name__ == "__main__":
    main()
