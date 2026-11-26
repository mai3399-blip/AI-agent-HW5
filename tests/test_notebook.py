from pathlib import Path
import subprocess
import sys


ROOT = Path(__file__).resolve().parents[1]


def test_generated_notebook_and_scripted_graph(tmp_path):
    subprocess.run([sys.executable, "-I", str(ROOT / "build_notebook.py"), "--check"], check=True, cwd=tmp_path)
    subprocess.run([sys.executable, "-I", str(ROOT / "tests/notebook_probe.py"),
                    str(ROOT / "inventory_agent_colab.ipynb")], check=True, cwd=tmp_path)
