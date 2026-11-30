"""Exercise the native notebook from its cleared, generated artifact."""

import ast
from contextlib import redirect_stdout
from html.parser import HTMLParser
import io
import json
from pathlib import Path
import re
import runpy
import subprocess
import unittest

import nbformat

ROOT = Path(__file__).resolve().parents[1]
BUILD = runpy.run_path(str(ROOT / "build_academy.py"))
BASELINE = "72198544941cfc6befe877170e667f71c4712556"


class SourceLines(HTMLParser):
    def __init__(self):
        super().__init__()
        self.lines = {}
        self.active = None
        self.depth = 0

    def handle_starttag(self, tag, attributes):
        if self.active is not None:
            self.depth += 1
        elif "data-original-line" in dict(attributes):
            self.active = int(dict(attributes)["data-original-line"])
            self.lines[self.active] = ""
            self.depth = 1

    def handle_endtag(self, tag):
        if self.active is not None:
            self.depth -= 1
            if self.depth == 0:
                self.active = None

    def handle_data(self, data):
        if self.active is not None:
            self.lines[self.active] += data


class AcademyTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.content = BUILD["load_content"]()
        cls.book = json.loads((ROOT / "inventory_agent_academy.ipynb").read_text(encoding="utf-8"))
        cls.sources = {}

    def source(self, path):
        if path not in self.sources:
            result = subprocess.check_output(["git", "show", f"{BASELINE}:{path}"], cwd=ROOT.parent)
            self.sources[path] = result.decode("utf-8-sig").splitlines()
        return self.sources[path]

    def code_cells(self):
        for cell in self.book["cells"]:
            if cell["cell_type"] == "code":
                yield cell["metadata"]["tags"][0], "".join(cell["source"])

    def code_namespace(self):
        first_tag, init = next(self.code_cells())
        self.assertEqual(first_tag, "setup")
        scope = {}
        exec(compile(init, "<notebook setup>", "exec"), scope)
        output = []
        scope["display"] = output.append
        return scope, output

    def test_regenerated_notebook_and_matrix(self):
        nbformat.validate(nbformat.from_dict(self.book))
        self.assertEqual(self.book, BUILD["build_notebook"](self.content))
        self.assertEqual((ROOT / "learning_objectives.md").read_text(encoding="utf-8"), BUILD["build_matrix"](self.content))

    def test_chapters_in_order_and_no_stored_data_or_app(self):
        chapters = [cell["metadata"]["chapter_heading"] for cell in self.book["cells"]
                    if "chapter_heading" in cell["metadata"]]
        self.assertEqual(chapters, list(range(6)))
        all_source = "\n".join("".join(cell["source"]) for cell in self.book["cells"])
        self.assertNotRegex(all_source, r"<iframe|<script|srcdoc|sk-(?:proj-)?[A-Za-z0-9_-]{20,}|sb_secret_[\w-]{12,}|postgres(?:ql)?://\S+@|PRIVATE KEY")
        self.assertGreaterEqual(all_source.count('dir="rtl"'), 50)
        self.assertGreaterEqual(all_source.count('dir="ltr"'), 50)
        for cell in self.book["cells"]:
            if cell["cell_type"] == "code":
                self.assertEqual(cell["outputs"], [])
                self.assertIsNone(cell["execution_count"])

    def test_executable_cells_only_import_local_display_and_maths(self):
        allowed = {"html", "IPython.display", "ipywidgets", "decimal"}
        for tag, source in self.code_cells():
            tree = ast.parse(source)
            for item in ast.walk(tree):
                if isinstance(item, ast.Import):
                    self.assertTrue({name.name for name in item.names} <= allowed)
                if isinstance(item, ast.ImportFrom):
                    self.assertIn(item.module, allowed)
                if isinstance(item, ast.Call):
                    self.assertNotIn(getattr(item.func, "id", ""), {"exec", "eval", "open", "__import__"})
                    self.assertNotIn(getattr(item.func, "attr", ""), {"connect", "execute", "rpc", "system"})

    def test_every_displayed_excerpt_and_link_matches_pinned_blob(self):
        count = 0
        for cell in self.book["cells"]:
            ref = cell["metadata"].get("original")
            if not ref:
                continue
            count += 1
            original = self.source(ref["file"])
            parser = SourceLines()
            markup = "".join(cell["source"])
            parser.feed(markup)
            self.assertIn('dir="ltr"', markup)
            self.assertEqual(list(parser.lines), list(range(ref["first"], ref["last"] + 1)))
            for line, text in parser.lines.items():
                self.assertEqual(text, original[line-1], (ref["file"], line))
            self.assertIn(f"{BASELINE}/{ref['file']}#L{ref['first']}-L{ref['last']}", ref["url"])
            self.assertIn(ref["focus"], parser.lines)
        self.assertGreaterEqual(count, 90)

    def test_coverage_of_registry_scenarios_goal_and_schema(self):
        registry = next(item.value for item in ast.parse("\n".join(self.source("inventory_tools.py"))).body
                        if isinstance(item, ast.Assign) and item.targets[0].id == "DESCRIPTIONS")
        tools = ast.literal_eval(registry)
        self.assertEqual(len(tools), 13)
        cards = self.content["cards"]
        self.assertTrue(set(tools) <= {card["title"] for card in cards if card["chapter"] == 2})
        for name in ("disruption", "anomaly", "consolidation", "budget", "injection"):
            self.assertTrue(any(card["chapter"] == 4 and card["title"].endswith(" · "+name) for card in cards))
        self.assertEqual(sum(card["chapter"] == 5 for card in cards), 9)
        tables = re.findall(r"^create table inventory\.(\w+)", "\n".join(self.source("migrations/01_inventory_stage_one.sql")), re.M)
        self.assertEqual(len(tables), 11)
        self.assertEqual(set(tables), {row[0] for row in BUILD["TABLES"]})
        fixtures = self.content["fixtures"]
        self.assertEqual([len(fixtures[key]) for key in ("products","suppliers","offers","messages")], [12,4,18,5])
        self.assertEqual(sum(product["count"] for product in fixtures["products"]), 2160)

    def test_all_questions_check_and_reveal_with_real_widget_callbacks(self):
        scope, output = self.code_namespace()
        self.assertIsNotNone(scope["widgets"])
        count = 0
        for tag, source in self.code_cells():
            if tag != "question":
                continue
            count += 1
            exec(compile(source, "<question>", "exec"), scope)
            panel = output[-1]
            controls, feedback = panel.children
            answer, check, reveal = controls.children
            spec = ast.parse(source).body[0].value
            _, choices, expected, explanation, excerpt = [ast.literal_eval(arg) for arg in spec.args]
            check.click()
            self.assertIn("לפני הבדיקה", feedback.value)
            answer.value = next(option for option in choices if option != expected) if choices else "לא יודע"
            check.click()
            self.assertIn("כדאי לנסות שוב", feedback.value)
            self.assertIn("background:#fff1c2", feedback.value)
            answer.value = expected
            check.click()
            self.assertIn("נכון.", feedback.value)
            reveal.click()
            self.assertIn(scope["escape"](explanation), feedback.value)
            scope["widgets"], old = None, scope["widgets"]
            exec(compile(source, "<question without widgets>", "exec"), scope)
            self.assertIn("<details>", output[-1].data)
            scope["widgets"] = old
        self.assertGreaterEqual(count, 10)

    def test_animation_steps_controls_and_exact_source(self):
        scope, output = self.code_namespace()
        source, = [source for tag, source in self.code_cells() if tag == "animation"]
        steps = ast.literal_eval(ast.parse(source).body[0].value.args[0])
        self.assertEqual(len(steps), 9)
        for _, _, location, (excerpt, first, highlight) in steps:
            filename, focus = location.rsplit(":", 1)
            lines = excerpt.splitlines()
            self.assertEqual(self.source(filename)[first-1:first-1+len(lines)], lines)
            self.assertEqual(int(focus), highlight)
        exec(compile(source, "<animation>", "exec"), scope)
        controls, slider, panel = output[-1].children
        back, play, advance = controls.children
        self.assertTrue(back.disabled)
        self.assertEqual((play.min, play.max, play.repeat), (0, 8, False))
        for index, (title, _, _, _) in enumerate(steps):
            self.assertIn(f"{index+1} / 9", panel.value)
            self.assertIn(title, panel.value)
            self.assertIn('dir="ltr"', panel.value)
            if index < 8:
                advance.click()
        self.assertTrue(advance.disabled)
        back.click()
        self.assertEqual(slider.value, 7)
        scope["widgets"] = None
        before = len(output)
        exec(compile(source, "<animation without widgets>", "exec"), scope)
        self.assertEqual(len(output)-before, 9)

    def test_safe_eoq_experiment_runs_original_pure_function(self):
        experiment, = [source for tag, source in self.code_cells() if tag == "experiment"]
        self.assertIn("\n".join(self.source("inventory_service.py")[46:52]), experiment)
        stdout = io.StringIO()
        with redirect_stdout(stdout):
            exec(compile(experiment, "<experiment>", "exec"), {})
        self.assertEqual(stdout.getvalue().splitlines(), ["100", "0"])


if __name__ == "__main__":
    unittest.main()
