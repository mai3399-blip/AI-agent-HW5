import ast
import json
import runpy
import unittest
from pathlib import Path


ACADEMY = Path(__file__).resolve().parents[1] / "academy"
ORIGINAL = runpy.run_path(str(ACADEMY / "source_map.py"))["original"]
STAGE4 = runpy.run_path(str(ACADEMY / "stage4.py"))


class StageFourTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.data = STAGE4["payload"](ORIGINAL)

    def test_scenario_prompts_and_modes_match_original(self):
        source = ast.parse(ORIGINAL("inventory_agent.py"))
        assignment = next(node for node in source.body if isinstance(node, ast.Assign)
                          and any(isinstance(target, ast.Name) and target.id == "SCENARIOS"
                                  for target in node.targets))
        self.assertEqual({entry[0]: (entry[4], entry[5]) for entry in self.data["scenarios"]},
                         ast.literal_eval(assignment.value))

    def test_operator_excerpts_are_real_notebook_cells_with_original_coordinates(self):
        notebook = ORIGINAL("inventory_agent_colab.ipynb")
        expected = {cell["metadata"]["tags"][0]: "".join(cell["source"]).rstrip("\n")
                    for cell in json.loads(notebook)["cells"] if cell["metadata"].get("tags")}
        file_lines = notebook.splitlines()
        for name, tag, *_, ref in self.data["controls"]:
            with self.subTest(control=name):
                location, (excerpt, first, focus) = ref
                self.assertEqual(excerpt, expected[tag])
                self.assertEqual("".join(json.loads(line.strip().rstrip(","))
                                         for line in file_lines[first - 1:first - 1 + len(excerpt.splitlines())])
                                 .rstrip("\n"), excerpt)
                self.assertIn(f":{focus} · ", location)
                self.assertGreaterEqual(focus, first)

    def test_source_passages_and_highlights_match_original(self):
        references = [self.data["guard"], *self.data["proof"]]
        for scenario in self.data["scenarios"]:
            references.extend(scenario[-1])
        for demonstration in self.data["reliability"]:
            references.extend(demonstration[-1])
        for location, (excerpt, first, focus) in references:
            with self.subTest(location=location):
                path, coordinate = location.split(" · ", 1)[0].split(":")
                lines = excerpt.splitlines()
                self.assertEqual(lines, ORIGINAL(path).splitlines()[first - 1:first - 1 + len(lines)])
                self.assertEqual(focus, int(coordinate))
                self.assertLess(focus, first + len(lines))
