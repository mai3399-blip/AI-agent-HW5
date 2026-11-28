"""Verify cleared notebook, immutable source mapping, and curriculum coverage."""

import ast
from html.parser import HTMLParser
import json
from pathlib import Path
import re
import runpy
import subprocess
import unittest

ROOT = Path(__file__).resolve().parents[1]
BUILD = runpy.run_path(str(ROOT / "build_academy.py"))
BASELINE = "72198544941cfc6befe877170e667f71c4712556"


class FrameParser(HTMLParser):
    def __init__(self):
        super().__init__()
        self.frames = []

    def handle_starttag(self, tag, attributes):
        if tag == "iframe":
            self.frames.append(dict(attributes))


class AcademyTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.content = BUILD["load_content"]()
        cls.notebook = json.loads((ROOT / "inventory_agent_academy.ipynb").read_text(encoding="utf-8"))

    def test_notebook_and_traceability_outputs_are_current(self):
        self.assertEqual(self.notebook, BUILD["build_notebook"](self.content))
        self.assertEqual((ROOT / "learning_objectives.md").read_text(encoding="utf-8"),
                         BUILD["build_matrix"](self.content))

    def test_inline_notebook_is_cleared_and_offline(self):
        cells = [cell for cell in self.notebook["cells"] if cell["cell_type"] == "code"]
        self.assertEqual(len(cells), 1)
        cell, = cells
        self.assertEqual(cell["outputs"], [])
        self.assertIsNone(cell["execution_count"])
        source = "".join(cell["source"])
        tree = ast.parse(source)
        self.assertEqual(tree.body[0].module, "IPython.display")
        self.assertEqual(len(tree.body), 2)
        iframe = ast.literal_eval(tree.body[1].value.args[0].args[0])
        parser = FrameParser()
        parser.feed(iframe)
        frame, = parser.frames
        self.assertNotIn("src", frame)
        self.assertEqual(frame["sandbox"], "allow-scripts")
        self.assertEqual(frame["srcdoc"], BUILD["build_page"](self.content))
        self.assertNotRegex(frame["srcdoc"], r"<script\s+src|\bfetch\(|XMLHttpRequest|\bWebSocket\(")
        self.assertNotRegex(source, r"sk-(?:proj-)?[A-Za-z0-9_-]{20,}|sb_secret_[\w-]{12,}|postgres(?:ql)?://\S+@|PRIVATE KEY")

    def test_actual_excerpts_match_pinned_blobs_and_locations(self):
        references = [ref for card in self.content["cards"] for ref in card["sources"]]
        references.extend(ref for _, _, ref in self.content["loop"])
        files = {ref["file"] for ref in references}
        baseline = {
            path: subprocess.check_output(["git", "show", f"{BASELINE}:{path}"], cwd=ROOT.parent)
            .decode("utf-8-sig").splitlines()
            for path in files
        }
        self.assertGreaterEqual(len(references), 70)
        for ref in references:
            with self.subTest(file=ref["file"], first=ref["first"], focus=ref["focus"]):
                start = ref["start"] - 1
                self.assertEqual(ref["lines"], baseline[ref["file"]][start:start + len(ref["lines"])])
                self.assertIn(f"/{BASELINE}/{ref['file']}#L{ref['first']}-L{ref['last']}", ref["url"])
                self.assertTrue(ref["lines"][ref["focus"] - ref["start"]].strip())

    def test_all_chapters_tools_and_instructor_goals_have_refs_and_questions(self):
        cards = self.content["cards"]
        self.assertEqual(sorted({card["chapter"] for card in cards}), list(range(6)))
        originals = subprocess.check_output(["git", "show", f"{BASELINE}:inventory_tools.py"],
                                            cwd=ROOT.parent).decode("utf-8-sig")
        registry = next(node.value for node in ast.parse(originals).body
                        if isinstance(node, ast.Assign) and node.targets[0].id == "DESCRIPTIONS")
        names = ast.literal_eval(registry)
        self.assertEqual({card["title"] for card in cards if card["chapter"] == 2} & set(names), set(names))
        self.assertEqual(len(names), 13)
        self.assertEqual(sum(card["chapter"] == 5 for card in cards), 9)
        self.assertEqual(len(self.content["loop"]), 6)
        self.assertEqual({row[0] for row in self.content["exercises"]}, set(range(6)))
        for card in cards:
            self.assertTrue(all(card[field] for field in ("body", "requirement", "calls", "question", "answer", "sources")))

    def test_data_overview_counts_and_examples(self):
        fixtures = self.content["fixtures"]
        self.assertEqual([len(fixtures[key]) for key in ("products","suppliers","offers","messages")], [12,4,18,5])
        self.assertEqual((fixtures["budget"], fixtures["day"], fixtures["deadline"]), (20000,"2026-03-01","2026-03-15"))
        self.assertTrue(all(product["count"] == 180 for product in fixtures["products"]))
        paper, pens = fixtures["products"][:2]
        self.assertEqual((paper["stock"], paper["safety"], paper["daily"], paper["cap"]), (160,40,20,1200))
        self.assertEqual(pens["event"]["quantity"], 910)

    def test_rtl_fallback_covers_entire_curriculum(self):
        fallback = "".join(self.notebook["cells"][2]["source"])
        self.assertIn('<div dir="rtl" lang="he">', fallback)
        self.assertIn('<pre dir="ltr"', fallback)
        for card in self.content["cards"]:
            self.assertIn(card["title"], fallback)
        self.assertEqual(len(re.findall(r"<h3>", fallback)), 6)


if __name__ == "__main__":
    unittest.main()
