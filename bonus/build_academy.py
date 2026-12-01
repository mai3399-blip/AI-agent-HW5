"""Build a sequential, offline Colab lesson from the original assignment blobs."""

import argparse
import ast
import base64
from html import escape
import json
from pathlib import Path
import re
import runpy
import subprocess
import zlib

ROOT = Path(__file__).resolve().parent
DEST = ROOT / "inventory_agent_academy.ipynb"
MATRIX = ROOT / "learning_objectives.md"
LESSON = runpy.run_path(str(ROOT / "academy" / "seminar.py"))
INTERACTIVE = runpy.run_path(str(ROOT / "academy" / "interactive_content.py"))
TUTOR = runpy.run_path(str(ROOT / "academy" / "tutoring.py"))
VISUAL = runpy.run_path(str(ROOT / "academy" / "visual.py"))
TABLES = LESSON["TABLES"]
EXTRA_REFS = [
    ("sql", "inventory · הסכימה העסקית", 1, 1, 1),
    ("cp", "inventory_checkpoints · יצירת סכימה", 3, 6, 3),
    *[("sql", f"inventory.{name}", first, last, first) for name, _, _, first, last in TABLES],
    ("sql", "inventory.reset_demo · טווח האיפוס", 89, 107, 99),
    ("sql", "inventory.reset_demo · ספקים ומוצרים", 109, 126, 114),
    ("sql", "inventory.reset_demo · הצעות והנחות", 127, 141, 137),
    ("sql", "inventory.reset_demo · מוצרים פעילים והרצה", 154, 169, 160),
    ("sql", "inventory.advance_clock", 173, 183, 179),
    ("svc", "InventoryService._rpc", 191, 211, 193),
    ("svc", "rounded", 111, 114, 113),
    ("svc", "money", 39, 41, 40),
    ("agent", "build_graph · bind_tools", 117, 119, 119),
    ("agent", "new_thread_id", 55, 58, 58),
    ("agent", "run_turn · התחלת גרף עם הודעת המשתמש", 191, 201, 192),
    ("agent", "build_graph · מעבר לפי קריאת כלי", 162, 168, 166),
    ("agent", "build_graph · חזרה לכלי או למודל", 162, 168, 167),
    ("agent", "build_graph · בדיקה לפני הפעלת הכלי", 155, 160, 156),
    ("probe", "ScriptedModel.invoke", 64, 77, 75),
    ("builder", "build · תאי מפעיל", 208, 228, 215),
    ("notebookTests", "test_generated_notebook_and_scripted_graph", 9, 12, 9),
    ("checkpointChecks", "sanity_checkpoints · בדיקות אחסון", 1, 18, 1),
    ("unit", "test_all_tools_reject_unexpected_top_level_fields", 177, 188, 177),
    ("pg", "test_concurrent_budget_enforcement · המתנה ודחייה", 155, 168, 165),
]
TOKEN = re.compile(
    r"""("(?:\\.|[^"\\])*"|'(?:\\.|[^'\\])*'|(?:\#|--).*|\b(?:create|table|schema|primary|foreign|"""
    r"""key|references|check|not|null|select|from|where|return|if|else|then|with|raise|update|"""
    r"""insert|grant|revoke|def|class|for|in|False|True|None)\b)""", re.IGNORECASE,
)


def load_content():
    sources = ROOT / "academy"
    load = runpy.run_path(str(sources / "source_map.py"))
    extract = runpy.run_path(str(sources / "fixtures.py"))["fixture_snapshot"]
    keys = {path: key for key, path in load["FILES"].items()}
    tests = [(keys[path], name, first, last, focus)
             for cases in TUTOR["TESTS"].values()
             for name, _, _, _, path, first, last, focus, _ in cases]
    content = load["curriculum"](ROOT, [*EXTRA_REFS, *tests])
    content["fixtures"] = extract(load["original"](load["FILES"]["sql"]))
    return content


def markdown(source, **metadata):
    return {"cell_type": "markdown", "metadata": metadata, "source": source.splitlines(keepends=True)}


def code(source, tag):
    lines = source.splitlines(keepends=True)
    if not lines[0].startswith("#@title "):
        raise ValueError("An educational cell needs a visible form title")
    lines[0] = lines[0].rstrip("\r\n") + ' { display-mode: "form" }\n'
    return {"cell_type": "code", "metadata": {"tags": [tag], "cellView": "form",
            "jupyter": {"source_hidden": True}}, "source": lines,
            "outputs": [], "execution_count": None}


def rtl(text):
    return VISUAL["tutor_panel"]("\n" + text + "\n")


def paragraph(text):
    return f"<p>{escape(text)}</p>"


def ltr(value):
    return f'<bdi dir="ltr"><code>{escape(str(value))}</code></bdi>'


def table(headings, rows):
    return VISUAL["tutor_table"](headings, rows, raw=True)


def syllabus():
    items = "".join(f'<li><a href="#academy-{number}">{escape(title)}</a></li>'
                    for number, (title, _) in enumerate(LESSON["CHAPTER_INTROS"]))
    hero = rtl(VISUAL["tutor_label"]("מעבדת קוד · סוכן המלאי") +
               VISUAL["tutor_title"]("מה אנחנו בונים?", 1) +
               paragraph("מישהי מבקשת לחדש מלאי נייר, אבל הספק הקבוע מאחר. נבדוק מה הסוכן יודע, "
                         "איזה כלי הוא בוחר ואיך הקוד שומר שההזמנה תישאר בגבולות התקציב.") +
               '<div style="background:#e5f5ef;border-radius:12px;padding:12px 16px">'
               '<strong>מתחילות כאן</strong><br>ב־Colab בחרי <bdi dir="ltr">Runtime → Run all</bdi> פעם אחת. '
               'כשהפעילויות מופיעות, חזרי לכאן ובחרי פרק. אפשר גם להפעיל רק את תא האתחול ואת הפעילות שמעניינת אותך.'
               '</div><p>קטעים עם שם קובץ ומספרי שורות הם הקוד המקורי. תאי הפעילויות נפתחים במצב תצוגה. '
               'אפשר לקרוא את ההסברים גם בלי להריץ דבר.</p>')
    return markdown(hero + "\n\n" + rtl(
        VISUAL["tutor_title"]("מסלול הלימוד", 2) + '<ol start="0">' + items + "</ol>"))


def highlight(text):
    parts = []
    end = 0
    for match in TOKEN.finditer(text):
        parts.append(escape(text[end:match.start()]))
        token = match.group()
        color = "#73541c" if token.startswith(("#", "--")) else "#98391d" if token[0] in "\"'" else "#244fb1"
        parts.append(f'<span style="color:{color}">{escape(token)}</span>')
        end = match.end()
    parts.append(escape(text[end:]))
    return "".join(parts)


def raw_ref(ref):
    start = ref["first"] - ref["start"]
    count = ref["last"] - ref["first"] + 1
    return "\n".join(ref["lines"][start:start + count]), ref["first"], ref["focus"]


def location(ref):
    return f'{ref["file"]}:{ref["focus"]} · {ref["symbol"]}'


def interaction(title, tag, function, *arguments):
    return code(f"#@title {title}\n{function}({', '.join(map(repr, arguments))})\n", tag)


def local_lab(title, kind, fields, facts, explanation, ref):
    return interaction(title, "local-lab", "local_experiment", kind, fields, facts,
                       explanation, location(ref), raw_ref(ref))


def data_with_messages(fixtures):
    scope = {"disruption": ["paper"], "anomaly": ["PEN-BLU"],
             "consolidation": ["PEN-BLU", "notebooks", "markers"], "budget": ["toner", "chairs"],
             "injection": ["paper"]}
    active = {**scope, "budget": [product["sku"] for product in fixtures["products"]]}
    return {**fixtures, "active_skus": active, "messages": [
        {**message, "skus": scope[message["scenario"]], "he": INTERACTIVE["MESSAGE_HELP"][message["scenario"]]}
        for message in fixtures["messages"]
    ]}


def traced_study(card):
    entries = []
    for ref in card["sources"]:
        snippet = raw_ref(ref)
        focus = snippet[0].split("\n")[ref["focus"] - ref["first"]].strip()
        annotations = INTERACTIVE.get("LINE_TUTOR", {}).get((ref["file"], ref["focus"]))
        has_counterfactual = annotations is not None
        if not has_counterfactual:
            annotations = (ref["note"] or card["body"], f'השורה "{focus}" שייכת ל־{ref["symbol"]}. {card["calls"]}',
                           card["answer"])
        action, syntax, impact = annotations
        title = action.split(".")[0] if has_counterfactual else (
            "עקבי אחר הפעולה" if len(card["sources"]) == 1 else f"הסבר שלב {len(entries) + 1}")
        entries.append((title, location(ref), snippet, action,
                        syntax, card["requirement"], impact, has_counterfactual))
    return interaction("קריאת קוד מודרכת", "guided-code", "code_lesson", entries)


def original_code(ref):
    text, first, focus = raw_ref(ref)
    lines = []
    for offset, line in enumerate(text.split("\n"), first):
        style = ' style="background:#fff2ca;font-weight:bold"' if offset == focus else ""
        lines.append(f'<span{style}><span style="color:#566779" aria-hidden="true">{offset:>3}  </span>'
                     f'<span data-original-line="{offset}">{highlight(line)}</span></span>')
    block = f'<pre dir="ltr" style="{VISUAL["tutor_code_style"]()}"><code>'
    location = f'<div dir="ltr"><strong>{escape(ref["symbol"])}</strong> · <a href="{escape(ref["url"])}">'
    location += f'{escape(ref["file"])}:{first}–{ref["last"]}</a></div>'
    return markdown(location + block + "\n".join(lines) + "</code></pre>",
                    original={key: ref[key] for key in ("file", "first", "last", "focus", "url")})


def explain_reference(ref):
    if ref["note"]:
        return markdown(rtl(paragraph(ref["note"])))
    return None


def activity(prompt, choices, expected, explanation, ref, title="תרגול קצר"):
    spec = (prompt, choices, expected, explanation, raw_ref(ref))
    fallback = rtl("<p>" + escape(prompt) + "</p><details><summary>תשובה להסבר עצמי</summary>"
                   + paragraph(str(expected) + " · " + explanation) + "</details>")
    return [markdown(fallback), code(f"#@title {title}\nquestion{spec!r}\n", "question")]


def chapter_zero(content):
    f = content["fixtures"]
    paper, pens = f["products"][:2]
    roles = [
        ("LLM", "מודל שפה שמפרש בקשות והודעות, בוחר כלי ומנסח תשובה."),
        ("Python", "פונקציות עם כללים קבועים. הן קוראות נתונים ומחשבות, למשל, עלות סל או ביקוש."),
        ("LangGraph", "מנהל את התור ומעביר את תוצאת הכלי בחזרה למודל."),
        ("PostgreSQL", "שומר נתונים, בודק כתיבות ומונע חריגה מתקציב גם כשבקשות חופפות."),
        ("Supabase", "השירות שמארח את PostgreSQL ומאפשר לפנות לפונקציות מוגדרות מראש."),
    ]
    yield markdown("### מי עושה מה?\n\n" + rtl(
        "<details><summary>מפת תפקידים לקריאה מהירה</summary>" +
        table(["רכיב", "התפקיד שלו"], [(ltr(name), description) for name, description in roles]) + "</details>" +
        paragraph("מודל טוב בקריאת טקסט כמו הודעת איחור. חישוב מחיר צריך להיות ניתן לבדיקה, ולכן הוא מתבצע בקוד. "
                  "גם מודל שבחר ספק מוצלח אינו יכול להבטיח שהיתרה נשארה פנויה. המסד בודק את היתרה בזמן כתיבה.") +
        paragraph("הכלים הם כמו פעולות בתפריט: אפשר לבקש תמונת מלאי או ליצור טיוטה עם שדות מוגדרים. "
                  "אי אפשר להעביר למודל מסוף SQL חופשי.")))
    rows = [
        ("מוצרים וספקים", f'{len(f["products"])} מוצרים, {len(f["suppliers"])} ספקים, {len(f["offers"])} הצעות'),
        ("מכירות", f'{sum(p["count"] for p in f["products"]):,} רשומות, 180 ימים לכל מוצר'),
        ("הודעות", f'{len(f["messages"])} הודעות ספק, אחת לכל תרחיש'),
        ("תאריך ויעד", ltr(f["day"]) + " עד " + ltr(f["deadline"])),
        ("תקציב משותף", ltr(f'${f["budget"]:,}') + " לכל הזמנות ההרצה"),
        ("נייר", f'{paper["stock"]} במחסן, {paper["daily"]} ביום, מלאי ביטחון {paper["safety"]}, תקרה {paper["cap"]:,}'),
        ("עטים", ltr(pens["sku"]) + f' · {pens["event"]["quantity"]} קופסאות ביום החריג'),
        ("אפשרויות נייר", "North: 5 דולר, בדרך כלל יומיים. West: 5.60 דולר, שלושה ימים. North מדווח על 21 ימי אספקה בתרחיש האיחור."),
    ]
    yield markdown("### אילו נתונים יש במטלה?\n\n" + rtl(
        paragraph("12 מוצרים וארבעה ספקים בחנות אחת. לכל מוצר 180 ימי מכירות. תקציב ההרצה משותף לכולם.") +
        "<details><summary>נתוני פתיחה לקריאה</summary>" + table(["נתון", "מה יש בדוגמה"], rows) + "</details>"))
    yield markdown(rtl("<details><summary>מפת 11 הטבלאות העסקיות</summary>" +
        table(["שם", "מה נשמר", "איך זה מתחבר"],
              [(ltr(name), escape(purpose), escape(relation)) for name, purpose, relation, _, _ in TABLES]) + "</details>"))
    yield markdown("### ארבעה שלבים, לפי סדר\n\n" + rtl(table(
        ["שלב", "מה בונים"], [(str(i), paragraph(text)) for i, text in enumerate([
            "מסד עם נתוני פתיחה והגנות על הזמנות.", "כלי Python ובדיקות שאפשר להריץ בלי מודל.",
            "סוכן LangGraph במחברת Colab, עם שיחה שניתן לשחזר.", "חמישה תרחישים, מעקב אחר פעולות וראיות שנשמרו."
        ], 1)])))


def chapter_one(by_symbol):
    yield markdown(rtl(VISUAL["tutor_title"]("איך מסד הנתונים בנוי?") +
        paragraph("Schema היא דרך לחלק מסד נתונים לאזורים. אצלנו אזור אחד מכיל את המלאי, הספקים וההזמנות, "
                  "ואזור שני שומר את מצב השיחות של הסוכן. כך אפשר לאפס את נתוני המחסן בלי למחוק שיחה שנשמרה.") +
        '<details><summary>מושגים שישמשו אותנו בקריאת SQL</summary>' +
        table(["מושג", "מה הוא אומר כאן"], [
        ("סכימה וטבלה", "סכימה מקבצת אובייקטים במסד; טבלה מקבצת רשומות מסוג אחד."),
        ("מיגרציה", "קובץ SQL שנבדק ומוחל פעם אחת כמבנה או שינוי מתועד."),
        ("מפתח ראשי וזר", "ראשי מזהה רשומה. זר מפנה לרשומה בטבלה קשורה, למשל להצעת ספק–מוצר."),
        ("אילוץ", "כלל שהמסד בודק בעת כתיבה, למשל כמות שלמה וחיובית."),
        ("Fixtures", "נתוני פתיחה קבועים שמאפשרים לקבל שוב את אותו תרחיש."),
        ("RLS והרשאות", "הרשאה קובעת אם תפקיד יכול להשתמש באובייקט. RLS מגביל גישה ברמת שורה."),
        ("RPC", "בקשת שירות לפונקציית מסד בעלת שם וקלט מוגדר."),
    ]) + "</details>"))
    business = by_symbol["inventory · הסכימה העסקית"]
    saved = by_symbol["inventory_checkpoints · יצירת סכימה"]
    schemas = {
        "inventory": (
            "האזור העסקי", "מכיל מוצרים, הצעות, מלאי, הזמנות והחלטות.",
            "כשהסוכן בודק נייר, כלי Python קורא תמונת מצב מהטבלאות באזור הזה. "
            "איפוס תרחיש מחליף נתוני הדגמה עסקיים בלבד.",
            "CREATE SCHEMA יוצרת את האזור. אחר כך CREATE TABLE עם הקידומת inventory מכניסה טבלה לאותו אזור.",
            location(business), raw_ref(business)),
        "inventory_checkpoints": (
            "האזור ששומר שיחות", "מכיל גרסאות מבנה, נקודות שמירה ונתונים שנדרשים לשחזור.",
            "אחרי אתחול Colab, אותו מזהה שיחה מאפשר לטעון את ההודעות. "
            "השמירה הזאת לא יוצרת הזמנה ולא מחליפה את מפתח ההזמנה שמונע כפילות.",
            "המיגרציה יוצרת סכימה נפרדת. החיבור של הסוכן בוחר בה לפני ששומר ה־Postgres קורא או כותב.",
            location(saved), raw_ref(saved)),
    }
    yield interaction("בחרי אזור במסד הנתונים", "schema-map", "schema_map", schemas)
    yield original_code(by_symbol["inventory · הסכימה העסקית"])
    relations = {}
    for name, purpose, relation, _, _ in TABLES:
        keys, related, example = INTERACTIVE["DB_KEYS"][name]
        ref = by_symbol[f"inventory.{name}"]
        relations[name] = (purpose, relation, keys, example, related, location(ref), raw_ref(ref))
    yield markdown(rtl(paragraph("פתחי את מפת הקשרים ובחרי טבלה. הטבלאות המודגשות הן אלה שמפנות אליה או שהיא מפנה אליהן. "
                                 "מפת הטבלאות בפרק 0 והקטעים הבאים משמשים גם ללא פקדים.")))
    yield interaction("תרשים קשרים בין טבלאות", "database-map", "database_map", relations)
    for name, purpose, _, _, _ in TABLES:
        yield markdown(f"### {name}\n\n" + rtl(paragraph(purpose)))
        ref = by_symbol[f"inventory.{name}"]
        yield original_code(ref)
        yield markdown(rtl(table(["קוד", "משמעות"],
                                 [(ltr(line), escape(note)) for line, note in LESSON["TABLE_NOTES"][name]])))
        if name == "products":
            choices = [(term, location({**ref, "focus": line}), raw_ref({**ref, "focus": line}),
                        action, syntax, "טבלת מוצרים, שדות חובה וערכי ביקוש ותקרה חוקיים", impact, True)
                       for term, line, action, syntax, impact in INTERACTIVE["PRODUCT_EXPRESSIONS"]]
            yield interaction("לחצי על הביטויים בטבלת המוצרים", "guided-code", "code_lesson", choices)
            yield markdown(rtl(table(["מוצר", "יחידה", "ביקוש פתיחה", "תקרה"],
                                     [(ltr(p["sku"]), ltr(p["unit"]), str(p["daily"]), str(p["cap"]))
                                      for p in by_symbol["products"][:2]])))
            yield local_lab("נסי להזין ביקוש שלילי", "demand", [("ביקוש יומי", 20, -100, 1000)], (),
                            "בודקים מקומית רק את תנאי הביקוש. SQL מוצג לקריאה.", {**ref, "focus": 12})
            yield from activity("באיזו שורה נמנע ערך ביקוש יומי שלילי? הקלידי את מספר השורה.",
                                None, "12", "CHECK בודק שערך daily_units אינו קטן מאפס.",
                                {**ref, "focus": 12}, "מציאת שורת SQL")


def lesson_card(card, index, *, show_question=True):
    title = card["title"]
    yield markdown(f'### <span dir="auto">{escape(title)}</span>\n\n' + rtl(
        paragraph(card["body"]) + paragraph(card["calls"])),
        lesson=card["id"], chapter=index)
    for ref in card["sources"]:
        yield original_code(ref)
        note = explain_reference(ref)
        if note:
            yield note
    if title in LESSON["TOOL_STEPS"]:
        yield markdown(rtl(paragraph(LESSON["TOOL_STEPS"][title])))
        ref = card["sources"][0]
        yield interaction("עקבי אחר הקלט והפלט של " + title, "tool-study", "tool_lesson", title,
                          card["body"], LESSON["TOOL_STEPS"][title], card["question"], card["answer"],
                          location(ref), raw_ref(ref))
    elif index in (1, 2, 3, 5):
        yield traced_study(card)
    if index == 5:
        ref = card["sources"][0]
        yield interaction("השווי להסבר", "goal-review", "review_check", card["question"], card["answer"],
                          location(ref), raw_ref(ref))
    if show_question:
        yield markdown(rtl("<details><summary>נסי להסביר · " + escape(card["question"]) +
                           "</summary>" + paragraph(card["answer"]) + "</details>"))


def loop_steps(by_symbol):
    get = by_symbol.__getitem__
    edge = get("build_graph · מעבר לפי קריאת כלי")
    invoke = get("agent")
    return [
        ("המשתמשת שולחת בקשה", "משלבים את הבקשה, למשל בדיקת נייר, כהודעת HumanMessage בתור.", get("run_turn · התחלת גרף עם הודעת המשתמש")),
        ("המודל קורא את השיחה", "צומת agent מזמן את המודל עם הוראות המערכת והודעות קיימות.", invoke),
        ("המודל מבקש כלי", "למשל בקשה מובנית ל־list_inventory. קשירת הכלים מספקת למודל את השמות ואת הסכמות.", get("build_graph · bind_tools")),
        ("הגרף מנתב לצומת הכלים", "tools_condition מנתב ל־tools כאשר התשובה כוללת קריאת כלי.", edge),
        ("הכלי פועל", "ToolNode מנהל את ההפעלה ומפעיל את guard. בקריאת מלאי השירות קורא את תמונת המצב.", get("build_graph · בדיקה לפני הפעלת הכלי")),
        ("התוצאה נכנסת לשיחה", "ToolNode מחזיר הודעת ToolMessage. הקוד שלנו מציג אותה בזרם העדכונים. החיבור להודעות נעשה ב־LangGraph.", {**get("run_turn · התחלת גרף עם הודעת המשתמש"), "focus": 197}),
        ("הביצוע חוזר לסוכן", "הקשת מהכלים לסוכן מאפשרת לקרוא את תוצאת המלאי בתור הנוכחי.", get("build_graph · חזרה לכלי או למודל")),
        ("המודל מחליט אם נדרש עוד כלי", "הפנייה הבאה כוללת את התוצאה. בקשה נוספת, למשל להצעת מחיר, תחזיר את הגרף לכלים.", invoke),
        ("התור מסתיים", "תשובה בלי קריאת כלי מנותבת ל־END. הצ׳קפוינט שומר את מצב השיחה לפי מזהה.", edge),
    ]


def build_lesson_cells(content=None):
    if content is None:
        content = load_content()
    by_symbol = {ref["symbol"]: ref for card in content["cards"] for ref in card["sources"]}
    by_symbol.update({ref["symbol"]: ref for ref in content["extra_refs"]})
    by_symbol["products"] = content["fixtures"]["products"]
    cards = {card["title"]: card for card in content["cards"]}
    cells = [syllabus()]
    for index, (title, intro) in enumerate(LESSON["CHAPTER_INTROS"]):
        cells.append(markdown(f'<a id="academy-{index}"></a>\n\n## {index} · {title}\n\n' +
                              rtl(VISUAL["tutor_label"](["היכרות", "מסד נתונים", "כלים", "תור אחד",
                                                        "תצפיות", "חזרה"][index]) + paragraph(intro)),
                              chapter_heading=index))
        if index == 0:
            cells.extend(chapter_zero(content))
            setup = "#@title פתיחת הפעילויות\n" + "\n\n".join(
                (ROOT / "academy" / filename).read_text(encoding="utf-8-sig")
                for filename in ("visual.py", "activities.py", "explore.py"))
            setup += '\n\ndisplay(HTML(tutor_panel(tutor_label("הפעילויות מוכנות") + _p("אפשר להמשיך לקרוא ולבחור פעילות."))))\n'
            cells.append(code(setup, "setup"))
            components = {
                name: (*fields[:-1], location(by_symbol[fields[-1]]), raw_ref(by_symbol[fields[-1]]))
                for name, fields in INTERACTIVE["ARCHITECTURE"].items()
            }
            cells.extend([
                markdown(rtl(paragraph("נסי לעקוב אחרי שאלה פשוטה: כמה נייר נשאר? לחצי על רכיב כדי לראות מי מטפל בכל חלק, "
                                       "ואז נגני את ארבעת הצעדים. התפקידים ונתוני הדוגמה מופיעים גם בתאים שלמעלה."))),
                interaction("לחצי על רכיבי הסוכן ועקבי אחר בקשה", "architecture", "architecture",
                            components, INTERACTIVE["JOURNEY"]),
                markdown(rtl(paragraph("בחרי מוצר וספק. נסי להשאיר את הנייר ולבחור North, ואז עברי לעטים ובחרי "
                                       "חלון של 30 ימים כדי לראות את הרשומה החריגה."))),
                interaction("חקרי את נתוני הדוגמה", "data-explorer", "data_explorer",
                            data_with_messages(content["fixtures"])),
            ])
            cells.extend(activity(
                "התאימי אחריות לרכיב. מי יכול לדחות כתיבה גם אם המודל החליט להזמין?",
                ["מודל השפה", "PostgreSQL", "הודעת הספק"], "PostgreSQL",
                "המודל יכול לבקש לכתוב. מסד הנתונים מחזיק את היתרה ומאמת אותה לפני כתיבה.",
                cards["תקציב ונעילה"]["sources"][1], "התאמת אחריות לרכיב"))
        if index == 1:
            cells.extend(chapter_one(by_symbol))
        if index == 2:
            cells.append(markdown(rtl(paragraph("השירות מקבל לקוח Supabase ומבקש RPC ידוע. שמות השדות נובעים מחתימת "
                                                "הפונקציה, ותיאורים עוזרים למודל לבחור כלי מתאים. "
                                                "מפתח גישה ותקציב אינם שדות שהמודל יכול למסור."))))
            cells.append(original_code(by_symbol["InventoryService._rpc"]))
        stage_cards = [card for card in content["cards"] if card["chapter"] == index]
        for pos, card in enumerate(stage_cards):
            if index == 4 and pos < len(LESSON["SCENARIO_PATHS"]):
                name, path, purpose = LESSON["SCENARIO_PATHS"][pos]
                cells.append(markdown(rtl(paragraph("נתיב כלים רלוונטי · " + name) +
                                          ltr(path) + paragraph(purpose))))
            if index == 4 and pos < len(INTERACTIVE["SCENARIO_STEPS"]):
                initial, request, observed, checks = INTERACTIVE["SCENARIO_STEPS"][pos]
                _, path, purpose = LESSON["SCENARIO_PATHS"][pos]
                steps = [
                    ("1 · מצב ובקשת משתמשת", initial + " " + request, []),
                    ("2 · חזי את ההחלטה", "איזה כלי כדאי לקרוא קודם ומה אמור להשתנות? עצרי לפני הצעד הבא.", []),
                    ("3 · כלים וקוד", "מפת כלים רלוונטיים, לא תמליל: " + path + ". " + purpose,
                     [(location(ref), raw_ref(ref)) for ref in card["sources"][:2]]),
                    ("4 · מה נצפה ב־Colab", observed, []),
                    ("5 · אימות ומגבלות", checks,
                     [(location(ref), raw_ref(ref)) for ref in card["sources"][2:]]),
                ]
                cells.append(markdown(f'### סיור מודרך · {escape(name)}\n\n' +
                                      rtl(paragraph("התחילי במצב הפתיחה ובבקשה. נסי לחזות מה יקרה לפני פתיחת התצפית."))))
                cells.append(interaction("צעדי התרחיש · " + name, "scenario-study", "scenario_lesson", name, steps))
                if pos == 0:
                    paper = next(item for item in content["fixtures"]["products"] if item["sku"] == "paper")
                    cells.append(local_lab("שני את זמן האספקה", "delivery", [("ימים עד הגעה", 21, 1, 40)],
                                           (content["fixtures"]["day"], content["fixtures"]["deadline"],
                                            paper["stock"], paper["daily"]),
                                           "בודקים כיסוי גס של מלאי פתיחה בהנחת קצב קבוע וללא משלוחים אחרים. "
                                           "התכנון המקורי משקלל תחזית וקבלות.",
                                           card["sources"][1]))
            cells.extend(lesson_card(card, index))
            if card["title"] == "טבלאות, קשרים ונתוני הפתיחה":
                for symbol in ("inventory.reset_demo · טווח האיפוס", "inventory.reset_demo · ספקים ומוצרים",
                               "inventory.reset_demo · הצעות והנחות", "inventory.reset_demo · מוצרים פעילים והרצה",
                               "inventory.advance_clock"):
                    cells.append(original_code(by_symbol[symbol]))
                cells.append(markdown(rtl(paragraph(
                    "איפוס מוחק רשומות דמו עסקיות, טוען נתונים קבועים, ובוחר מוצרים פעילים לפי תרחיש. הוא מחזיר "
                    "מזהה חדש ומשאיר היסטוריית צ׳קפוינט. השעון מתקדם רק בפעולת מפעיל עם מזהה הרצה מתאים ומספר ימים חיובי."))))
            if card["title"] == "הגנת טיוטה: סוג קלט, MOQ, מחיר, תקרה ותקציב":
                cells.append(markdown(rtl(table(["דרישה", "אם נסיר את הבדיקה"], [
                    ("כמות שלמה ושורה יחידה לכל מוצר", "קלט חלקי או שתי שורות לאותו מוצר מקשות לקבוע מה נרכש. הבדיקה נעשית לפני המרה והכנסה."),
                    ("קשר להצעה, כמות מזערית וכפולת אריזה", "טיוטה יכולה להכיל מוצר שהספק אינו מוכר או כמות שהוא לא יכול לספק."),
                    ("תקרה מצטברת", "שתי טיוטות חוקיות בפני עצמן יכולות לחרוג יחד, גם דרך ספקים שונים."),
                    ("תמחור ב־SQL", "מחיר שחושב מוקדם יותר עלול להתאים להצעה או לסל אחרים."),
                    ("סכימת תקציב תחת נעילה", "שתי עסקאות יכולות לחשוב שנשאר להן אותו כסף."),
                ]))))
                cells.extend(activity(
                    "כבר שמרנו 700 יחידות נייר. מה יקרה לעוד טיוטה של 700 מאותו מוצר אצל ספק אחר?",
                    ["תידחה בגלל התקרה המצטברת", "תישמר כי הספק אחר", "תישמר כי 700 קטן מ־1,200"],
                    "תידחה בגלל התקרה המצטברת",
                    "המסד סוכם יחידות לפי הרצה ומוצר, בלי לסנן לפי ספק. 1,400 גדול מ־1,200.",
                    card["sources"][1], "חיזוי דחיית טיוטה"))
                fixtures = content["fixtures"]
                cap = next(p["cap"] for p in fixtures["products"] if p["sku"] == "paper")
                offer = next(o for o in fixtures["offers"] if (o["sku"], o["supplier"]) == ("paper", "north"))
                cells.extend([
                    local_lab("נסי כמויות לטיוטת נייר", "order",
                              [("כמות חדשה", 700, 1, 10000), ("כבר שמור בהרצה", 700, 0, cap)],
                              (cap, offer["moq"], offer["pack"]), "בדיקה מצומצמת של שלושה תנאים על הצעת North.",
                              card["sources"][1]),
                    local_lab("איזו טיוטה נכנסת לתקציב?", "budget",
                              [("סכום הזמנה ראשונה", 11430, 0, 30000), ("סכום הזמנה שנייה", 8580, 0, 30000)],
                              (fixtures["budget"],),
                              "מניחים שהראשונה תפסה את הנעילה קודם. אם היא חוקית היא שומרת את סכומה, ואז השנייה נבחנת מול היתרה.",
                              card["sources"][2]),
                ])
            if card["title"] == "טיוטה, שליחה, קבלה וניסיון חוזר":
                cells.extend(activity(
                    "אותו מפתח הגיע שוב עם ספק זהה ושורות זהות. מה תחזיר פונקציית הטיוטה?",
                    ["את ההזמנה הקיימת", "טיוטה חדשה", "הודעת חריגה מהתקציב"], "את ההזמנה הקיימת",
                    "המסד מוצא את המפתח בהרצה, משווה תוכן ומחזיר רשומה לפני שמירת סכום נוסף.",
                    card["sources"][0], "קריאת תנאי ניסיון חוזר"))
                cells.append(local_lab("נסי לשלוח טיוטה זהה ואז לשנות כמות", "repeat",
                                       [("כמות בניסיון החוזר", 180, 1, 1200)], (180,),
                                       "מניחים אותו מזהה הרצה, ספק ומפתח בקשה. רק הכמות בניסיון השני ניתנת לשינוי.",
                                       card["sources"][0]))
                stages = [
                    ("טיוטה", "הסכום והכמות נשמרים, אך עדיין אין משלוח בדרך.", 160, 0, card["sources"][0]),
                    ("נשלחה", "הכמות בדרך עולה ל־180. הכמות במחסן עדיין 160.", 160, 180, card["sources"][1]),
                    ("התקבלה", "ביום ההגעה הקבלה מזכה את המלאי ומאפסת את הכמות בדרך.", 340, 0, card["sources"][2]),
                ]
                cells.append(interaction("מטיוטה עד קבלה", "lifecycle", "lifecycle", [
                    (name, note, stock, inbound, location(ref), raw_ref(ref))
                    for name, note, stock, inbound, ref in stages
                ]))
            if card["title"] == "calculate_eoq":
                ref = by_symbol["eoq"]
                source = raw_ref(ref)[0]
                cells.extend([
                    markdown(rtl(paragraph("ניסוי מקומי: הפעילי רק את פונקציית EOQ הטהורה המקורית עם הערכים מהבדיקה. "
                                            "לפני ההרצה, נסי לנחש מה יקרה כשאין ביקוש."))),
                    code("#@title ניסוי בפונקציה המקורית ללא גישה למסד\nfrom decimal import Decimal\n\n"
                         + source + "\n\nprint(eoq(Decimal(1000), Decimal(10), Decimal(2)))\n"
                         "print(eoq(Decimal(0), Decimal(10), Decimal(2)))\n", "experiment"),
                    markdown(rtl("<details><summary>הפלט הצפוי</summary><p>100 ואז 0. הכמות הראשונה היא תוצאה תיאורטית. "
                                 "לפני כתיבה נבדקים גם אריזות, מינימום, מחיר ותקציב.</p></details>")),
                ])
            if card["title"] == "estimate_demand":
                pens = next(p for p in content["fixtures"]["products"] if p["sku"] == "PEN-BLU")
                ref = card["sources"][1]
                cells.append(interaction("נסי קלט שונה לאומדן ביקוש", "demand-preview", "demand_preview",
                                         pens["total90"], pens["event"]["quantity"], pens["event"]["date"],
                                         location(ref), raw_ref(ref)))
            if card["title"] == "איחוד הזמנות · consolidation":
                fixtures = content["fixtures"]
                vendor = next(row for row in fixtures["suppliers"] if row["code"] == "desk")
                offers = {row["sku"]: row["price"] for row in fixtures["offers"] if row["supplier"] == "desk"}
                ref = card["sources"][1]
                cells.append(interaction("השווי סל מאוחד להזמנות נפרדות", "basket-compare", "basket_compare",
                                         [(sku, 100, offers[sku]) for sku in ("PEN-BLU", "notebooks", "markers")],
                                         (vendor["fee"], vendor["shipping"], vendor["free_at"]),
                                         location(ref), raw_ref(ref)))
        if index == 1:
            cells.extend([original_code(by_symbol[symbol]) for symbol in (
                "test_concurrent_budget_enforcement · המתנה ודחייה", "sanity_checkpoints · בדיקות אחסון")])
            cells.append(markdown(rtl(paragraph(
                "שער מעבר: מיגרציות מקומיות וגרסאות מתועדות, ספירות 12/4/2,160/5, RLS והרשאות, "
                "אינדקסים ובדיקת יועצי אבטחה, ודחיות להזמנות שגויות עם ביטול העסקה. "
                "בדיקת יועצי האבטחה היא פעולת הקמה מחוץ לקוד, ואינה בדיקה שהאקדמיה מריצה מחדש."))))
        if index == 2:
            cells.append(original_code(by_symbol["money"]))
            cells.append(original_code(by_symbol["test_all_tools_reject_unexpected_top_level_fields"]))
            cells.append(markdown(rtl(paragraph(
                "שער מעבר: EOQ=100, סל נפרד 750 מול מאוחד 620, אפס ביקוש ללא EOQ או יום חוסר, כסף בשתי ספרות "
                "ובדיקות יחידה. בדיקות אינטגרציה רצות רק על מסד ריק ומבודד שהוגדר במפורש. "
                "הסכמות דוחות קלט נוסף ובהן SQL, מפתח לקוח או שינויי תקציב ותקרה."))))
        if index == 3:
            cells.append(markdown("### תור אחד, מתא ההודעה ועד סיום הגרף\n\n" + rtl(paragraph(
                "הריצי את ההדגמה ובחרי ניגון או מעבר ידני. זהו תור מתוסרט מקומי. הצעד שבו התוצאה מתווספת לשיחה נעשה "
                "בספריית LangGraph; מוצגת השורה שלנו שקוראת את הודעת התוצאה, יחד עם החיבור לצומת."))))
            steps = [(name, explanation, location(ref), raw_ref(ref), *state)
                     for (name, explanation, ref), state in zip(loop_steps(by_symbol), INTERACTIVE["TRACE_STATES"])]
            cells.append(interaction("הדגמת לולאת הסוכן בתשעה צעדים", "animation", "trace_lesson", steps))
            cells.append(markdown(rtl("<details><summary>קריאת הצעדים בלי פקדי הניגון</summary><ol>" +
                                      "".join(f'<li><strong>{escape(name)}</strong> · {escape(explanation)} '
                                              f'{ltr(where)}</li>' for name, explanation, where, *_ in steps) +
                                      "</ol></details>")))
            for symbol in ("new_thread_id", "build · תאי מפעיל", "ScriptedModel.invoke",
                           "test_generated_notebook_and_scripted_graph"):
                cells.append(original_code(by_symbol[symbol]))
            cells.append(markdown(rtl(paragraph(
                "שער מעבר: גרף מפורש עם 30 צעדים, 13 כלים בדיוק, בדיקת גישה לפני תרחיש, שחזור עם אותו מזהה, "
                "ומחברת מלאה עם פלטים נקיים. בדיקות מקומיות מפעילות מודל מתוסרט; התצפית החיה על שחזור נרשמה בנפרד.")
                + paragraph("אם הביצוע נעצר אחרי בקשת כתיבה, בודקים את ההזמנות הקיימות ואת השיחה לפני ניסיון חוזר. "
                            "ייתכן שהתשובה אבדה אחרי שהמסד כבר שמר. מפתח חדש לא מיועד לעקוף התנגשות או תקרה."))))
        if index == 4:
            cells.append(markdown(rtl(paragraph(
                "שער מעבר: חמישה תרחישים חיים עם דיווח כשל והצלחות, ראיות וכלים והשפעה על המסד; "
                "מעברי טיוטה–שליחה–קבלה, חזרה בטוחה ושיחה ששוחזרה; בדיקות יחידה ואינטגרציה ומחברת נקייה. "
                "לא נאסף תמליל חי מלא. הנתיבים כאן מסבירים את המימוש הרלוונטי, ולא את רצף הקריאות המלא."))))
        if index == 5:
            card = cards["תקציב ונעילה"]
            cells.extend(activity(
                "חפשי בפרק 1 את שם פונקציית SQL שבודקת תקציב בזמן כתיבה. הקלידי את שמה בלי שם הסכימה.",
                None, "inventory_create_draft",
                "הקריאה מאמתת יתרה תחת נעילה. התחזית ב־Python אינה יכולה לנעול את שורת ההרצה.",
                card["sources"][1], "איתור פונקציה בקוד"))
        _, prompt, options, correct, feedback, target = content["exercises"][index]
        ref = cards[target]["sources"][0]
        if index == 2:
            ref = by_symbol["rounded"]
        cells.extend(activity(prompt, options, options[correct], feedback, ref, "בואו נבדוק שהבנו"))
    return {"cells": cells, "metadata": {"colab": {"name": DEST.name},
            "kernelspec": {"display_name": "Python 3", "language": "python", "name": "python3"},
            "language_info": {"name": "python"}}, "nbformat": 4, "nbformat_minor": 4}


def browser_lessons(content):
    notebook = build_lesson_cells(content)
    chapters = []
    for cell in notebook["cells"]:
        metadata = cell["metadata"]
        source = "".join(cell["source"])
        if "chapter_heading" in metadata:
            index = metadata["chapter_heading"]
            title, intro = LESSON["CHAPTER_INTROS"][index]
            chapters.append({"title": title, "intro": intro, "sections": [
                {"title": ["איך מתחילים?", "שני אזורים במסד", "מהו כלי?", "איך מחברים את החלקים?",
                           "איך בודקים תרחיש?", "מה כבר הבנו?"][index], "blocks": []}
            ]})
            continue
        if not chapters:
            continue
        chapter = chapters[-1]
        if cell["cell_type"] == "code":
            tag = metadata["tags"][0]
            if tag == "setup":
                continue
            if tag == "experiment":
                block = {"kind": "eoq"}
            else:
                call = ast.parse(source).body[0].value
                block = {"kind": call.func.id, "args": [ast.literal_eval(arg) for arg in call.args]}
                jump_title = {"architecture": "איך המערכת שלנו עובדת?", "data_explorer": "חוקר נתוני המחסן",
                              "database_map": "איך הטבלאות מקושרות?", "trace_lesson": "תור אחד בתשעה צעדים"}
                if call.func.id in jump_title:
                    chapter["sections"].append({"title": jump_title[call.func.id], "blocks": []})
        else:
            heading = re.match(r"### (.+)\n+", source)
            if heading:
                title = re.sub(r"<[^>]+>", "", heading[1])
                chapter["sections"].append({"title": title, "blocks": []})
                source = source[heading.end():]
            block = {"kind": "source" if "original" in metadata else "markup", "html": source}
            if "original" in metadata:
                block["ref"] = metadata["original"]
        if block.get("html", True):
            chapter["sections"][-1]["blocks"].append(block)
    refs = {ref["symbol"]: ref for ref in content["extra_refs"]}
    for index, (chapter, track) in enumerate(zip(chapters, TUTOR["TRACK"], strict=True)):
        original = chapter["sections"]
        covered = [i for _, indices in track for i in indices]
        if sorted(covered) != list(range(len(original))):
            raise ValueError(f"The guided path must retain every topic in chapter {index}")
        sections = [{"title": title, "blocks": [], "parts": [
            original[i] for i in indices if original[i]["blocks"]
        ]} for title, indices in track]
        if index == 0:
            sections[0]["blocks"].append({"kind": "tutor_cards", "args": [TUTOR["INTRO"]]})
            sections[1]["blocks"].append({"kind": "stage_journey", "args": [TUTOR["STAGES"], None]})
            sections[2]["blocks"].append({"kind": "technology_lesson", "args": [TUTOR["TECHNOLOGIES"]]})
            sections[3]["blocks"].append({"kind": "paper_intro", "args": [
                data_with_messages(content["fixtures"]), TUTOR["FIELDS"]
            ]})
        if index in TUTOR["TESTS"]:
            sections[0]["blocks"].append({"kind": "stage_journey", "args": [TUTOR["STAGES"], index - 1]})
            cases = []
            for case, prediction in zip(TUTOR["TESTS"][index], TUTOR["PREDICTIONS"][index], strict=True):
                name, setup, expected, evidence, _, _, _, _, simulation = case
                ref = refs[name]
                cases.append([name, setup, expected, evidence, location(ref), raw_ref(ref), simulation, prediction])
            sections.append({"title": "איך בדקנו שהכול עובד?", "blocks": [
                {"kind": "test_lab", "args": [index, cases]}
            ], "parts": []})
        chapter["sections"] = sections
    return chapters


def build_page(content=None):
    if content is None:
        content = load_content()
    def asset(name):
        return (ROOT / "academy" / name).read_text(encoding="utf-8-sig")
    chapters = browser_lessons(content)
    foundation = json.loads(asset("foundation.json"))
    for chapter, (title, text) in zip(chapters, foundation, strict=True):
        chapter["foundation"] = {"title": title, "text": text}
    chapters[0]["foundation"]["text"] += "\n\nבמטלה ארבע משימות עסקיות וחמישה תרחישים שנבדקו, כולל Prompt Injection (הודעה שמנסה לתת לסוכן הוראות). בנוסף הדגמנו איפוס, קידום שעון מדומה, קליטת הזמנות, חזרה בטוחה על הפעולה ושחזור שיחה."
    chapters[4]["testing"] = stage4_content()
    data = json.dumps(chapters, ensure_ascii=False, separators=(",", ":")).replace("<", "\\u003c")
    script = "\n".join(asset(name) for name in ("stage4.js", "app.js", "tutor_ui.js"))
    if "</script" in script.lower():
        raise ValueError("Unsafe inline script")
    return asset("app.html").replace("/*__CSS__*/", asset("app.css")).replace(
        "/*__DATA__*/", data).replace("/*__JS__*/", script)


def stage4_content():
    original = runpy.run_path(str(ROOT / "academy" / "source_map.py"))["original"]
    return runpy.run_path(str(ROOT / "academy" / "stage4.py"))["payload"](original)


def knowledge_base(content):
    loader = runpy.run_path(str(ROOT / "academy" / "source_map.py"))
    baseline = loader["BASELINE"]
    paths = subprocess.check_output(["git", "ls-tree", "-r", "--name-only", baseline],
                                    cwd=ROOT.parent, text=True).splitlines()
    sources = {path: loader["original"](path) for path in paths}
    pages = (ROOT / "academy" / "assignment.txt").read_text(encoding="utf-8").split("\f")
    for index, page in enumerate(pages, 1):
        sources[f"student-instructions.pdf · עמוד {index}"] = page.strip()
    for name in ("foundation.json", "seminar.py", "curriculum.json", "interactive_content.py", "tutoring.py", "stage4.py"):
        text = (ROOT / "academy" / name).read_text(encoding="utf-8-sig")
        if name.endswith(".json"):
            text = "\n".join(text.splitlines()).replace("\\n", "\n")
        sources[f"bonus/academy/{name}"] = text
    sources["bonus/learning_objectives.md"] = build_matrix(content)
    return sources


def build_host(content=None):
    frame = ('<iframe id="inventory-academy-frame" title="האקדמיה לסוכן המלאי" '
             'sandbox="allow-scripts allow-popups allow-popups-to-escape-sandbox" '
             'style="width:100%;height:970px;border:0;border-radius:14px" srcdoc="' +
             escape(build_page(content), quote=True) + '"></iframe>')
    bridge = (ROOT / "academy" / "tutor_bridge.js").read_text(encoding="utf-8-sig")
    return frame + "<script>" + bridge + "</script>"


def build_notebook(content=None):
    if content is None:
        content = load_content()
    data = json.dumps(knowledge_base(content), ensure_ascii=False).encode()
    packed = base64.b85encode(zlib.compress(data, 9)).decode()
    tutor = (ROOT / "academy" / "tutor.py").read_text(encoding="utf-8-sig")
    launch = code("#@title פתיחת האקדמיה\nfrom IPython.display import HTML, JSON, display\n"
                  "from base64 import b85decode\nfrom zlib import decompress\n\n" + tutor + "\n"
                  f"_source_bundle = {packed!r}\n"
                  "_academy_tutor = PrivateTutor(json.loads(decompress(b85decode(_source_bundle))))\n"
                  "def _academy_callback(action, question='', context=None):\n"
                  "    return JSON(_academy_tutor.handle(action, question, context))\n"
                  "try:\n    from google.colab import output as _colab_output\n"
                  "except ImportError:\n    pass\n"
                  "else:\n    _colab_output.register_callback('inventory_academy.tutor', _academy_callback)\n"
                  f"display(HTML({build_host(content)!r}))\n", "launch")
    intro = markdown(rtl(VISUAL["tutor_label"]("סוכן המלאי") + VISUAL["tutor_title"]("לומדות את הסוכן שבנינו", 1) +
                         paragraph("הריצי את התא פתיחת האקדמיה. כל השיעורים, הקוד והפעילויות יופיעו בתוצאה אחת.")))
    return {"cells": [intro, launch], "metadata": {"colab": {"name": DEST.name},
            "kernelspec": {"display_name": "Python 3", "language": "python", "name": "python3"},
            "language_info": {"name": "python"}}, "nbformat": 4, "nbformat_minor": 4}


def build_matrix(content):
    def row(values):
        return "| " + " | ".join(value.replace("|", "&#124;").replace("\n", " ") for value in values) + " |"

    def link(ref):
        return f'[{ref["symbol"]} · {ref["file"]}:{ref["first"]}–{ref["last"]}]({ref["url"]})'

    rows = ["# מיפוי דרישות המטלה", "",
            "מיפוי בין דרישות המרצה, הקוד בקומיט המקורי והתאים במחברת הלימוד.", "",
            "| פרק ונושא | דרישה | מימוש מקורי | הסבר | פעילות או שאלת מרצה |",
            "| --- | --- | --- | --- | --- |"]
    for card in content["cards"]:
        chapter = card["chapter"]
        if card["title"] in LESSON["TOOL_STEPS"]:
            activity_name = "תצוגת קלט ופלט וקוד של הכלי"
        elif chapter == 5:
            activity_name = "הסבר עצמי, גילוי תשובה ושורה מודגשת"
        elif chapter == 4:
            activity_name = "צעדי תרחיש והשוואה בין תחזית לתצפית"
        elif chapter in (1, 2, 3, 5):
            activity_name = "בחירת שורה והסבר מודרך"
        else:
            activity_name = "מפת רכיבים ועיון בנתוני פתיחה"
        rows.append(row([f'{chapter} · {card["title"]}', card["requirement"],
                         ", ".join(map(link, card["sources"])), card["answer"],
                         activity_name + " · " + card["question"]]))
    for name, purpose, relation, _, _ in TABLES:
        ref = next(ref for ref in content["extra_refs"] if ref["symbol"] == f"inventory.{name}")
        rows.append(row([f"1 · {name}", "11 טבלאות עסקיות וקשרים", link(ref), purpose + " " + relation,
                         "מפת קשרים לחיצה · איזה שדה מזהה רשומה, ואיזה שדה מקשר לטבלה אחרת?"]))
    rows.extend([
        row(["4 · השוואת סלים", "דמי הזמנה ומשלוח משותפים לסל אחד",
             " ; ".join(link(ref) for card in content["cards"] if card["title"] == "איחוד הזמנות · consolidation"
                        for ref in card["sources"]),
             "בנתוני Desk מחיר הטובין מגיע יחד לסף משלוח חינם, ומשלמים עמלה פעם אחת.",
             "החליפי בין שלוש הזמנות ב־750 דולר לסל אחד ב־620 דולר."]),
        row(["1 · מטיוטה עד קבלה", "מעברי מצב וקבלה חוזרת בטוחה",
             " ; ".join(link(ref) for card in content["cards"] if card["title"] == "טיוטה, שליחה, קבלה וניסיון חוזר"
                        for ref in card["sources"]),
             "טיוטה שומרת מקום, שליחה מציבה את הכמות בדרך, וקבלה מזכה את המלאי פעם אחת.",
             "בחרי מצב ובדקי את הכמות במחסן ובדרך מול הקוד."]),
        row(["1 · שני אזורים במסד נתונים", "הפרדת מידע עסקי משמירת שיחות",
             " ; ".join(link(ref) for ref in content["extra_refs"] if ref["symbol"] in
                        {"inventory · הסכימה העסקית", "inventory_checkpoints · יצירת סכימה"}),
             "איפוס הנתונים העסקיים יכול לשמר את נקודות השמירה של השיחה.",
             "בחרי כל סכימה והשווי איזה מידע נשמר בה ומה משתמש בו."]),
        row(["0 · בחירת רכיב והעברת בקשה", "Goal · החלטת מודל וכלים",
             link(next(ref for ref in content["extra_refs"] if ref["symbol"] == "build_graph · מעבר לפי קריאת כלי")),
             "הצומת מנתב לפי קיום קריאת כלי.", "מפת רכיבים והנפשת בקשת מלאי"]),
        row(["1 · ניסויי קלט מקומיים", "תנאי קלט, תקרה, תקציב ובקשות חוזרות",
             " ; ".join(link(ref) for card in content["cards"] if card["chapter"] == 1 and
                        card["title"].startswith(("הגנת טיוטה", "טיוטה,")) for ref in card["sources"][:3]),
             "האילוצים בודקים קלט ומצב שנשמר; הערכים בניסוי מקומיים.",
             "שינוי ביקוש, כמויות, יתרה וכמות בניסיון חוזר"]),
    ])
    for index, cases in TUTOR["TESTS"].items():
        refs = {ref["symbol"]: ref for ref in content["extra_refs"]}
        for name, setup, expected, evidence, *rest in cases:
            rows.append(row([f"{index} · איך בדקנו שהכול עובד? · {name}", setup, link(refs[name]),
                             expected + " " + evidence, "חיזוי, חשיפת תוצאה וקריאת קוד הבדיקה המקורי"]))
    rows.append(row(["כל ששת השיעורים · המורה הפרטי", "הסבר מבוסס מקור של היישום, הבדיקות והתרחישים",
                     "כל קובצי הקומיט המקורי, תשעת עמודי ההנחיות ותוכן האקדמיה",
                     "איתור מקומי לפי קובץ, שורה ומונחים; רק קטעים רלוונטיים מצורפים לשאלה.",
                     "שאלה חופשית, שאלת המשך וכפתור ליד קטע קוד. המורה מיועד לקריאה והסבר."]))
    for ref in content["extra_refs"]:
        if not any(ref["symbol"] == f"inventory.{name}" for name, *_ in TABLES):
            chapter = 1 if ref["file"].endswith(".sql") or "concurrent" in ref["symbol"] else (
                2 if ref["file"] in {"inventory_service.py", "tests/test_inventory.py"} else 3)
            rows.append(row([f'{chapter} · {ref["symbol"]}', "קריאת קוד ובדיקת דרישה", link(ref),
                             ref["note"] or "הקטע מחבר את הדרישה להסבר השלב או לבדיקות המקוריות.",
                             "איזו שורה נותנת את ההגנה או מאפשרת את המעבר?"]))
    testing = stage4_content()
    for name, _, _, _, _, _, operation, effect, (location, _) in testing["controls"]:
        rows.append(row([f"4 · בקרת מחברת · {name}", "תהליך ההרצה המקורי ובטיחות חזרה", location,
                         operation + " " + effect, "השוואת ערכים וצפייה בתא המקורי"]))
    for _, name, goal, _, _, _, expected, _, _, limitation, refs in testing["scenarios"]:
        rows.append(row([f"4 · {name}", goal, ", ".join(location for location, _ in refs),
                         expected + " " + limitation, "מעבר מבקשה לראיות והשוואת מצב לפני ואחרי"]))
    for (name, explanation), (location, _) in zip(testing["tests"], testing["proof"], strict=True):
        rows.append(row([f"4 · {name}", "בדיקה ותיחום הראיה", location, explanation,
                         "השוואת תנאי פתיחה, פעולה ותוצאה ובחירת שורה במקור"]))
    return "\n".join(rows) + "\n"


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--check", action="store_true")
    parser.add_argument("--html", type=Path)
    parser.add_argument("--host", type=Path)
    args = parser.parse_args()
    content = load_content()
    if args.html:
        args.html.write_text(build_page(content), encoding="utf-8")
        return
    if args.host:
        args.host.write_text(build_host(content), encoding="utf-8")
        return
    for path, generated in {DEST: json.dumps(build_notebook(content), indent=2, ensure_ascii=False) + "\n",
                            MATRIX: build_matrix(content)}.items():
        if args.check:
            if path.read_text(encoding="utf-8") != generated:
                raise SystemExit(f"Out of date: {path.name}")
        else:
            path.write_text(generated, encoding="utf-8")


if __name__ == "__main__":
    main()
