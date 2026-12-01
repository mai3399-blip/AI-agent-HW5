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
        cls.artifact = json.loads((ROOT / "inventory_agent_academy.ipynb").read_text(encoding="utf-8"))
        cls.book = BUILD["build_lesson_cells"](cls.content)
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
        nbformat.validate(nbformat.from_dict(self.artifact))
        self.assertEqual(self.artifact, BUILD["build_notebook"](self.content))
        self.assertEqual((ROOT / "learning_objectives.md").read_text(encoding="utf-8"), BUILD["build_matrix"](self.content))

    def test_launcher_is_single_cleared_form_with_exact_browser_page(self):
        cell, = [cell for cell in self.artifact["cells"] if cell["cell_type"] == "code"]
        self.assertEqual(cell["metadata"]["cellView"], "form")
        self.assertEqual(cell["outputs"], [])
        self.assertIsNone(cell["execution_count"])
        tree = ast.parse("".join(cell["source"]))
        self.assertEqual(len(tree.body), 2)
        self.assertEqual(tree.body[0].module, "IPython.display")
        class Frame(HTMLParser):
            page = None
            def handle_starttag(self, tag, attrs):
                if tag == "iframe":
                    self.page = dict(attrs)["srcdoc"]
        frame = Frame()
        frame.feed(ast.literal_eval(tree.body[1].value.args[0].args[0]))
        self.assertEqual(frame.page, BUILD["build_page"](self.content))
        self.assertNotRegex(frame.page, r"<script\s+src=|fetch\(|XMLHttpRequest|sk-(?:proj-)?[A-Za-z0-9_-]{20,}|sb_secret_[\w-]{12,}")

    def test_guided_path_keeps_all_activities_and_test_excerpts(self):
        chapters = BUILD["browser_lessons"](self.content)
        self.assertEqual([len(chapter["sections"]) for chapter in chapters], [4, 6, 6, 5, 6, 4])
        activities = []
        for chapter in chapters:
            for section in chapter["sections"]:
                activities.extend(section["blocks"])
                for part in section["parts"]:
                    activities.extend(part["blocks"])
        for name, count in {"tool_lesson": 13, "scenario_lesson": 5, "review_check": 9, "test_lab": 4}.items():
            self.assertEqual(sum(item["kind"] == name for item in activities), count)
        cases = [case for item in activities if item["kind"] == "test_lab" for case in item["args"][1]]
        self.assertEqual(len(cases), 15)
        for name, _, _, _, location, (text, first, highlight), _, _ in cases:
            path, _, focus = location.split(" · ", 1)[0].rpartition(":")
            self.assertEqual(highlight, int(focus))
            lines = text.splitlines()
            self.assertEqual(lines, self.source(path)[first - 1:first - 1 + len(lines)], name)

    def test_chapters_in_order_and_no_stored_data_or_app(self):
        chapters = [cell["metadata"]["chapter_heading"] for cell in self.book["cells"]
                    if "chapter_heading" in cell["metadata"]]
        self.assertEqual(chapters, list(range(6)))
        all_source = "\n".join("".join(cell["source"]) for cell in self.book["cells"])
        self.assertNotRegex(all_source, r"<iframe|<script|srcdoc|sk-(?:proj-)?[A-Za-z0-9_-]{20,}|sb_secret_[\w-]{12,}|postgres(?:ql)?://\S+@|PRIVATE KEY")
        self.assertNotRegex(all_source, r"שאלת מרצה|המרצה ביקש|המרצה דרש|מה המרצה מצפה שנדע")
        self.assertGreaterEqual(all_source.count('dir="rtl"'), 50)
        self.assertGreaterEqual(all_source.count('dir="ltr"'), 50)
        for cell in self.book["cells"]:
            if cell["cell_type"] == "code":
                self.assertEqual(cell["outputs"], [])
                self.assertIsNone(cell["execution_count"])
                self.assertEqual(cell["metadata"]["cellView"], "form")
                self.assertTrue(cell["metadata"]["jupyter"]["source_hidden"])
                self.assertIn('{ display-mode: "form" }', cell["source"][0])

    def test_executable_cells_only_import_local_display_and_maths(self):
        allowed = {"html", "IPython.display", "ipywidgets", "decimal", "datetime", "re"}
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
        for _, _, location, (excerpt, first, highlight), *_ in steps:
            filename, focus = location.split(" · ", 1)[0].rsplit(":", 1)
            lines = excerpt.splitlines()
            self.assertEqual(self.source(filename)[first-1:first-1+len(lines)], lines)
            self.assertEqual(int(focus), highlight)
        exec(compile(source, "<animation>", "exec"), scope)
        controls, slider, panel = output[-1].children
        back, play, advance, restart = controls.children
        self.assertTrue(back.disabled)
        self.assertEqual((play.min, play.max, play.repeat), (0, 8, False))
        for index, (title, _, _, _, active, incoming, outgoing, next_step) in enumerate(steps):
            self.assertIn(f"{index+1}/9", panel.value)
            self.assertIn(title, panel.value)
            self.assertIn('dir="ltr"', panel.value)
            self.assertRegex(panel.value, rf'aria-current="step"[^>]+>{active}<')
            for value in (incoming, outgoing, next_step):
                self.assertIn(scope["escape"](value), panel.value)
            if index < 8:
                advance.click()
        self.assertTrue(advance.disabled)
        back.click()
        self.assertEqual(slider.value, 7)
        play.playing = True
        restart.click()
        self.assertEqual(slider.value, 0)
        self.assertFalse(play.playing)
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

    def interactive_cells(self, tag):
        return [source for label, source in self.code_cells() if label == tag]

    def test_data_filters_visit_real_paper_and_pen_records(self):
        scope, output = self.code_namespace()
        source, = self.interactive_cells("data-explorer")
        exec(source, scope)
        filter_bar, panel = output[-1].children
        product, supplier, window, scenario = [column.children[1] for column in filter_bar.children]
        self.assertEqual(len(product.options), 12)
        self.assertIn("160", panel.value)
        self.assertIn("5.60", panel.value)
        self.assertIn("21 ימים", panel.value)
        supplier.value = "west"
        self.assertNotIn("North Office", panel.value)
        self.assertIn("5.60", panel.value)
        supplier.value = "all"
        product.value = "PEN-BLU"
        scenario.value = "anomaly"
        self.assertIn("2026-02-14", panel.value)
        self.assertIn("910", panel.value)
        window.value = 7
        self.assertNotIn("2026-02-14", panel.value)
        scenario.value = "disruption"
        self.assertIn("המוצר אינו פעיל", panel.value)

    def test_diagrams_select_nodes_and_show_links_and_code(self):
        scope, output = self.code_namespace()
        architecture, = self.interactive_cells("architecture")
        exec(architecture, scope)
        _, buttons, panel = output[-2].children
        self.assertEqual(len(buttons.children), 5)
        for button in buttons.children:
            button.click()
            self.assertIn('aria-current="step"', panel.value)
            self.assertIn("למה צריך אותו", panel.value)
        controls, slider, journey = output[-1].children
        controls.children[2].click()
        self.assertEqual(slider.value, 1)
        self.assertIn("הגרף מעביר", journey.value)
        database, = self.interactive_cells("database-map")
        exec(database, scope)
        _, buttons, panel = output[-1].children
        self.assertEqual(len(buttons.children), 11)
        for button in buttons.children:
            button.click()
            self.assertIn("ראשי", panel.value)
            self.assertIn(f"inventory.{button.description}", panel.value)
        self.assertIn("demo_state", panel.value)
        source, = self.interactive_cells("schema-map")
        exec(source, scope)
        _, buttons, panel = output[-1].children
        self.assertEqual([button.description for button in buttons.children],
                         ["inventory", "inventory_checkpoints"])
        self.assertIn("האזור העסקי", panel.value)
        buttons.children[1].click()
        self.assertIn("האזור ששומר שיחות", panel.value)
        self.assertIn("02_inventory_checkpoints.sql:3", panel.value)

    def test_every_tool_and_scenario_has_working_steps(self):
        scope, output = self.code_namespace()
        for tag, count, required in (
            ("tool-study", 13, ("מה מובטח?", "<details>")),
            ("scenario-study", 5, ("5 · אימות ומגבלות", "<pre")),
        ):
            sources = self.interactive_cells(tag)
            self.assertEqual(len(sources), count)
            for source in sources:
                exec(source, scope)
                _, buttons, panel = output[-1].children
                for button in buttons.children:
                    button.click()
                    self.assertTrue(panel.value)
                self.assertEqual(buttons.children[-1].description, required[0])
                self.assertIn(required[1], panel.value)
        source, = self.interactive_cells("demand-preview")
        exec(source, scope)
        _, buttons, panel = output[-1].children
        self.assertIn("22.0333", panel.value)
        buttons.children[1].click()
        self.assertIn("11.9222", panel.value)
        self.assertIn('>90<', panel.value)

    def test_guided_code_and_local_experiment_outcomes(self):
        scope, output = self.code_namespace()
        guides = self.interactive_cells("guided-code")
        self.assertGreaterEqual(len(guides), 20)
        for source in guides:
            exec(source, scope)
            _, control, panel = output[-1].children
            if hasattr(control, "options"):
                for _, option in control.options:
                    control.value = option
                    self.assertIn("מה זה מבטיח", panel.value)
            else:
                self.assertEqual(len(control.children), 6)
                control.children[3].click()
                self.assertIn("דוחה ביקוש יומי שלילי", panel.value)
                self.assertIn("background:#fff1c2", panel.value)
        for source, value, text in zip(self.interactive_cells("local-lab"),
                                       (-5, 710, 8500, 185, 3),
                                       ("שלילי", "אריזות", "השנייה עוברת", "נדחית", "2026-03-04"), strict=True):
            exec(source, scope)
            controls, panel = output[-1].children
            controls.children[1 if text == "השנייה עוברת" else 0].children[1].value = value
            self.assertIn(text, panel.value)

    def test_all_interactive_source_references_are_exact(self):
        def inspect(value):
            if isinstance(value, dict):
                for item in value.values():
                    inspect(item)
            if not isinstance(value, (tuple, list)):
                return
            for index, item in enumerate(value[:-1]):
                following = value[index+1]
                match = re.match(r"^(.+\.(?:py|sql|ipynb|md|txt)):(\d+) · ", item) if isinstance(item, str) else None
                if match and isinstance(following, tuple) and len(following) == 3:
                    excerpt, first, focus = following
                    lines = excerpt.splitlines()
                    self.assertEqual(int(match[2]), focus)
                    self.assertEqual(lines, self.source(match[1])[first-1:first-1+len(lines)])
            for item in value:
                inspect(item)
        for tag, source in self.code_cells():
            if tag not in {"setup", "experiment"}:
                arguments = ast.parse(source).body[0].value.args
                inspect(tuple(ast.literal_eval(argument) for argument in arguments))


if __name__ == "__main__":
    unittest.main()
