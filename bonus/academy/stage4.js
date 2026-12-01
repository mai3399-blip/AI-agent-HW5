function chapterFour(data) {
  const sourcesLabel = "קטעי מקור ובדיקות";
  const source = ([location, excerpt]) => {
    const view = snippet(location, excerpt, line => {
      view.querySelectorAll(".source-line").forEach(row => {
        row.classList.toggle("active", Number(row.dataset.line) === line);
      });
    });
    return view;
  };
  const sources = refs => {
    const body = box("offset");
    for (const ref of refs) body.append(fold(ref[0].split(" · ")[1], source(ref)));
    return body;
  };
  const steps = entries => tabs(entries.map((entry, index) => [`${index + 1} · ${entry[0]}`, entry]),
    ([title, text, ref]) => {
      const body = box("card");
      body.append(h(title), p(text));
      if (ref) body.append(fold("התא המקורי", source(ref)));
      return body;
    });
  const workflow = () => {
    const body = box("card");
    body.append(h("מה כל בדיקה מספרת לנו?"),
      p("תשובה משכנעת מהמודל יכולה להסתיר חישוב שגוי, כלי שנכשל או הזמנה שלא נכתבה. לכן בדקנו את החישובים, את המסד, את מסלול השיחה ואת התוצאה העסקית בנפרד."),
      tabs(data.tests, text => p(text)),
      h("איך הרצנו את המחברת המקורית?"),
      p("בחרי שלב כדי לקרוא מה הפעיל אותו ולפתוח את התא המקורי. כאן מוצג רק הסבר מקומי. הפעולות המקוריות שדורשות מודל או מסד אינן מופעלות."),
      steps(data.steps));
    return body;
  };
  const scenarios = () => tabs(data.scenarios.map(row => [row[1], row]), row => {
    const [, name, goal, initial, prompt, mode, expected, calls, comparison, limit, refs] = row;
    const body = box("card");
    const request = box("offset");
    request.append(p(initial), p(goal),
      p(mode ? "מצב מקורי: מותר חידוש מלאי מדומה." : "מצב מקורי: ניתוח בלבד, יצירה ושליחה חסומות."),
      fold("הבקשה המקורית למודל באנגלית", node("pre", prompt, {dir:"ltr", tabindex:"0"})),
      fold("מה ציפינו לראות?", p(expected)));
    const observed = box("offset");
    observed.append(p("אלה תוצאות שתועדו ב־Colab. לא נשמר תמליל מלא במחברת, ולכן התיאור מסכם את מה שתועד."),
      table(["מדד", "נקודת השוואה", "תוצאה בפועל"], comparison), p(limit));
    const evidence = box("offset");
    evidence.append(p("בדיקות הקבלה בתיעוד סומנו כעוברות. קוד המחברת מציג מצב וחישובי ייחוס. בדיקת PostgreSQL נפרדת מפעילה פעולות ו־asserts בלי המודל החי."),
      fold(sourcesLabel, sources(refs)));
    const trace = box("offset");
    trace.append(p("אלה פעולות וערכים שנרשמו בסיכום, בלי להשלים קריאות או תשובות שלא נשמרו."));
    for (const [tool, result] of calls) trace.append(fold(tool, p(result)));
    body.append(h(name), tabs([
      ["1 · מצב ובקשה", request],
      ["2 · כלים וראיות", trace],
      ["3 · התוצאה בפועל", observed],
      ["4 · בדיקות וקוד", evidence],
    ], content => content));
    return body;
  });
  const operations = () => {
    const body = box("card");
    const controls = tabs(data.controls.map(control => [control[0], control]), control => {
      const [name, , off, on, inactive, active, operation, effects, ref] = control;
      const panel = box("offset");
      panel.append(node("h4", name, {dir:"ltr"}), p(operation),
        tabs([[off, inactive], [on, active]], result => p(result)), p(effects),
        fold("התנאי בתא המקורי", source(ref)));
      if (["replenishment_requested", "follow_up_requests_replenishment"].includes(name)) {
        panel.append(fold("איך הגרף חוסם כתיבה?", source(data.guard)));
      }
      return panel;
    });
    body.append(h("מתי משנים ערך בתא?"),
      p("ערכי ברירת המחדל שומרים על המחברת בזמן הרצה כוללת. השינוי כאן מציג הסבר. מועדי ההחלפה המדויקים בהרצות המקוריות לא נשמרו."),
      controls, h("מה נשמר ומה משתנה?"),
      tabs(data.reliability.map(entry => [entry[0], entry]), ([title, text, boundary, states, refs]) => {
        const panel = box("offset");
        panel.append(h(title), p(text), p(boundary), steps(states), sources(refs));
        return panel;
      }));
    return body;
  };
  const tests = () => {
    const testCases = [
      ["שלושה מוצרים מאותו ספק, 100 מכל מוצר.", "מחשבים שלוש הזמנות נפרדות והזמנה אחת.", "ה־assert משווה ל־750 מול 620 דולר.", "הבדיקה המקומית דווחה כעוברת. היא בודקת שהעמלה והמשלוח מחושבים ברמת הזמנה."],
      ["שני חיבורים לאותו תקציב של 20,000 דולר.", "שני תהליכים מנסים לשריין טונר וכיסאות בסכום מצטבר של 20,010 דולר.", "החיבור השני ממתין ואחרי השחרור מקבל שגיאת תקציב.", "בדיקת PostgreSQL המבודדת דווחה כעוברת. נעילה מונעת משתי בקשות להסתמך על אותה יתרה פנויה."],
      ["גרף עם מודל מתוסרט ורשימת כלים ידועה.", "המודל קורא ומנסה לכתוב לפי מצב השיחה.", "בדיקות ה־assert בוחנות קריאות כלי, מפתח בקשה ותוצאות שמורות.", "הבדיקה המקומית דווחה כעוברת. היא בודקת את החיבור בין הרכיבים בלי להתבסס על תשובת מודל חי."],
      ["מודל מוגדר והתקנה מקורית ב־Colab.", "מבקשים מהמודל להפעיל כלי אימות קטן.", "נבדקים שם הכלי והערך שנשלח אליו.", "האימות החי עבר. בנפרד אושרה קבלת 13 הגדרות הכלים ושוחזרה תשובה אחרי אתחול Colab."],
      ["דמו מאופס ושיחה חדשה לכל תרחיש.", "מפעילים בקשה ובודקים מלאי, הזמנות או החלטות לפי המקרה.", "משווים את התוצאה לתנאי הקבלה, כולל היעדר הזמנות בבקשות ניתוח.", "חמש בדיקות הקבלה דווחו כעוברות. באיחור ובאיחוד חלק מקריאות הכלים נכשלו והסוכן המשיך."],
    ];
    const body = box("card");
    body.append(p("תיעוד ההגשה המקורית מבחין בין 90 בדיקות מקומיות שעברו לבין חמש הרצות Colab. בחרי סוג בדיקה והתבונני בשורה שבודקת את התוצאה."),
      tabs(data.tests.map(([name], index) => [name, index]), index => {
        const panel = box("offset");
        panel.append(table(["שלב", "משמעות"], ["תנאי פתיחה", "פעולה", "ציפייה או תנאי בדיקה", "מה תועד ולמה זה חשוב"]
          .map((name, i) => [name, testCases[index][i]])),
          fold("פתחי את הקוד או את תיעוד ההרצה", source(data.proof[index])));
        return panel;
      }));
    return body;
  };
  return tabs([
    ["איך בדקנו את המערכת?", workflow],
    ["חמשת התרחישים והתוצאות בפועל", scenarios],
    ["איפוס, הזזת שעון, קליטת הזמנות והמשך שיחה", operations],
    ["הבדיקות בקוד והמשמעות שלהן", tests],
  ], render => render());
}
