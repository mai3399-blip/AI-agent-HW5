"""Build the self-contained teaching notebook from bonus-only source files."""

import argparse
from html import escape
import json
import runpy
from pathlib import Path

ROOT = Path(__file__).resolve().parent
DEST = ROOT / "inventory_agent_academy.ipynb"


def build_page():
    sources = ROOT / "academy"
    page = (sources / "prototype.html").read_text(encoding="utf-8-sig")
    for marker, name in (("/*__CORE__*/", "core.js"), ("/*__UI__*/", "ui.js")):
        script = (sources / name).read_text(encoding="utf-8-sig")
        if page.count(marker) != 1 or "</script" in script.lower():
            raise ValueError(f"Unsafe or missing inline script for {name}")
        page = page.replace(marker, script)
    extract = runpy.run_path(str(sources / "fixtures.py"))["fixture_snapshot"]
    snapshot = extract(ROOT.parent / "migrations" / "01_inventory_stage_one.sql")
    fixtures = json.dumps(snapshot, ensure_ascii=False).replace("<", "\\u003c")
    return page.replace("/*__FIXTURES__*/", fixtures)


def markdown(source):
    return {"cell_type": "markdown", "metadata": {}, "source": source.splitlines(keepends=True)}


def code(source):
    return {"cell_type": "code", "metadata": {"cellView": "form"},
            "source": source.splitlines(keepends=True), "execution_count": None, "outputs": []}


def build_notebook():
    page = build_page()
    opening = """<div dir="rtl" lang="he">
<h1>האקדמיה לסוכן המלאי – לומדים, מתנסים ובודקים את עצמנו</h1>
<p>הפעילו את התא <strong>פתיחת האקדמיה</strong>. התחילו בסיפור העסק, נסו לבחור ספק בעזרת נתוני המטלה, ורק אז עברו לסוכן ולמעבדת הכמויות. בתפריט מימין אפשר לדלג לכל חלק. כדי לשמור תשובות לפני הפעלה מחדש, השתמשו ב<strong>ייצוא JSON</strong> בתפריט ההתקדמות. זהו פורמט טקסט לנתונים מובנים.</p>
<p>התרגילים משתמשים בנתונים בדיוניים ובפעולות מדומות. אין צורך בפרטי גישה, בהתקנת חבילות או בחיבור מהתרגילים לשירות חיצוני. אם הממשק לא מופיע, אפשר להמשיך לתרגול הידני בהמשך.</p>
</div>"""
    iframe = (
        '<iframe title="האקדמיה לסוכן המלאי" sandbox="allow-scripts" '
        'style="width:100%;height:960px;border:0;border-radius:12px" '
        f'srcdoc="{escape(page, quote=True)}"></iframe>'
    )
    frame_cell = (
        "#@title פתיחת האקדמיה\n"
        "from IPython.display import HTML, display\n"
        "display(HTML(" + repr(iframe) + "))"
    )
    fallback = """<div dir="rtl" lang="he">
<h2>תרגול ידני אם הממשק אינו זמין</h2>
<h3>מה עושים כשעומד להיגמר הנייר?</h3>
<p>ב־1 במרץ 2026 יש במחסן 160 חבילות נייר, הביקוש הוא 20 ביום, ומלאי הביטחון הוא 40. צריך לפעול עד 15 במרץ במסגרת תקציב משותף של 20,000 דולר. ספק North מציע 5 דולר לחבילה, בדרך כלל בתוך יומיים, אבל הודיע שיידרשו 21 יום. ספק West מציע 5.60 דולר לחבילה ומספק בתוך שלושה ימים. שני הספקים מוכרים באריזות של 20, עם מינימום של 100 יחידות.</p>
<p>נבאו מי יגיע בזמן ומתי נחצה את מלאי הביטחון. תשובה: West עשוי להגיע לפני חציית הסף. בחישוב פשוט, 120 היחידות שמעל הסף מספיקות לשישה ימים. בהדגמה בפועל נשלחו 180 יחידות ב־1,008 דולר והגיעו ב־4 במרץ.</p>
<h3>מי עושה מה בדרך להחלטה?</h3>
<p>עסק קטן צריך לשמור על מלאי מספיק בלי לחרוג מהתקציב. מודל השפה קורא את בקשת המשתמש ואת הודעת הספק ובוחר איזה כלי להפעיל. <bdi dir="ltr">LangGraph</bdi> מעביר את הביצוע לכלי ומחזיר את התוצאה. כלי <bdi dir="ltr">Python</bdi> מחשבים כמויות ועלויות לפי כללים קבועים. <bdi dir="ltr">PostgreSQL</bdi> שומר נתונים, נועל את שורת התקציב המשותף ובודק הזמנות מדומות.</p>
<ol>
<li>קראו לפי הסדר: בקשת משתמש, החלטת המודל, הפעלת כלי, קבלת תוצאה, תשובת המודל.</li>
<li>נבאו מה יקרה אם המודל ינסה ליצור טיוטה בבקשת ניתוח בלבד. הבדיקה בגרף חוסמת את הכתיבה.</li>
<li>שאלו מי מונע משתי בקשות מקבילות להשתמש באותו תקציב. מסד הנתונים גורם לבקשות להמתין זו לזו.</li>
</ol>
<p>קטעים מהקוד המקורי:</p>
<pre dir="ltr" style="text-align:left"><code>graph.add_edge("tools", "agent")</code></pre>
<pre dir="ltr" style="text-align:left"><code>select * into state from inventory.demo_state where singleton for update;</code></pre>
<h3>מעבדת EOQ</h3>
<p><bdi dir="ltr">EOQ</bdi> היא הכמות הכלכלית להזמנה. בהזמנה של 50 יחידות משלמים הרבה פעמים דמי הזמנה. ב־200 יחידות מחזיקים יותר מלאי בממוצע. נסו לנבא את הכמות כשיש ביקוש שנתי של 1,000 יחידות, עלות הזמנה של 10 דולר ועלות החזקה שנתית של 2 דולר ליחידה.</p>
<p dir="ltr" style="text-align:left"><code>EOQ = √(2 × D × S ÷ H)</code></p>
<p>הפעילו את התא הבא ושנו את הערכים: <bdi dir="ltr">annual_demand</bdi> הוא הביקוש השנתי, <bdi dir="ltr">ordering_fee</bdi> הוא עלות הזמנה, <bdi dir="ltr">holding_per_unit</bdi> הוא עלות החזקה שנתית ליחידה, <bdi dir="ltr">minimum_quantity</bdi> הוא הכמות המזערית, <bdi dir="ltr">pack_size</bdi> הוא גודל האריזה, ו־<bdi dir="ltr">discount_starts</bdi> הוא סף ההנחה.</p>
<p>הכמות התיאורטית היא 100 יחידות, ולכן היא אינה מתחלקת לאריזות של 12. השוו את המועמדות הקרובות ואת סף ההנחה לפי טבלת העלויות. הדוגמה מתייחסת לספק אחד ולמדרגת הנחה אחת שחלה על כל היחידות. אין בה עלות משלוח או מגבלת כמות לתרחיש.</p>
</div>"""
    eoq_cell = """#@title חישוב EOQ ידני והשוואת כמויות אפשריות
from decimal import Decimal
from math import ceil
annual_demand = 1000  #@param {type:"integer"}
ordering_fee = 10.0  #@param {type:"number"}
holding_per_unit = 2.0  #@param {type:"number"}
minimum_quantity = 60  #@param {type:"integer"}
pack_size = 12  #@param {type:"integer"}
discount_starts = 120  #@param {type:"integer"}
D, S, H = map(lambda x: Decimal(str(x)), (annual_demand, ordering_fee, holding_per_unit))
if D < 0 or S < 0 or H <= 0 or min(minimum_quantity, pack_size, discount_starts) <= 0:
    raise ValueError("הזינו ביקוש ודמי הזמנה שאינם שליליים, עלות החזקה חיובית ומגבלות כמות במספרים שלמים חיוביים.")
if D == 0:
    print("EOQ תיאורטי: 0. אין צורך בחידוש מלאי.")
else:
    raw = (2 * D * S / H).sqrt()
    snap = lambda q: ceil(max(q, minimum_quantity) / pack_size) * pack_size
    tier_price = Decimal("4.85")
    base_price = Decimal("5.00")
    discount_ideal = (2 * D * S / (H * tier_price / base_price)).sqrt()
    candidates = {snap(minimum_quantity), snap(raw), snap(raw) - pack_size,
                  snap(discount_starts), snap(discount_ideal), snap(discount_ideal) - pack_size}
    print(f"EOQ תיאורטי: {raw:.2f} יחידות")
    print("יחידות | הזמנות לשנה | החזקה לשנה | סך הכול שנתי כולל רכישה")
    for q in sorted(q for q in candidates if q >= minimum_quantity):
        price = tier_price if q >= discount_starts else base_price
        ordering = D * S / q
        holding = Decimal(q) / 2 * H * price / base_price
        print(f"{q:>5} | ${ordering:>13.2f} | ${holding:>12.2f} | ${D * price + ordering + holding:.2f}")"""
    return {"cells":[markdown(opening),code(frame_cell),markdown(fallback),code(eoq_cell)],
            "metadata":{"colab":{"name":DEST.name},
                        "kernelspec":{"display_name":"Python 3","language":"python","name":"python3"},
                        "language_info":{"name":"python"}},
            "nbformat":4,"nbformat_minor":4}


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--check", action="store_true")
    parser.add_argument("--html", type=Path, help="Export the same inline page for local browser tests")
    args = parser.parse_args()
    if args.html is not None:
        args.html.write_text(build_page(), encoding="utf-8")
        return
    content = json.dumps(build_notebook(), indent=2, ensure_ascii=False) + "\n"
    if args.check:
        if DEST.read_text(encoding="utf-8") != content:
            raise SystemExit("The academy notebook is out of date")
    else:
        DEST.write_text(content, encoding="utf-8")


if __name__ == "__main__":
    main()
