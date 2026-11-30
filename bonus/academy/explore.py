# תאי הדגמה בלבד. כל הערכים מקומיים; מקור קוד מוצג כטקסט.
from datetime import date, timedelta
from decimal import Decimal


def _p(text):
    return f"<p>{escape(str(text))}</p>"


def _rows(headings, rows):
    return tutor_table(headings, rows)


def _path(names, active):
    def chip(name):
        background, foreground = ("#125a64", "white") if name in active else ("#edf3f8", "#162d41")
        current = ' aria-current="step"' if name in active else ""
        return (f'<span{current} style="display:inline-block;background:{background};color:{foreground};'
                f'border-radius:8px;padding:.32em .62em;margin:.15em">{escape(name)}</span>')
    return _rtl(" ← ".join(chip(name) for name in names))


def _source(filename, snippet):
    return f'<p dir="ltr"><code>{escape(filename)}</code></p>' + _code(*snippet)


def _selector(label, options, render, *, buttons=False):
    if widgets is None:
        for title, value in options:
            display(HTML(_rtl(f"<h4>{escape(title)}</h4>") + render(value)))
        return
    output = widgets.HTML(value=render(options[0][1]))
    heading = widgets.HTML(value=_rtl(tutor_label("בואו נחקור") + tutor_title(label)))
    if buttons:
        controls = []
        for title, value in options:
            button = widgets.Button(description=title, layout=widgets.Layout(width="auto", height="36px", margin="2px"),
                                    style={"button_color": "#e6f3f5"})
            def choose(_, selected=value):
                output.value = render(selected)
                for control in controls:
                    control.style.button_color = "#bdece4" if control is _ else "#e6f3f5"
            button.on_click(choose)
            controls.append(button)
        controls[0].style.button_color = "#bdece4"
        choices = widgets.HBox(controls, layout=widgets.Layout(flex_flow="row wrap"))
    else:
        choices = widgets.Dropdown(options=options, layout=widgets.Layout(width="min(100%, 44rem)"))
        choices.observe(lambda change: output.set_trait("value", render(change["new"])), names="value")
    display(widgets.VBox([heading, choices, output]))


def architecture(components, journey):
    names = list(components)

    def render(name):
        role, reason, example, connections, filename, snippet = components[name]
        return (_path(names, {name}) + _rtl(_rows(["תפקיד", "למה צריך אותו"], [(role, reason)]) +
                _p(example) + _p(connections)) + _source(filename, snippet))

    _selector("לחצי על רכיב כדי לראות מה נכנס אליו ומה הוא מחזיר",
              [(name, name) for name in names], render, buttons=True)
    _play_steps(journey, lambda step: _path(names, set(step[0])) + _rtl(_p(step[1])),
                "מעקב מקומי אחר בקשת מלאי")


def _data_view(fixtures, sku, supplier, days, scenario="all"):
    product = next(item for item in fixtures["products"] if item["sku"] == sku)
    offers = [item for item in fixtures["offers"] if item["sku"] == sku
              and (supplier == "all" or item["supplier"] == supplier)]
    suppliers = {item["code"]: item for item in fixtures["suppliers"]}
    messages = []
    for item in fixtures["messages"]:
        if (sku in item["skus"] and (supplier == "all" or supplier == item["supplier"])
                and (scenario == "all" or scenario == item["scenario"])):
            messages.append((item["scenario"], item["supplier"], item["he"], item["text"]))
    stats = [
        ("במחסן · זמין כרגע", product["stock"]),
        ("מלאי ביטחון · כרית למקרה שחסר", product["safety"]),
        ("קצב פתיחה · יחידות ליום בנתוני הדוגמה", product["daily"]),
        ("תקרה · סך היחידות שאפשר לשמור להזמנות בכל ההרצה", product["cap"]),
    ]
    offer_rows = []
    for offer in offers:
        terms = suppliers[offer["supplier"]]
        tier = offer["tier"]
        offer_rows.append((terms["name"], f'${offer["price"]:.2f}', offer["pack"], offer["moq"],
                           terms["lead"], f'${terms["fee"]} + ${terms["shipping"]} מתחת ל־${terms["free_at"]}',
                           f'${terms["minimum"]}',
                           "—" if tier is None else f'${tier["price"]:.2f} החל מ־{tier["threshold"]}'))
    sales = product["sales"][:days]
    date_rows = [(row["date"], row["quantity"], "חריגה" if row["annotated"] else "") for row in sales[:12]]
    annotation = product["event"]
    if annotation and annotation in sales and annotation not in sales[:12]:
        date_rows.append((annotation["date"], annotation["quantity"], "חריגה · הוצגה גם מעבר ל־12 שורות"))
    active = fixtures["active_skus"].get(scenario)
    state = "תצוגה מכל התרחישים" if active is None else (
        f"{scenario} · המוצר פעיל" if sku in active else f"{scenario} · המוצר אינו פעיל בהרצה זו")
    return _rtl(
        f'<h3 dir="ltr">{escape(product["name"])} · {escape(sku)}</h3>' + _rows(["שדה", "ערך"], stats) +
        _p(f'תאריך פתיחה {fixtures["day"]} · יעד {fixtures["deadline"]} · תקציב משותף ${fixtures["budget"]:,}') +
        _p(state + " · בנתוני הפתיחה עדיין אין הזמנות או תקציב שמור.") +
        "<h4>הצעות ספק · מחיר ליחידה ב־USD</h4>" +
        (_rows(["ספק", "מחיר", "אריזה", "MOQ", "ימים רגילים", "עמלה ומשלוח", "מינימום כספי", "הנחה לכל היחידות"], offer_rows)
         if offer_rows else _p("הספק שנבחר אינו מציע את המוצר.")) +
        f"<h4>מכירות · {days} ימים, {sum(row['quantity'] for row in sales):,} יחידות</h4>" +
        _p("עד 12 הרשומות האחרונות בחלון, בתוספת רשומה חריגה אם יש. החיתוך כאן לצורך עיון.") +
        _rows(["תאריך", "יחידות", "הערה"], date_rows) +
        "<h4>הודעות רלוונטיות לתרחישים</h4>" +
        (_rows(["תרחיש", "ספק", "הסבר", "טקסט מקורי — ראיה בלבד"], messages)
         if messages else _p("אין הודעה שמתאימה לבחירה.")) +
        _p("נתוני ההצעות הקבועים נשארים ללא שינוי; הודעת North משנה את זמן האספקה בפועל רק בתרחיש האיחור.")
    )


def data_explorer(fixtures):
    if widgets is None:
        display(HTML(_data_view(fixtures, "paper", "all", 30)))
        return
    product = widgets.Dropdown(options=[(p["sku"], p["sku"]) for p in fixtures["products"]], value="paper")
    supplier = widgets.Dropdown(options=[("כל הספקים", "all")] +
                                [(s["name"], s["code"]) for s in fixtures["suppliers"]])
    days = widgets.Dropdown(options=[(f"{n} ימים", n) for n in (7, 30, 90, 180)], value=30)
    scenario = widgets.Dropdown(options=[("כל התרחישים", "all")] +
                                [(name, name) for name in fixtures["active_skus"]])
    output = widgets.HTML()

    def render(_=None):
        output.value = _data_view(fixtures, product.value, supplier.value, days.value, scenario.value)

    controls = []
    for label, item in (("מוצר", product), ("ספק", supplier), ("חלון מכירות", days), ("תרחיש", scenario)):
        item.observe(render, names="value")
        controls.append(widgets.VBox([widgets.HTML(value=_rtl(label)), item]))
    render()
    display(widgets.VBox([widgets.HBox(controls, layout=widgets.Layout(flex_flow="row wrap")), output]))


def database_map(tables):
    names = list(tables)
    def render(name):
        purpose, relation, keys, example, related, location, snippet = tables[name]
        return (_path(names, {name, *related}) + _rtl(_p(f"נבחרה {name}. הטבלאות המודגשות מקושרות אליה.") +
                _p(purpose) + _p(relation) + _p(keys) + _p(example)) + _source(location, snippet)
                + _rtl(_p("קשרים ישירים: " + (" · ".join(related) or "אין מפתח זר ישיר."))))
    _selector("בחרי טבלה. ההדגשה מציגה את שכנותיה בקשרי מפתח זר",
              [(name, name) for name in names], render, buttons=True)


def schema_map(schemas):
    def render(name):
        title, purpose, example, explanation, filename, snippet = schemas[name]
        return (_path(list(schemas), {name}) + tutor_panel(tutor_label("שני אזורים · מסד אחד") +
                tutor_title(title) + _p(purpose) + _p(example)) +
                _source(filename, snippet) + tutor_panel(_p(explanation), tint="#eaf7f2"))
    _selector("בחרי אזור כדי לראות מה נשמר בו", [(name, name) for name in schemas], render, buttons=True)


def code_lesson(choices):
    def render(index):
        _, filename, snippet, action, syntax, requirement, impact, counterfactual = choices[index]
        return (_source(filename, snippet) + _rtl(_rows(["מה השורה עושה", "איך לקרוא את התחביר"],
                [(action, syntax)]) + _p("מה זה מבטיח · " + requirement) +
                _p(("בלי השורה · " if counterfactual else "בדיקת הבנה · ") + impact)))

    _selector("בחרי שורה או ביטוי והסבירי בקול לפני שתקראי את הפירוש",
              [(entry[0], index) for index, entry in enumerate(choices)], render,
              buttons=any(choice[0] == "primary key" for choice in choices))


def tool_lesson(name, overview, execution, question_text, answer_text, filename, snippet):
    def render(step):
        if step == 0:
            return _rtl(_p("מתי קוראים לכלי, מה נכנס ומה חוזר") + _p(overview))
        if step == 1:
            return _source(filename, snippet) + _rtl(_p(execution))
        return _rtl(_p(question_text) + "<details><summary>בדקי מה הכלי מבטיח</summary>" +
                    _p(answer_text) + "</details>")
    _selector(name, [("קלט ופלט", 0), ("עקבי אחר הקוד", 1), ("מה מובטח?", 2)], render, buttons=True)


def demand_preview(total, excluded_quantity, day, filename, snippet):
    def render(exclude):
        units = total - excluded_quantity if exclude else total
        average = Decimal(units) / 90
        return _rtl(_p("המחשה מקומית של קלט ופלט מתוך נתוני PEN-BLU.") +
                    _rows(["קלט להחרגה", "יחידות בחלון", "ימים", "ביקוש יומי", "אומדן שנתי"],
                          [(day if exclude else "ללא החרגה", units, 90, f"{average:.4f}", f"{average * 365:.2f}")]) +
                    _p("האומדן המקורי בודק שהרשומה מסומנת ושהתאריך בחלון. כאן מתנסים רק עם הרשומה החוקית שנבחרה.")) + _source(filename, snippet)
    _selector("שני את קלט ההחרגה וחזי מה יקרה למכנה",
              [("כל הרשומות", False), ("החרגת 14 בפברואר", True)], render, buttons=True)


def _play_steps(steps, render, title):
    if widgets is None:
        for step in steps:
            display(HTML(render(step)))
        return
    play = widgets.Play(min=0, max=len(steps)-1, interval=3200, repeat=False)
    slider = widgets.IntSlider(min=0, max=len(steps)-1, readout=False)
    widgets.jslink((play, "value"), (slider, "value"))
    back = widgets.Button(description="הקודם")
    upcoming = widgets.Button(description="הבא")
    restart = widgets.Button(description="התחלה מחדש")
    view = widgets.HTML()
    def show(_=None):
        view.value = _rtl(f"<strong>{escape(title)} · {slider.value+1}/{len(steps)}</strong>") + render(steps[slider.value])
        back.disabled = slider.value == 0
        upcoming.disabled = slider.value == slider.max
    back.on_click(lambda _: slider.set_trait("value", slider.value - 1))
    upcoming.on_click(lambda _: slider.set_trait("value", slider.value + 1))
    def reset(_):
        play.playing = False
        play.value = slider.value = 0
    restart.on_click(reset)
    slider.observe(show, names="value")
    show()
    display(widgets.VBox([widgets.HBox([back, play, upcoming, restart],
                                       layout=widgets.Layout(flex_flow="row wrap")), slider, view]))


def trace_lesson(steps):
    def render(step):
        title, explanation, filename, snippet, active, incoming, outgoing, next_step = step
        return (_path(["START", "agent", "ToolNode", "END"], {active}) +
                _rtl(f"<h3>{escape(title)}</h3>" + _p(explanation) +
                     _rows(["קלט", "פלט", "לאן ממשיכים ולמה"], [(incoming, outgoing, next_step)])) +
                _source(filename, snippet))
    _play_steps(steps, render, "תור מתוסרט · ללא מודל או מסד")


def scenario_lesson(title, steps):
    def render(index):
        heading, text, references = steps[index]
        return (_rtl(f"<h3>{escape(heading)}</h3>" + _p(text)) +
                "".join(_source(location, snippet) for location, snippet in references))
    _selector(title, [(heading, i) for i, (heading, _, _) in enumerate(steps)], render, buttons=True)


def experiment_view(kind, values, facts):
    if kind == "demand":
        daily, = values
        return ("נדחה: ביקוש יומי שלילי מפר את תנאי CHECK." if daily < 0 else
                "עובר את בדיקת הביקוש היומי. עדיין נדרשים שאר שדות המוצר.")
    if kind == "order":
        qty, reserved = values
        cap, moq, pack = facts
        reasons = []
        if qty < moq:
            reasons.append(f"כמות מזערית {moq}")
        if qty % pack:
            reasons.append(f"נדרשות אריזות של {pack}")
        if reserved + qty > cap:
            reasons.append(f"סך {reserved+qty:,} עובר את תקרת {cap:,}")
        return " · ".join(reasons) if reasons else "עובר את בדיקות האריזה, המינימום והתקרה שהודגמו."
    if kind == "delivery":
        lead, = values
        day, deadline, on_hand, daily = facts
        arrival = date.fromisoformat(day) + timedelta(days=lead)
        risk = "המלאי ההתחלתי לא מכסה את כל ימי ההמתנה" if lead * daily > on_hand else "המלאי ההתחלתי מכסה את ימי ההמתנה"
        return f"הגעה {arrival.isoformat()} · {'עד היעד' if arrival.isoformat() <= deadline else 'אחרי היעד'} · {risk}."
    if kind == "repeat":
        repeat_qty, = values
        original, = facts
        return ("מוחזרת טיוטה קיימת, בלי הגדלת הכמות השמורה." if repeat_qty == original else
                "אותו מפתח עם כמות שונה: הטיוטה החוזרת נדחית.")
    first, second = values
    budget, = facts
    if first > budget:
        return "הראשונה נדחית כי היא חורגת מהתקציב. השנייה תיבדק מול מלוא היתרה."
    remaining = budget - first
    return f"אחרי הראשונה נשארו ${remaining:,}. " + ("השנייה עוברת את בדיקת התקציב." if second <= remaining else "השנייה נדחית בבדיקת התקציב.")


def local_experiment(kind, parameters, facts, explanation, location, snippet):
    def render(values):
        return (_rtl(_p("הדמיה מקומית · " + explanation) +
                     _p(experiment_view(kind, values, facts))) + _source(location, snippet))
    if widgets is None:
        display(HTML(render([item[1] for item in parameters])))
        return
    inputs = [widgets.BoundedIntText(value=value, min=lower, max=upper) for _, value, lower, upper in parameters]
    labels = [widgets.VBox([widgets.HTML(value=_rtl(escape(label))), item])
              for (label, _, _, _), item in zip(parameters, inputs)]
    output = widgets.HTML()
    def show(_=None):
        output.value = render([item.value for item in inputs])
    for item in inputs:
        item.observe(show, names="value")
    show()
    display(widgets.VBox([widgets.HBox(labels, layout=widgets.Layout(flex_flow="row wrap")), output]))
