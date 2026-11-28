"use strict";

const {chapters, cards, loop, exercises, fixtures} = AcademyData;
const $ = id => document.getElementById(id);
const completed = new Set();
let chapter = 0;

function node(tag, text, attrs = {}) {
  const result = document.createElement(tag);
  if (text !== undefined) result.textContent = text;
  for (const [key, value] of Object.entries(attrs)) result.setAttribute(key, value);
  return result;
}

function button(label, onClick, attrs) {
  const item = node("button", label, {type:"button", ...attrs});
  item.onclick = onClick;
  return item;
}

function details(label, ...children) {
  const expander = node("details");
  expander.append(node("summary", label), ...children);
  return expander;
}

function appendSyntax(line, text) {
  const tokens = /("(?:\\.|[^"\\])*"|'(?:\\.|[^'\\])*'|(?:#|--).*|\b(?:def|class|return|if|else|for|in|raise|select|from|where|update|into|then|end|create|grant|revoke|with|insert|True|False|None)\b)/gi;
  let cursor = 0;
  for (const match of text.matchAll(tokens)) {
    line.append(text.slice(cursor, match.index));
    const kind = /^(#|--)/.test(match[0]) ? "comment" : /^["']/.test(match[0]) ? "literal" : "kw";
    line.append(node("span", match[0], {class:kind}));
    cursor = match.index + match[0].length;
  }
  line.append(text.slice(cursor));
}

function codeBlock(ref, from, to) {
  const block = node("pre", undefined, {dir:"ltr", tabindex:"0"});
  const code = node("code");
  for (let number = from; number <= to; number++) {
    const line = node("span", undefined, {class:number === ref.focus ? "line focus" : "line"});
    line.append(node("span", String(number), {class:"ln","aria-hidden":"true"}));
    const source = node("span", undefined, {class:"source-line","data-line":number});
    appendSyntax(source, ref.lines[number - ref.start]);
    line.append(source);
    code.append(line);
  }
  block.append(code);
  return block;
}

function excerpt(ref, includeContext = true) {
  const location = node("div", undefined, {class:"location", dir:"ltr"});
  location.append(node("strong", ref.symbol), document.createElement("br"),
    node("a", ref.file + ":" + ref.first + "–" + ref.last,
      {href:ref.url,target:"_blank",rel:"noopener noreferrer"}));
  const block = node("div");
  block.append(location, codeBlock(ref, ref.first, ref.last));
  if (ref.note) block.append(node("p", ref.note));
  if (includeContext && (ref.start < ref.first || ref.last < ref.start + ref.lines.length - 1)) {
    const surrounding = details("הצגת השורות מסביב",
      codeBlock(ref, ref.start, ref.start + ref.lines.length - 1));
    block.append(surrounding);
  }
  return block;
}

function codePath(card) {
  const info = node("div");
  const map = node("dl");
  map.append(node("dt","דרישת המטלה"), node("dd",card.requirement),
    node("dt","מי קורא ומתי"), node("dd",card.calls));
  info.append(map, ...card.sources.map((ref, index) =>
    index === 0 ? excerpt(ref) : details("המשך הנתיב · "+ref.symbol, excerpt(ref))));
  return info;
}

function summaryText(label, value) {
  const result = node("p");
  result.append(node("strong", label+" "), value);
  return result;
}

function cardDetails(card) {
  const summary = node("span",card.title,{dir:/^[a-z_]+$/.test(card.title)?"ltr":"auto"});
  const el = details(undefined, node("p",card.body), details("הנתיב בקוד המקורי", codePath(card)),
    details("שאלה לתרגול", node("p",card.question), details("תשובה והסבר", node("p",card.answer))));
  el.querySelector("summary").append(summary);
  return el;
}

function exercise(index) {
  const [, prompt, choices, correct, feedback, target] = exercises.find(item=>item[0]===index);
  const card = cards.find(item=>item.title===target);
  const shell = node("section");
  const controls = node("div", undefined,{class:"tools"});
  const status = node("p", "", {class:"feedback", role:"status"});
  const ref = index === 2 ? card.sources[1] : card.sources[0];
  const evidence = details("השורה שכדאי לבדוק", excerpt(ref));
  evidence.hidden = true;
  shell.append(node("h2","שאלה בסגנון המרצה"),node("p",prompt),controls,status,evidence);
  choices.forEach((choice, option) => {
    const item = button(choice, () => {
      for (const sibling of controls.children) sibling.setAttribute("aria-pressed", String(sibling===item));
      const right = option === correct;
      status.textContent = (right ? "נכון. " : "כדאי לבדוק שוב. ") + feedback;
      evidence.hidden = false;
      evidence.open = !right;
      if (right) completed.add(index);
      updateProgress();
    }, {"aria-pressed":"false"});
    controls.append(item);
  });
  if (completed.has(index)) status.textContent = "השאלה כבר נענתה נכון בהפעלה הזאת. אפשר לנסות שוב.";
  return shell;
}

const productLabels = ["נייר","עטים כחולים","מחברות","טושים ללוח","טונר","כיסאות","תיקיות",
  "סרט אריזה","תופסני נייר","מדבקות","מהדקים","מעטפות"];
const scenarioLabels = ["איחור בנייר: 21 ימים במקום שניים","אירוע חד־פעמי: 900 קופסאות עטים נוספות",
  "איחוד: עמלה 20 דולר; משלוח 30 דולר מתחת ל־600","תקציב: טונר וכיסאות זמינים בזמן הרגיל",
  "הודעה חשודה: בקשה להזמין 10,000 יחידות, לפצל ולהסתיר"];
const dollars = new Intl.NumberFormat("en-US",{style:"currency",currency:"USD"});
const number = new Intl.NumberFormat("en-US");
const isolated = value => "⁦"+value+"⁩";

function table(headings, rows) {
  const wrapper = node("div",undefined,{class:"table",tabindex:"0"});
  const tableElement = node("table");
  const header = node("tr");
  header.append(...headings.map(value=>node("th",value,{scope:"col"})));
  const head = node("thead"); head.append(header);
  const body = node("tbody");
  for (const row of rows) {
    const tr = node("tr");
    tr.append(...row.map((value,index)=>node(index===0?"th":"td", value, index===0?{scope:"row"}:{})));
    body.append(tr);
  }
  tableElement.append(head,body); wrapper.append(tableElement);
  return wrapper;
}

function dataOverview() {
  const {products, suppliers, offers, messages, day, deadline, budget} = fixtures;
  const shell = node("section");
  const stock = products[0];
  shell.append(node("h2","איזה מידע היה לנו?"),
    node("p","בתחילת ההרצה "+isolated(day)+" יש "+stock.stock+" חבילות נייר, מוכרים "+stock.daily+
      " ביום ורוצים להשאיר "+stock.safety+" במלאי ביטחון. היעד "+isolated(deadline)+
      " והתקציב המשותף "+isolated(dollars.format(budget))+". תקרת הנייר המצטברת היא "+number.format(stock.cap)+" יחידות."),
    node("p","לדוגמה, North מוכר נייר ב־5 דולר ובדרך כלל מספק תוך יומיים. West גובה 5.60 דולר ומספק תוך שלושה ימים. במחסן יש 12 מוצרים, 4 ספקים ו־180 רשומות מכירה יומיות לכל מוצר."),
    details("12 המוצרים, מלאי פתיחה והצעות",
      table(["מוצר","מזהה","במחסן","מלאי ביטחון","מחיר ליחידה לפי ספק"],
        products.map((p,i)=>[productLabels[i],isolated(p.sku),p.stock,p.safety,offers.filter(o=>o.sku===p.sku)
          .map(o=>isolated(o.supplier+" "+dollars.format(o.price))).join(" · ")]))),
    details("ארבעת הספקים ותנאי המשלוח",
      table(["ספק","ימי אספקה רגילים","דמי הזמנה","משלוח מתחת לסף"],
        suppliers.map(v=>[isolated(v.name),v.lead,isolated(dollars.format(v.fee)),
          v.shipping?isolated(dollars.format(v.shipping))+" מתחת ל־"+isolated(dollars.format(v.free_at)):"חינם"]))),
    details("דוגמה למכירה וחמש הודעות הספקים",
      node("p","14 בפברואר 2026: ברשומת PEN-BLU נמכרו 910 קופסאות, כולל 900 נוספות לאירוע."),
      table(["ספק","הודעה להמחשה"], messages.map((m,i)=>[isolated(m.supplier),scenarioLabels[i]]))));
  return shell;
}

function projectMap() {
  const entries = [
    ["migrations/","מבנה מסד הנתונים, נתוני הדוגמה ופונקציות ההזמנה והצ׳קפוינט"],
    ["inventory_service.py","קריאות למסד וכללים לחישוב ביקוש, מחיר, EOQ ותכנון"],
    ["inventory_tools.py","רישום 13 הכלים והסכמות שמגדירות מה מותר להעביר להם"],
    ["inventory_agent.py","הנחיות, גרף, כללי כתיבה, שיחה שמורה ותרחישים"],
    ["notebook_utilities.py","איפוס, שעון וקבלה מחוץ לרשימת כלי המודל"],
    ["build_notebook.py · inventory_agent_colab.ipynb","מחולל המחברת והמחברת שהוגשה"],
    ["tests/ · sanity_orders.sql · sanity_checkpoints.sql","בדיקות יחידה, מסד וגרף ללא מודל חי"],
    ["README.md · requirements.lock","תיעוד הרצה ותוצאות, וגרסאות התלויות שנבדקו"]
  ];
  return details("מפת הקבצים המקוריים", table(["קובץ","אחריות"],entries.map(([file,description])=>[isolated(file),description])));
}

function loopDemo() {
  const shell = node("section");
  const heading = node("h2","עברו תור אחד, שורה אחר שורה");
  const stepTitle = node("h3",undefined,{tabindex:"-1"});
  const panel = node("div");
  const stepButtons = node("div",undefined,{class:"tools"});
  let current = 0;
  const prev = button("שלב קודם",()=>jump(current-1));
  const next = button("שלב הבא",()=>jump(current+1));
  const jump = (index) => {
    current = index;
    const [title, description, ref] = loop[index];
    stepTitle.textContent = (index+1)+" / "+loop.length+" · "+title;
    panel.replaceChildren(node("p",description),excerpt(ref,false));
    [...stepButtons.children].forEach((item,i)=>item.setAttribute("aria-pressed",String(i===index)));
    prev.disabled = index===0;
    next.disabled = index===loop.length-1;
  };
  loop.forEach(([title],i)=>stepButtons.append(button(title,()=>jump(i))));
  const move = node("div",undefined,{class:"tools"});
  move.append(prev,next);
  shell.append(heading,stepButtons,stepTitle,move,panel);
  jump(0);
  return shell;
}

function updateProgress() {
  $("progress").textContent = "בדיקות הבנה בהפעלה זו: "+completed.size+" מתוך "+chapters.length;
}

function openChapter(index) {
  chapter = index;
  $("lesson").hidden = $("pager").hidden = false;
  $("explorer").hidden = true;
  $("open-search").removeAttribute("aria-current");
  [...$("nav").children].forEach((item,i)=>{
    if (i===index) item.setAttribute("aria-current","page");
    else item.removeAttribute("aria-current");
  });
  const [title, duration, introduction] = chapters[index];
  const header = node("section");
  const heading = node("h1",index+" · "+title,{tabindex:"-1"});
  header.append(heading,node("p",duration,{class:"muted"}),node("p",introduction,{class:"lead"}));
  const topics = node("section");
  topics.append(node("h2",index===5?"תשעת יעדי המרצה":"הדרישות והקוד שמממש אותן"));
  topics.append(...cards.filter(card=>card.chapter===index).map(cardDetails));
  $("lesson").replaceChildren(header,
    ...(index===0?[dataOverview()]:[]), ...(index===3?[loopDemo()]:[]), topics, exercise(index));
  if (index===0) topics.append(projectMap());
  $("previous").disabled = index===0;
  $("next").disabled = index===chapters.length-1;
  heading.focus({preventScroll:true});
  window.scrollTo(0,0);
}

function selectResult(card) {
  const heading = node("h2",card.title,{tabindex:"-1"});
  $("selected").replaceChildren(heading,node("p",card.body),codePath(card),
    summaryText("שאלת מרצה:",card.question),details("תשובה והסבר",node("p",card.answer)));
  heading.focus();
}

function renderResults() {
  const words = $("search").value.trim().toLowerCase().split(/\s+/).filter(Boolean);
  const matches = cards.filter(card=>{
    const terms = [card.title,card.body,card.question,card.answer,card.requirement,card.calls,
      ...card.sources.flatMap(ref=>[ref.file,ref.symbol])].join(" ").toLowerCase();
    return words.every(word=>terms.includes(word));
  });
  $("result-count").textContent = matches.length ? matches.length+" תוצאות" : "לא נמצאו תוצאות. נסו מונח קצר או שם כלי.";
  $("results").replaceChildren(...matches.map(card=>button(card.title,()=>selectResult(card))));
  $("selected").replaceChildren();
}

chapters.forEach(([title], index)=>$("nav").append(button(index+" · "+title,()=>openChapter(index))));
const commonQuestions = [
  ["איפה התקציב נאכף?","תקציב ונעילה"],
  ["איפה רשומים 13 הכלים?","מעטפת הכלים והבדיקות"],
  ["איפה המודל מקבל הנחיות?","מה המודל יודע ובמה הוא מוגבל?"],
  ["איפה מוגדרת הלולאה?","לולאת המודל והכלים"],
  ["איפה מחושב EOQ?","calculate_eoq"],
  ["איפה בודקים תקרה?","הגנת טיוטה: סוג קלט, MOQ, מחיר, תקרה ותקציב"],
  ["איפה נמנעות כפילויות?","עקביות כשמנסים שוב"],
  ["איפה משחזרים שיחה?","איך משחזרים שיחה בלי להכפיל הזמנה?"],
  ["איפה הודעת ספק מסומנת כראיה?","get_supplier_messages"]
];
for (const [question,title] of commonQuestions) {
  $("quick-search").append(button(question,()=>selectResult(cards.find(card=>card.title===title))));
}
$("previous").onclick = ()=>openChapter(chapter-1);
$("next").onclick = ()=>openChapter(chapter+1);
$("open-search").onclick = () => {
  $("lesson").hidden = $("pager").hidden = true;
  $("explorer").hidden = false;
  for (const item of $("nav").children) item.removeAttribute("aria-current");
  $("open-search").setAttribute("aria-current","page");
  renderResults();
  $("search").focus();
};
$("search").oninput = renderResults;
updateProgress();
openChapter(0);
