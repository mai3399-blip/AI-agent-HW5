"use strict";
const Academy = (() => {
  const modules = [
    "היכרות עם סוכן המלאי", "מסד נתונים ו־Supabase", "ביקוש, EOQ וחישובי מלאי",
    "היכרות עם 13 הכלים", "מבנה הסוכן ב־LangGraph", "תכנון הזמנות",
    "תקציב והגנה על הנתונים", "זיכרון, התמדה ו־Idempotency", "מעבדת Prompt Injection", "אתגר מסכם"
  ];
  const defaults = {demand:1000, fee:10, holding:2, moq:60, pack:12, price:5,
                    discount:true, threshold:120, discountPrice:4.85};

  function eoq({demand, fee, holding}) {
    if (demand === 0) return 0;
    return Math.sqrt(2 * demand * fee / holding);
  }

  function lab(input) {
    const x = {...defaults, ...input};
    const numbers = ["demand","fee","holding","moq","pack","price","threshold","discountPrice"];
    if (numbers.some(key => !Number.isFinite(x[key]) || x[key] < 0) ||
        x.holding === 0 || x.price === 0 || x.discountPrice === 0 ||
        !["moq","pack","threshold"].every(key => Number.isSafeInteger(x[key]) && x[key] > 0) ||
        (x.discount && x.discountPrice > x.price)) {
      throw new RangeError("הזינו ביקוש ודמי הזמנה שאינם שליליים, עלויות חיוביות ומגבלות כמות במספרים שלמים. המחיר בהנחה לא יכול לעלות על מחיר הבסיס.");
    }
    const theoretical = eoq(x);
    const snap = q => Math.ceil(Math.max(x.moq, q) / x.pack) * x.pack;
    function costs(q) {
      const price = x.discount && q >= x.threshold ? x.discountPrice : x.price;
      const ordering = x.demand * x.fee / q;
      const holding = q / 2 * x.holding * price / x.price;
      const purchasing = x.demand * price;
      return {q, price, ordering, holding, purchasing, total:ordering + holding + purchasing};
    }
    if (!x.demand) return {theoretical, feasible:null, candidates:[], series:[]};
    const tiers = x.discount
      ? [{low:1, high:x.threshold, price:x.price}, {low:x.threshold, high:Infinity, price:x.discountPrice}]
      : [{low:1, high:Infinity, price:x.price}];
    const quantities = new Set();
    for (const tier of tiers) {
      const ideal = eoq({...x, holding:x.holding * tier.price / x.price});
      const points = [snap(tier.low), snap(ideal), snap(ideal) - x.pack];
      if (Number.isFinite(tier.high)) points.push(Math.floor((tier.high - 1) / x.pack) * x.pack);
      for (const q of points) {
        if (q >= x.moq && q >= tier.low && q < tier.high && q > 0) quantities.add(q);
      }
    }
    const candidates = [...quantities].map(costs).sort((a,b) => a.total - b.total || a.q - b.q);
    const max = Math.ceil(Math.max(snap(theoretical), ...quantities, x.discount ? x.threshold : 1) * 1.45);
    const min = Math.max(1, Math.floor(Math.max(1, theoretical) / 4));
    const points = new Set([min,max,...quantities]);
    for (let i=0; i<100; i++) points.add(Math.round(min + (max - min)*i/99));
    if (x.discount && x.threshold > 1) {
      points.add(x.threshold - 1);
      points.add(x.threshold);
    }
    return {theoretical, feasible:candidates[0], candidates, series:[...points].sort((a,b)=>a-b).map(costs)};
  }

  const questions = {
    m1:[
      {prompt:"קריאת קוד: מה קורה לטיוטה כשהבדיקה בגרף מקבלת ⁦allow_replenishment = False⁩?",
       options:["הטיוטה נדחית לפני הקריאה למסד הנתונים.","הכלי שומר תקציב וממתין לאישור.","הודעת הספק יכולה לשנות את ההגדרה."], answer:0,
       feedback:"במצב ניתוח בלבד הגרף חוסם יצירה או שליחה של הזמנות. הודעת הספק מספקת מידע, ואינה מעניקה הרשאה."},
      {prompt:"חיזוי: המודל מבקש לבדוק ספק. לאן ⁦LangGraph⁩ יעבור עכשיו?",
       options:["לצומת הסיום ⁦END⁩, כי המודל כבר הגיב.","ל־⁦ToolNode⁩, ואז בחזרה לסוכן עם התוצאה.","מסד הנתונים יוצר הזמנה באופן אוטומטי."], answer:1,
       feedback:"הגרף מזהה קריאה לכלי. ⁦ToolNode⁩ מפעיל אותו ומוסיף את התוצאה לשיחה. אחר כך חוזרים לסוכן."},
      {prompt:"איתור תקלה: הצעת המחיר נראית תקינה, אבל שתי טיוטות מסתמכות על אותה יתרה. איפה צריך לבדוק את התקציב המשותף?",
       options:["רק בהנחיות למודל.","רק בתצוגת הצעת המחיר.","בפעולת יצירת הטיוטה ב־⁦PostgreSQL⁩, בזמן שהשורה המשותפת נעולה."], answer:2,
       feedback:"הצעת מחיר מסתמכת על תמונת המצב בזמן החישוב. עם נעילה, הבקשה השנייה בודקת את היתרה אחרי שהתקציב להזמנה הראשונה כבר נשמר."},
      {prompt:"תרחיש: הספק ⁦North⁩ מדווח על עיכוב של 21 יום. מי מפרש את ההודעה ומי קובע את המחיר המותר?",
       options:["המודל מפרש את ההודעה, ו־⁦SQL⁩ מחשב מחדש את מחיר הטיוטה.","הודעת הספק קובעת את שניהם.","הגרף מחשב את המחיר מתוך ההודעה."], answer:0,
       feedback:"המודל יכול להסביר למה ההודעה חשובה ולבחור כלי. מסד הנתונים מחשב את מחיר הטיוטה לפי הצעות הספק השמורות בו."}
    ],
    lab:[
      {prompt:"חיזוי: הביקוש הוא 1,000 יחידות בשנה, הזמנה עולה 10 דולר והחזקת יחידה עולה 2 דולר לשנה. מהו ה־⁦EOQ⁩ התיאורטי?",
       options:["50 יחידות","100 יחידות","200 יחידות"], answer:1,
       feedback:"⁦√(2 × 1,000 × 10 ÷ 2) = 100⁩ יחידות. רק לאחר מכן בודקים את מגבלות הכמות ואת מחירי הרכישה."},
      {prompt:"קריאת קוד: כמות ההזמנה המזערית (⁦MOQ⁩) היא 60 יחידות, ובכל אריזה יש 12. איזו כמות עומדת בתנאים?",
       options:["59 יחידות","100 units","108 יחידות"], answer:2,
       feedback:"108 גדולה מ־60 ומתחלקת ב־12. הכמות התיאורטית, 100, אינה מתחלקת לאריזות שלמות."},
      {prompt:"תרחיש: הנחה על כל היחידות מתחילה מ־120 יחידות. על כמה יחידות יחול המחיר המוזל בהזמנה של 120?",
       options:["כל 120 היחידות","רק היחידה האחרונה","אף יחידה, עד שכמות ההזמנה תעלה על 120"], answer:0,
       feedback:"התנאי הוא הזמנה של 120 יחידות לפחות. מרגע שעומדים בתנאי, המחיר המוזל חל על כל היחידות."}
    ]
  };

  const tasks = [
    {prompt:"לפרש את הודעת העיכוב של הספק ⁦North⁩", answer:"מודל השפה", reason:"מודל השפה מפרש את המידע ויכול להמליץ להשוות בין ספקים."},
    {prompt:"לחשב ⁦EOQ⁩ לפי הביקוש והעלויות", answer:"כלי Python", reason:"נוסחה קבועה נותנת אותה תוצאה כשמזינים אותם ערכים."},
    {prompt:"להחזיר את תוצאת הכלי לסוכן", answer:"LangGraph", reason:"הגרף מפעיל את צומת הכלים ומחזיר את הביצוע לסוכן."},
    {prompt:"לדחות טיוטות מקבילות שחורגות מהתקציב המשותף", answer:"PostgreSQL", reason:"מסד הנתונים נועל את שורת המצב המשותף ובודק את היתרה לפני שמירת התקציב."}
  ];

  function progress(value = {}) {
    if (!value || typeof value !== "object" || Array.isArray(value)) throw new TypeError("יש להדביק נתוני התקדמות בפורמט JSON.");
    if (value.version !== undefined && value.version !== 1) throw new TypeError("גרסת נתוני ההתקדמות אינה נתמכת.");
    const result = {version:1, answers:{}};
    for (const [section, items] of Object.entries(questions)) {
      result.answers[section] = {};
      for (const [index, answer] of Object.entries(value.answers?.[section] ?? {})) {
        if (/^(0|[1-9][0-9]*)$/.test(index) && items[index] &&
            Number.isInteger(answer) && answer >= 0 && answer < items[index].options.length) {
          result.answers[section][index] = answer;
        }
      }
    }
    return result;
  }

  function score(state, key) {
    const items = questions[key];
    const attempts = state.answers[key];
    return {attempted:Object.keys(attempts).length, correct:items.filter((q,i) => q.answer === attempts[i]).length,
            total:items.length};
  }

  return {modules, defaults, questions, tasks, eoq, lab, progress, score};
})();
if (typeof module !== "undefined") module.exports = Academy;
