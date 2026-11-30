#@title הכנת פעילויות מקומיות
from html import escape
from IPython.display import HTML, display

try:
    import ipywidgets as widgets
except ImportError:
    widgets = None


def _rtl(text):
    return '<div dir="rtl" lang="he" style="line-height:1.6">' + text + '</div>'


def _code(text, first, highlight):
    lines = []
    for number, line in enumerate(text.splitlines(), first):
        style = ' style="background:#fff1c2;font-weight:bold"' if number == highlight else ''
        lines.append(f'<span{style}>{number:>3}  {escape(line)}</span>')
    return '<pre dir="ltr" style="text-align:left;overflow:auto"><code>' + '\n'.join(lines) + '</code></pre>'


def _feedback(answer, expected, explanation, evidence):
    right = str(answer).strip().casefold() == str(expected).strip().casefold()
    label = "נכון." if right else "כדאי לנסות שוב."
    return right, _rtl(f"<p><strong>{label}</strong> {escape(explanation)}</p>") + evidence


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
    check = widgets.Button(description="בדיקה", button_style="info")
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


def graph_walkthrough(steps):
    def render(index):
        title, explanation, filename, code = steps[index]
        return (_rtl(f"<h3>{index+1} / {len(steps)} · {escape(title)}</h3>"
                     f"<p>{escape(explanation)}</p>")
                + f'<p dir="ltr"><code>{escape(filename)}</code></p>' + _code(*code))

    if widgets is None:
        for index in range(len(steps)):
            display(HTML(render(index)))
        return
    play = widgets.Play(min=0, max=len(steps)-1, interval=3000, repeat=False)
    slider = widgets.IntSlider(min=0, max=len(steps)-1, readout=False)
    widgets.jslink((play, "value"), (slider, "value"))
    back = widgets.Button(description="הקודם")
    next_step = widgets.Button(description="הבא")
    output = widgets.HTML()

    def show(_=None):
        output.value = render(slider.value)
        back.disabled = slider.value == slider.min
        next_step.disabled = slider.value == slider.max

    back.on_click(lambda _: slider.set_trait("value", slider.value - 1))
    next_step.on_click(lambda _: slider.set_trait("value", slider.value + 1))
    slider.observe(show, names="value")
    show()
    display(widgets.VBox([widgets.HBox([back, play, next_step],
                                       layout=widgets.Layout(flex_flow="row wrap")),
                          slider, output]))
