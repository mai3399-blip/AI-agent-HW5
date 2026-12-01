"""Source exactness, retrieval, model request policy and notebook callback."""

import ast
from pathlib import Path
import re
import runpy
import unittest
from unittest.mock import patch
from urllib.error import HTTPError, URLError

ROOT = Path(__file__).resolve().parents[1]
BUILD = runpy.run_path(str(ROOT / "build_academy.py"))
TUTOR = runpy.run_path(str(ROOT / "academy" / "tutor.py"))


class TutorTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.content = BUILD["load_content"]()
        cls.sources = BUILD["knowledge_base"](cls.content)

    def test_full_original_repository_and_nine_pages_are_embedded(self):
        baseline = runpy.run_path(str(ROOT / "academy" / "source_map.py"))
        original_paths = [name for name in self.sources if not name.startswith(("bonus/", "student-instructions.pdf"))]
        self.assertEqual(len(original_paths), 21)
        for path in original_paths:
            self.assertEqual(self.sources[path], baseline["original"](path))
        for i in range(1, 10):
            self.assertIn(f"student-instructions.pdf · עמוד {i}", self.sources)
        self.assertIn("PROMPT 3 - COPY AND PASTE EXACTLY", self.sources["student-instructions.pdf · עמוד 5"])
        self.assertIn("מה אנחנו בכלל בונים", self.sources["bonus/academy/foundation.json"])
        for text in self.sources.values():
            self.assertNotRegex(text, r"sk-(?:proj-)?[A-Za-z0-9_-]{20,}|sb_secret_[\w-]{12,}")

    def make_tutor(self, request, **secrets):
        return TUTOR["PrivateTutor"](self.sources, secret=lambda name: secrets.get(name, ""), request=request)

    def test_exact_passages_from_code_sql_and_prompt(self):
        index = TUTOR["SourceIndex"](self.sources)
        selected = index.relevant("מה קורה כאן?", {"file": "inventory_agent.py", "line": 127})
        self.assertEqual(selected[0]["file"], "inventory_agent.py")
        self.assertIn("bound_model.invoke", selected[0]["text"])
        self.assertEqual(selected[0]["first"], 119)
        self.assertTrue(any("inventory_create_draft" in s["text"] for s in
                            index.relevant("איפה בודקים תקציב של הזמנה?", {})))
        prompt = index.relevant("מה ביקשו בפרומפט השני?", {})
        self.assertTrue(any("עמוד 4" in s["file"] for s in prompt))
        self.assertLessEqual(sum(len(s["text"]) for s in prompt), 9500)

    def test_mock_model_context_followup_references_and_reset(self):
        key = "fixture-key-not-a-credential"
        calls = []

        def request(method, endpoint, credential, payload=None):
            calls.append((method, endpoint, credential, payload))
            if method == "GET":
                return {"id": "model-fixture"}
            return {"output": [{"type": "message", "content": [
                {"type": "output_text", "text": "תשובה בעברית [S1]"}]}]}

        tutor = self.make_tutor(request, OPENAI_API_KEY=key, OPENAI_MODEL="model-fixture")
        self.assertEqual(calls, [])
        context = {"chapter": "בניית הסוכן", "lesson": "לולאה", "file": "inventory_agent.py", "line": 127,
                   "ignored": "do not pass arbitrary context"}
        result = tutor.handle("ask", "מה עושה שורה 127?", context)
        self.assertEqual(result["sources"][0]["file"], "inventory_agent.py")
        self.assertEqual([c[:2] for c in calls], [("GET", "models/model-fixture"), ("POST", "responses")])
        payload = calls[-1][3]
        self.assertFalse(payload["store"])
        self.assertNotIn("tools", payload)
        self.assertNotIn(key, str(payload))
        self.assertNotIn("do not pass", str(payload))
        self.assertIn("בלתי מהימן", payload["instructions"])
        tutor.handle("ask", "אפשר להסביר בפשטות?", {"chapter": "בניית הסוכן"})
        self.assertEqual(len(calls[-1][3]["input"]), 3)
        self.assertIn("inventory_agent.py", calls[-1][3]["input"][-1]["content"])
        self.assertEqual(tutor.handle("reset"), {"reset": True})
        tutor.handle("ask", "מה זה RPC?")
        self.assertEqual(len(calls[-1][3]["input"]), 1)
        self.assertEqual(sum(call[0] == "GET" for call in calls), 1)

    def test_errors_and_credentials_never_leave_runtime(self):
        def forbidden(*args):
            self.fail("must not call the model")
        tutor = self.make_tutor(forbidden)
        self.assertIn("Colab Secrets", tutor.handle("ask", "מה זה RPC?")["error"])
        self.assertIn("לא מוכרת", tutor.handle("write")["error"])
        invalid = self.make_tutor(forbidden, OPENAI_API_KEY="fixture", OPENAI_MODEL="../unsafe")
        self.assertIn("אינו מזהה", invalid.handle("ask", "שאלה")["error"])
        def failure(*args):
            raise RuntimeError("SECRET_DIAGNOSTIC_MUST_NOT_ESCAPE")
        unavailable = self.make_tutor(failure, OPENAI_API_KEY="fixture", OPENAI_MODEL="model-fixture")
        self.assertNotIn("SECRET_DIAGNOSTIC", str(unavailable.handle("ask", "שאלה")))
        request = TUTOR["openai_request"]
        for failure, marker in [(HTTPError("https://example.com", 429, "private", {}, None), "מכסת"),
                                (HTTPError("https://example.com", 404, "private", {}, None), "אינו זמין"),
                                (URLError("private"), "להתחבר")]:
            with patch.dict(request.__globals__, {"build_opener": lambda *_: self.failing_opener(failure)}):
                with self.assertRaisesRegex(TUTOR["TutorError"], marker):
                    request("GET", "models/test", "fixture")

    @staticmethod
    def failing_opener(error):
        class Opener:
            def open(self, request, timeout):
                raise error
        return Opener()

    def test_generated_callback_uses_json_and_launches_without_access(self):
        book = BUILD["build_notebook"](self.content)
        source = "".join(book["cells"][1]["source"])
        tree = ast.parse(source)
        self.assertIn("inventory_academy.tutor", source)
        self.assertFalse(book["cells"][1]["outputs"])
        self.assertIsNone(book["cells"][1]["execution_count"])
        self.assertTrue(repr(self.sources["inventory_agent.py"][:80]) not in source)
        self.assertEqual(tree.body[-1].value.func.id, "display")
        self.assertIn("invokeFunction", BUILD["build_host"](self.content))
        scope = {"__name__": "__main__"}
        with patch("IPython.display.display") as display:
            exec(compile(tree, "<generated launcher>", "exec"), scope)
        self.assertEqual(display.call_count, 1)
        tutor = scope["_academy_tutor"]
        tutor.secret = lambda _: ""
        result = scope["_academy_callback"]("ask", "האם זה עובד?")
        self.assertIn("Colab Secrets", result.data["error"])


if __name__ == "__main__":
    unittest.main()
