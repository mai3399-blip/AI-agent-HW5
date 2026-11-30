#@title הכנת פעילויות מקומיות
from html import escape
import re
from IPython.display import HTML, display

try:
    import ipywidgets as widgets
except ImportError:
    widgets = None


def _rtl(text):
    return tutor_panel(text)


def _code(text, first, highlight):
    token = re.compile(r'''("[^"]*"|'[^']*'|\b(?:create|select|where|check|return|if|raise|def|from|for|in|not|primary|foreign|key|null)\b)''',
                       re.IGNORECASE)
    lines = []
    for number, line in enumerate(text.splitlines(), first):
        style = ' style="background:#fff1c2;font-weight:bold"' if number == highlight else ''
        parts = []
        end = 0
        for match in token.finditer(line):
            parts.append(escape(line[end:match.start()]))
            color = "#933a20" if match.group()[0] in "\"'" else "#244fb1"
            parts.append(f'<span style="color:{color}">{escape(match.group())}</span>')
            end = match.end()
        parts.append(escape(line[end:]))
        lines.append(f'<span{style}>{number:>3}  {"".join(parts)}</span>')
    return f'<pre dir="ltr" style="{tutor_code_style()}"><code>' + '\n'.join(lines) + '</code></pre>'


def _feedback(answer, expected, explanation, evidence):
    right = str(answer).strip().casefold() == str(expected).strip().casefold()
    label = "נכון." if right else "כדאי לנסות שוב."
    return right, tutor_panel(f"<p><strong>{label}</strong> {escape(explanation)}</p>",
                              tint="#e4f6ed" if right else "#fff4dd") + evidence


def question(prompt, choices, expected, explanation, source):
    evidence = _code(*source)
    display(HTML(_rtl(f"<p><strong>{escape(prompt)}</strong></p>")))
    if widgets is None:
        hint = "" if choices is None else "אפשרויות: " + " · ".join(escape(x) for x in choices)
        display(HTML(_rtl("<p>" + hint + "</p><details><summary>בדיקת תשובה</summary><p>"
                          + escape(str(expected)) + " · " + escape(explanation) + "</p>"
                          + evidence + "</details>")))
        return
    answer = (widgets.Dropdown(options=[("בחרי תשובה", ""), *((value, value) for value in choices)])
              if choices is not None else widgets.Text(placeholder="כתבי תשובה קצרה"))
    check = widgets.Button(description="בדיקה", style={"button_color": "#bdece4"})
    reveal = widgets.Button(description="הצגת תשובה")
    result = widgets.HTML()

    def check_answer(_):
        if str(answer.value).strip():
            _, result.value = _feedback(answer.value, expected, explanation, evidence)
        else:
            result.value = _rtl("בחרי או כתבי תשובה לפני הבדיקה.")

    def reveal_answer(_):
        result.value = _rtl("<p>" + escape(str(expected)) + " · " + escape(explanation) + "</p>") + evidence

    check.on_click(check_answer)
    reveal.on_click(reveal_answer)
    display(widgets.VBox([widgets.HBox([answer, check, reveal],
                                       layout=widgets.Layout(flex_flow="row wrap")), result]))
