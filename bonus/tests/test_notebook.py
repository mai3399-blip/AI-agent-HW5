"""Check the generated artifact without importing the assignment or using Colab."""

import ast
from contextlib import redirect_stdout
from html.parser import HTMLParser
import importlib.util
import io
import json
import re
from pathlib import Path
import unittest


ROOT = Path(__file__).resolve().parents[1]
SPEC = importlib.util.spec_from_file_location("bonus_build_academy", ROOT / "build_academy.py")
builder = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(builder)


class FrameParser(HTMLParser):
    def __init__(self):
        super().__init__()
        self.frames = []

    def handle_starttag(self, tag, attrs):
        if tag == "iframe":
            self.frames.append(dict(attrs))


class NotebookTests(unittest.TestCase):
    def setUp(self):
        self.book = json.loads((ROOT / "inventory_agent_academy.ipynb").read_text(encoding="utf-8"))
        self.cells = ["".join(c["source"]) for c in self.book["cells"] if c["cell_type"] == "code"]

    def test_generated_notebook_is_current_and_cleared(self):
        self.assertEqual(self.book, builder.build_notebook())
        for cell in self.book["cells"]:
            if cell["cell_type"] == "code":
                self.assertEqual(cell["outputs"], [])
                self.assertIsNone(cell["execution_count"])
                ast.parse("".join(cell["source"]))

    def test_frame_contains_complete_application_in_a_script_only_sandbox(self):
        tree = ast.parse(self.cells[0])
        attr = tree.body[-1].value.args[0].args[0]
        frame = FrameParser()
        frame.feed(ast.literal_eval(attr))
        self.assertEqual(len(frame.frames), 1)
        self.assertEqual(frame.frames[0]["sandbox"], "allow-scripts")
        self.assertEqual(frame.frames[0]["srcdoc"], builder.build_page())
        self.assertNotIn("src", frame.frames[0])
        self.assertNotIn("fetch(", frame.frames[0]["srcdoc"])
        self.assertNotIn("<script src=", frame.frames[0]["srcdoc"])
        self.assertNotRegex(frame.frames[0]["srcdoc"], r"(OPENAI_API_KEY|SUPABASE_KEY|supabase\.co)")

    def test_snapshot_matches_fixture_reference(self):
        page = builder.build_page()
        fixtures = json.loads(re.search(r"const Fixtures = (.*?);</script>", page)[1])
        self.assertEqual([len(fixtures[k]) for k in ("products", "suppliers", "offers", "messages")],
                         [12, 4, 18, 5])
        self.assertEqual((fixtures["day"], fixtures["deadline"], fixtures["budget"], fixtures["disruption_lead"]),
                         ("2026-03-01", "2026-03-15", 20000, 21))
        products = {p["sku"]: p for p in fixtures["products"]}
        self.assertTrue(all(p["count"] == 180 for p in products.values()))
        paper, pens = products["paper"], products["PEN-BLU"]
        self.assertEqual([paper[k] for k in ("stock", "daily", "safety", "cap")], [160, 20, 40, 1200])
        self.assertEqual((pens["total90"], pens["event"]["quantity"], pens["event"]["date"]),
                         (1983, 910, "2026-02-14"))
        self.assertEqual(pens["total90"] - pens["event"]["quantity"], 1073)

    def test_hebrew_markdown_fallback_is_rtl_and_code_is_ltr(self):
        for index in (0, 2):
            markdown = "".join(self.book["cells"][index]["source"])
            self.assertIn('<div dir="rtl" lang="he">', markdown)
            self.assertRegex(markdown, r"[\u0590-\u05ff]")
        fallback = "".join(self.book["cells"][2]["source"])
        self.assertIn('<pre dir="ltr"', fallback)
        self.assertIn('EOQ = √(2 × D × S ÷ H)', fallback)

    def test_manual_fallback_executes_and_matches_reference(self):
        stream = io.StringIO()
        with redirect_stdout(stream):
            exec(compile(self.cells[1], "manual lesson", "exec"), {})
        self.assertIn("EOQ תיאורטי: 100.00 יחידות", stream.getvalue())
        self.assertIn("120 |", stream.getvalue())


if __name__ == "__main__":
    unittest.main()
