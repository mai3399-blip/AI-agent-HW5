"""Generate the offline Colab academy, its source map, and the traceability matrix."""

import argparse
from html import escape
import json
from pathlib import Path
import runpy

ROOT = Path(__file__).resolve().parent
DEST = ROOT / "inventory_agent_academy.ipynb"
MATRIX = ROOT / "learning_objectives.md"


def load_content():
    sources = ROOT / "academy"
    load = runpy.run_path(str(sources / "source_map.py"))
    extract = runpy.run_path(str(sources / "fixtures.py"))["fixture_snapshot"]
    content = load["curriculum"](ROOT)
    content["fixtures"] = extract(load["original"](load["FILES"]["sql"]))
    return content


def build_page(content=None):
    if content is None:
        content = load_content()
    data = json.dumps(content, ensure_ascii=False).replace("<", "\\u003c")
    page = (ROOT / "academy" / "prototype.html").read_text(encoding="utf-8-sig")
    script = (ROOT / "academy" / "ui.js").read_text(encoding="utf-8-sig")
    if "</script" in script.lower():
        raise ValueError("Unsafe inline script")
    return page.replace("/*__DATA__*/", data).replace("/*__UI__*/", script)


def markdown(source):
    return {"cell_type": "markdown", "metadata": {}, "source": source.splitlines(keepends=True)}


def build_notebook(content=None):
    if content is None:
        content = load_content()
    intro = """<div dir="rtl" lang="he">
<h1>האקדמיה לסוכן המלאי</h1>
<p>הפעילו את התא ״פתיחת האקדמיה״. התחילו בהסבר המטלה או עברו ישירות לפרק לפי מספר הפרומפט. אפשר לחפש לפי מושג או שם פונקציה ב״איפה זה נמצא בקוד?״.</p>
<p>כל ההפעלות כאן הן מקומיות. לקישורים לקוד המקורי ב־GitHub נדרש חיבור נפרד, והקטעים עצמם זמינים גם בתוך המחברת.</p>
</div>"""
    frame = (
        '<iframe title="האקדמיה לסוכן המלאי" sandbox="allow-scripts" '
        'style="width:100%;height:960px;border:0;border-radius:12px" '
        f'srcdoc="{escape(build_page(content), quote=True)}"></iframe>'
    )
    code = {"cell_type": "code", "metadata": {"cellView": "form"}, "execution_count": None, "outputs": [],
            "source": ['#@title פתיחת האקדמיה\n', 'from IPython.display import HTML, display\n',
                       f'display(HTML({frame!r}))']}
    fallback = ['<div dir="rtl" lang="he"><h2>קריאה ידנית אם הממשק אינו מופיע</h2>']
    for number, (title, _, introduction) in enumerate(content["chapters"]):
        fallback.append(f"<h3>{number} · {escape(title)}</h3><p>{escape(introduction)}</p>")
        for card in (card for card in content["cards"] if card["chapter"] == number):
            ref = card["sources"][0]
            focus = escape(ref["lines"][ref["focus"] - ref["start"]])
            fallback.append(f'<details><summary>{escape(card["title"])}</summary><p>{escape(card["body"])}</p>'
                            f'<p>{escape(card["question"])}</p><p>{escape(card["answer"])}</p>'
                            f'<p dir="ltr">{escape(ref["file"])}:{ref["focus"]}</p>'
                            f'<pre dir="ltr" style="text-align:left"><code>{focus}</code></pre></details>')
    fallback.append("</div>")
    return {"cells": [markdown(intro), code, markdown("\n".join(fallback))],
            "metadata": {"colab": {"name": DEST.name},
                         "kernelspec": {"display_name": "Python 3", "language": "python", "name": "python3"},
                         "language_info": {"name": "python"}},
            "nbformat": 4, "nbformat_minor": 4}


def build_matrix(content):
    def field(value):
        return value.replace("|", "&#124;").replace("\n", " ")

    rows = ["# מיפוי דרישות המטלה", "", "כל שורה מציינת שיעור, מקור מקורי, מה צריך להסביר ושאלת תרגול. ההסברים והתרגול במחברת בעברית.", "",
            "| פרק ונושא | דרישה | מקור | הסבר | שאלת תרגול |", "| --- | --- | --- | --- | --- |"]
    for card in content["cards"]:
        links = ", ".join(f'[{ref["file"]}:{ref["first"]}–{ref["last"]}]({ref["url"]})' for ref in card["sources"])
        rows.append("| " + " | ".join(map(field, [
            f'{card["chapter"]} · {card["title"]}', card["requirement"], links, card["answer"], card["question"]
        ])) + " |")
    return "\n".join(rows) + "\n"


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--check", action="store_true")
    parser.add_argument("--html", type=Path, help="Export inline page for local browser tests")
    args = parser.parse_args()
    content = load_content()
    if args.html is not None:
        args.html.write_text(build_page(content), encoding="utf-8")
        return
    outputs = {DEST: json.dumps(build_notebook(content), indent=2, ensure_ascii=False) + "\n",
               MATRIX: build_matrix(content)}
    for path, generated in outputs.items():
        if args.check:
            if path.read_text(encoding="utf-8") != generated:
                raise SystemExit(f"Out of date: {path.name}")
        else:
            path.write_text(generated, encoding="utf-8")


if __name__ == "__main__":
    main()
