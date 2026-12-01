"use strict";
const chapters = JSON.parse(document.querySelector("#lesson-data").textContent);
const $ = id => document.getElementById(id);
const node = (tag, text, attrs = {}) => {
  const el = document.createElement(tag);
  if (text !== undefined) el.textContent = text;
  for (const [key, value] of Object.entries(attrs)) el.setAttribute(key, value);
  return el;
};
const box = (className = "card") => node("div", undefined, {class:className});
const p = text => node("p", text);
const h = text => node("h3", text);
const button = (text, fn) => {
  const el = node("button", text, {type:"button"});
  el.addEventListener("click",fn);
  return el;
};
const fold = (title, body) => {
  const el = node("details");
  el.append(node("summary",title),body);
  return el;
};
let chapter = 0;
let subject = 0;
const complete = new Set();
const timers = new Set();
const total = chapters.reduce((sum,item)=>sum+item.sections.length,0);

function select(values, change) {
  const field = node("select");
  for (const [label,value] of values) field.append(node("option",label,{value}));
  field.onchange = () => change(field.value);
  return field;
}
function label(text, control) {
  const el = node("label");
  control.setAttribute("aria-label",text);
  el.append(node("span",text),control);
  return el;
}
function tabs(options, render) {
  const host = box("offset"), row = box("controls"), panel = box("offset");
  const choose = index => {
    [...row.children].forEach((item,i)=>item.setAttribute("aria-pressed",String(index===i)));
    panel.replaceChildren(render(options[index][1],index));
  };
  options.forEach(([name],index)=>row.append(button(name,()=>choose(index))));
  host.append(row,panel);
  choose(0);
  return host;
}
function grid(entries) {
  const wrap = box("stats");
  for (const [name,value] of entries) {
    const cell = box("stat");
    cell.append(node("span",name),node("strong",value,{dir:"auto"}));
    wrap.append(cell);
  }
  return wrap;
}
function table(headers, data) {
  const wrap = box("table-wrap"), table = node("table"), head = node("thead"), body = node("tbody");
  const header = node("tr");
  headers.forEach(name=>header.append(node("th",name,{scope:"col"})));
  head.append(header);
  for (const row of data) {
    const line = node("tr");
    row.forEach(value=>line.append(node("td",value,{dir:"auto"})));
    body.append(line);
  }
  table.append(head,body); wrap.append(table);
  return wrap;
}
function flow(names, active) {
  const row = box("flow");
  names.forEach((name,index)=>{
    if (index) row.append(node("span","←",{"aria-hidden":"true"}));
    const item = node("span",name,{class:active.includes(name)?"node active":"node",dir:"auto"});
    if (active.includes(name)) item.setAttribute("aria-current","step");
    row.append(item);
  });
  return row;
}
function snippet(location, [source, start, focus], onLine) {
  const output = box("offset");
  if (location) output.append(node("div",location,{class:"location",dir:"ltr"}));
  const pre = node("pre",undefined,{dir:"ltr",tabindex:"0"}), code = node("code");
  source.split("\n").forEach((text,index)=>{
    const number = start+index;
    const line = node("span",undefined,{class:"source-line"+(focus===number?" active":""),"data-line":number});
    line.append(node("span",String(number),{class:"ln","aria-hidden":"true"}));
    const pieces = text.split(/("(?:\\.|[^"\\])*"|'(?:\\.|[^'\\])*'|\b(?:def|if|then|select|from|where|for|return|create|table|check|not|null|key|raise|class)\b)/gi);
    const colored = node("span");
    pieces.forEach((piece,i)=>{
      const word = node("span",piece);
      if (i%2) word.style.color = /^["']/.test(piece)?"#903b24":"#264fa4";
      colored.append(word);
    });
    if (onLine) {
      const link = button("",()=>onLine(number));
      link.append(colored);
      link.setAttribute("aria-label","שורה "+number);
      link.style.cssText="font:inherit;min-height:0;border:0;padding:0 4px;color:inherit;background:transparent;text-align:left";
      line.append(link);
    } else line.append(colored);
    code.append(line);
  });
  pre.append(code); output.append(pre);
  return output;
}
function animation(steps, render) {
  const wrap = box("offset"), controls = box("controls"), panel = box("offset"), counter = node("strong",undefined,{dir:"ltr"});
  let index = 0, timer = null;
  const stop = () => {
    if (timer !== null) { clearInterval(timer); timers.delete(timer); timer = null; }
    start.disabled = false; pause.disabled = true;
  };
  const show = () => {
    counter.textContent = `${index+1} / ${steps.length}`;
    panel.replaceChildren(render(steps[index],index));
    back.disabled = index===0; next.disabled = index===steps.length-1;
  };
  const shift = delta => { index = Math.max(0,Math.min(steps.length-1,index+delta)); show(); };
  const start = button("▶ ניגון",()=>{
    if (index===steps.length-1) {index=0;show();}
    start.disabled=true; pause.disabled=false;
    timer = setInterval(()=>{shift(1);if(index===steps.length-1)stop();},2000);
    timers.add(timer);
  });
  const pause = button("השהיה",stop);
  const back = button("הקודם",()=>{stop();shift(-1);});
  const next = button("הבא",()=>{stop();shift(1);});
  const reset = button("מהתחלה",()=>{stop();index=0;show();});
  pause.disabled=true;
  controls.append(start,pause,back,next,reset,counter);wrap.append(controls,panel);show();
  return wrap;
}
const money = value => new Intl.NumberFormat("en-US",{style:"currency",currency:"USD"}).format(value);
const grouped = value => new Intl.NumberFormat("en-US").format(value);

const activities = {
  architecture(components, journey) {
    const wrap = box("offset"), names = Object.keys(components);
    wrap.append(h("איך בקשה הופכת לפעולה?"), tabs(names.map(name=>[name,name]),name=>{
      const [role, reason, example, links, location, source] = components[name], panel = box("offset");
      panel.append(flow(names,[name]),h(role),p(reason),p(example),p(links),fold("איפה זה נמצא בקוד?",snippet(location,source)));
      return panel;
    }),h("עקבי אחר בקשת מלאי אחת"),
    animation(journey,([active,text])=>{const panel=box("offset");panel.append(flow(names,active),p(text));return panel;}));
    return wrap;
  },
  schema_map(schemas) {
    return tabs(Object.keys(schemas).map(name=>[name,name]),name=>{
      const [title,purpose,example,explanation,location,source]=schemas[name], panel=box("offset");
      panel.append(flow(Object.keys(schemas),[name]),h(title),p(purpose),p(example),snippet(location,source),p(explanation));
      return panel;
    });
  },
  database_map(tables) {
    return tabs(Object.keys(tables).map(name=>[name,name]),name=>{
      const [purpose,relation,keys,example,related,location,source]=tables[name],panel=box("offset");
      panel.append(flow([name,...related],[name]),h(name),p(purpose),p(relation),p(keys),p(example),
        snippet(location,source),p("הטבלאות המוצגות מקושרות דרך מפתחות. חפשי בקוד את REFERENCES."));
      return panel;
    });
  },
  code_lesson(entries) {
    let selected=0;
    const wrap=box("offset"), controls=box("controls"), piece=box("offset");
    function show(index) {
      selected=index;
      const [,location,source,action,syntax,requirement,impact,counterfactual]=entries[index];
      [...controls.children].forEach((el,i)=>el.setAttribute("aria-pressed",String(i===index)));
      const note=box("effect");
      note.append(h("מה השורה עושה?"),p(action),h("איך קוראים אותה?"),p(syntax),p(requirement),
        p((counterfactual?"אם נשמיט את הבדיקה: ":"בדקי שהבנת: ")+impact));
      piece.replaceChildren(snippet(location,source,line=>{
        const candidates=entries.map((entry,i)=>[entry,i]).filter(([entry])=>
          entry[1].split(":")[0]===location.split(":")[0] && entry[2][2]===line);
        if(candidates.length) {
          show(candidates.find(([,i])=>i>selected)?.[1] ?? candidates[0][1]);
        } else {
          note.replaceChildren(p(`שורה ${line} נותנת הקשר. בחרי ביטוי מסומן כדי לקרוא את ההסבר המלא.`));
        }
      }),note);
    }
    entries.forEach(([title],i)=>controls.append(button(title,()=>show(i))));
    wrap.append(h("איפה זה נמצא בקוד?"),p("בחרי ביטוי או לחצי על שורה בקטע המקורי."),controls,piece);
    show(0);return wrap;
  },
  tool_lesson(name, overview, execution, question, answer, location, source) {
    const panel=box("offset");
    panel.append(node("h3",name,{dir:"ltr"}),tabs([["קלט ופלט",0],["עקבי אחר הקוד",1],["מה מובטח?",2]],id=>{
      const body=box("offset");
      if(id===0) body.append(p(overview));
      if(id===1) body.append(snippet(location,source),p(execution));
      if(id===2) body.append(p(question),fold("גילוי והסבר",p(answer)));
      return body;
    }));
    return panel;
  },
  trace_lesson(steps) {
    return animation(steps,([title,explanation,location,source,active,incoming,outgoing,next])=>{
      const panel=box("offset");
      panel.append(flow(["START","agent","ToolNode","END"],[active]),h(title),p(explanation),
        table(["קלט","פלט","למה ממשיכים מכאן"],[[incoming,outgoing,next]]),snippet(location,source));
      return panel;
    });
  },
  scenario_lesson(title, steps) {
    const panel=box("offset");
    panel.append(h(title),tabs(steps.map(([label,text,refs])=>[label,[text,refs]]),([text,refs])=>{
      const body=box("offset");body.append(p(text),...refs.map(([loc,source])=>snippet(loc,source)));return body;
    }));return panel;
  },
  lifecycle(stages) {
    return tabs(stages.map(stage=>[stage[0],stage]),([name,note,stock,inbound,location,source])=>{
      const panel=box("offset");
      panel.append(flow(stages.map(row=>row[0]),[name]),p("המחשה מקומית על בסיס בדיקת המסד המבודדת של הזמנת נייר."),
        grid([["במחסן",stock],["בדרך",inbound]]),p(note),snippet(location,source));
      return panel;
    });
  },
  basket_compare(lines, [fee, shipping, threshold], location, source) {
    const cents=lines.map(([,qty,price])=>qty*Math.round(price*100));
    const cost=groups=>groups.reduce((sum,subtotal)=>sum+subtotal+fee*100+(subtotal<threshold*100?shipping*100:0),0);
    const combined=cost([cents.reduce((a,b)=>a+b,0)]), split=cost(cents);
    return tabs([["שלוש הזמנות",false],["סל אחד",true]],merge=>{
      const panel=box("offset");
      panel.append(grid([["לתשלום",money((merge?combined:split)/100)],["מספר עמלות",merge?1:3]]),
        p(merge?`הסכום המשותף עובר את סף המשלוח. חיסכון: ${money((split-combined)/100)}.`:
          "בודקים את סף המשלוח לכל הזמנה בנפרד. לחצי על סל אחד כדי לראות מה משתנה."),
        snippet(location,source));
      return panel;
    });
  },
  question(prompt, choices, expected, explanation, source) {
    const pane=box("offset"), result=box("feedback"), line=box("controls");
    const field=choices?select([["בחרי תשובה",""],...choices.map(x=>[x,x])],()=>{}):node("input",undefined,{type:"text",autocomplete:"off",placeholder:"תשובה קצרה"});
    const feedback = reveal => {
      const answer=field.value.trim(), correct=answer.toLowerCase()===String(expected).toLowerCase();
      result.hidden=false;
      result.className="feedback"+(!correct&&!reveal?" retry":"");
      if(!answer&&!reveal){result.replaceChildren(p("בחרי או כתבי תשובה לפני הבדיקה."));return;}
      const text=reveal?String(expected):correct?"נכון.":"כדאי לבדוק שוב.";
      result.replaceChildren(h(text),p(explanation),snippet("",source));
    };
    result.hidden=true; result.setAttribute("role","status");
    line.append(label(prompt,field),button("בדיקה",()=>feedback(false)),button("הצגת תשובה",()=>feedback(true)));
    pane.append(h("בואו נבדוק שהבנו"),line,result);return pane;
  },
  demand_preview(total, excluded, day, location, source) {
    return tabs([["כל הרשומות",false],["החרגת הרשומה",true]],exclude=>{
      const panel=box("offset"), units=total-(exclude?excluded:0);
      panel.append(grid([["יחידות",units],["ימים",90],["ביקוש יומי",(units/90).toFixed(4)]]),
        p(exclude?`הוצאנו את כל ${excluded} היחידות של ${day}. המכנה לא השתנה.`:"כל ימי החלון כלולים."),
        snippet(location,source));
      return panel;
    });
  },
  data_explorer(fixtures) {
    const wrap=box("offset"), filters=box("controls"), view=box("offset");
    const product=select(fixtures.products.map(x=>[x.sku,x.sku]),show);
    const supplier=select([["כל הספקים","all"],...fixtures.suppliers.map(x=>[x.name,x.code])],show);
    const window=select([[30,30],[7,7],[90,90],[180,180]],show);
    const scenario=select([["כל התרחישים","all"],...Object.keys(fixtures.active_skus).map(x=>[x,x])],show);
    function show() {
      const sku=product.value, vendor=supplier.value, scen=scenario.value;
      const item=fixtures.products.find(x=>x.sku===sku);
      const sales=item.sales.slice(0,Number(window.value));
      const active=fixtures.active_skus[scen];
      const offers=fixtures.offers.filter(x=>x.sku===sku&&(vendor==="all"||x.supplier===vendor));
      const messages=fixtures.messages.filter(x=>x.skus.includes(sku)&&(vendor==="all"||x.supplier===vendor)&&(scen==="all"||x.scenario===scen));
      const chart=box("chart"), max=Math.max(1,...sales.map(x=>x.quantity));
      chart.setAttribute("aria-label","כמות שנמכרה בכל יום בחלון");
      [...sales].reverse().forEach(x=>{
        const bar=node("span",undefined,{title:x.date+" · "+x.quantity,class:x.annotated?"event":""});
        bar.style.height=Math.max(1,x.quantity/max*100)+"%";chart.append(bar);
      });
      const offersTable=offers.map(x=>{
        const s=fixtures.suppliers.find(y=>y.code===x.supplier);
        return [s.name,money(x.price),x.pack,x.moq,s.lead,`${money(s.fee)} + ${money(s.shipping)} מתחת ל־${money(s.free_at)}`,
          money(s.minimum),x.tier?`${money(x.tier.price)} מ־${x.tier.threshold}`:"—"];
      });
      view.replaceChildren(h(item.name+" · "+sku),
        grid([["זמין במחסן",item.stock],["ביקוש יומי בפתיחה",item.daily],["מלאי ביטחון",item.safety],["תקרה מצטברת",item.cap]]),
        p(`תקציב משותף ${money(fixtures.budget)} · פתיחה ${fixtures.day} · יעד ${fixtures.deadline}`+
          (active?(active.includes(sku)?" · פעיל בתרחיש":" · לא פעיל בתרחיש"):"")),
        h("השוואת הצעות"),offersTable.length?table(["ספק","מחיר ליחידה","אריזה","MOQ","ימים","עמלה ומשלוח","מינימום","הנחה"],offersTable):p("אין הצעה תואמת."),
        h("חלון מכירות · "+sales.length+" ימים"),chart,
        p(grouped(sales.reduce((sum,x)=>sum+x.quantity,0))+" יחידות. כל עמודה היא יום; הרשומה החריגה מודגשת."),
        ...(item.event&&sales.some(row=>row.date===item.event.date)?[p(`${item.event.date} · ${item.event.quantity} יחידות ברשומה החריגה.`)]:[]),
        h("הודעות ספק · ראיות בלבד"),...(messages.length?messages.map(x=>fold(x.he,p(x.text))):[p("אין הודעה שמתאימה לסינון.")]));
    }
    filters.append(label("מוצר",product),label("ספק",supplier),label("ימי מכירות",window),label("תרחיש",scenario));
    wrap.append(h("אילו נתונים יש לנו?"),p("מלאי ביטחון הוא כרית לעיכובים. תקרה מצטברת מגבילה כמה אפשר לשמור לאורך ההרצה."),filters,view);
    show();return wrap;
  },
  local_experiment(kind, defs, facts, explanation, location, source) {
    const pane=box("offset"), controls=box("controls"), result=box("feedback");
    result.setAttribute("role","status");
    const fields=defs.map(([name,value,min,max])=>{
      const input=node("input",undefined,{type:"number",value,min,max,step:1});
      controls.append(label(name,input));return input;
    });
    function report() {
      if(fields.some(x=>!x.validity.valid||x.value==="")){result.textContent="הזיני מספרים שלמים בטווח המוצג.";return;}
      const [first,second]=fields.map(x=>Number(x.value));
      let message;
      if(kind==="demand") message=first<0?"נדחה: ביקוש יומי שלילי.":"עובר את בדיקת הביקוש; יתר השדות עדיין נבדקים.";
      if(kind==="order") {
        const [cap,moq,pack]=facts, failures=[];
        if(first<moq) failures.push("לא מגיע למינימום "+moq);
        if(first%pack) failures.push("לא מתחלק באריזות של "+pack);
        if(first+second>cap) failures.push("הסכום "+grouped(first+second)+" חורג מהתקרה "+grouped(cap));
        message=failures.length?"נדחה: "+failures.join(" · "):"עובר את בדיקות המינימום, האריזה והתקרה.";
      }
      if(kind==="budget") {
        const left=facts[0]-(first<=facts[0]?first:0);
        message=(first>facts[0]?"הראשונה נדחתה. ":"הראשונה שומרת תקציב. ")+
          `נשארו ${money(left)}. השנייה ${second<=left?"עוברת":"נדחית"}.`;
      }
      if(kind==="repeat") message=first===facts[0]?"אותה טיוטה חוזרת. לא נשמרה כמות נוספת.":"נדחה: אותו מפתח עם כמות שונה.";
      if(kind==="delivery") {
        const [day,deadline,stock,daily]=facts,date=new Date(day+"T00:00:00Z");
        date.setUTCDate(date.getUTCDate()+first);
        const arrival=date.toISOString().slice(0,10);
        message=`הגעה ${arrival} · ${arrival<=deadline?"עד":"אחרי"} היעד · ${daily*first>stock?"מלאי הפתיחה אינו מכסה את ההמתנה":"מלאי הפתיחה מכסה את ההמתנה"}.`;
      }
      result.textContent=message;result.className="feedback"+(/נדח|אינו מכסה/.test(message)?" retry":"");
    }
    fields.forEach(input=>input.addEventListener("input",report));
    pane.append(h("בואו נתנסה"),p("הדמיה מקומית · "+explanation),controls,result,snippet(location,source));report();return pane;
  },
  eoq() {
    const wrap=box("effect");
    wrap.append(h("בדיקת החישוב הטהור"),p("בבדיקה המקורית ביקוש 1,000, דמי הזמנה 10 ועלות החזקה 2 נותנים EOQ של 100."),
      fold("מה קורה כשהביקוש אפס?",p("הפונקציה מחזירה 0. המודל לא צריך לנחש כמות.")));return wrap;
  },
  review_check(prompt, answer, location, source) {
    const panel=box("offset"), feedback=box("feedback");
    feedback.hidden=true;
    feedback.append(h("דרך אחת להסביר"),p(answer),snippet(location,source));
    panel.append(h("נסי להסביר בקול"),p(prompt),button("השווי להסבר",()=>{feedback.hidden=!feedback.hidden;}),feedback);
    return panel;
  }
};

function blockView(block) {
  if(block.kind==="markup") {
    const panel=box("lesson-copy"); panel.innerHTML=block.html;return panel;
  }
  if(block.kind==="source") {
    const content=box("offset");content.innerHTML=block.html;
    content.querySelectorAll("a").forEach(link=>{link.target="_blank";link.rel="noopener noreferrer";});
    return fold(`קוד מקורי · ${block.ref.file}:${block.ref.first}–${block.ref.last}`,content);
  }
  const panel=box("card");
  panel.dataset.activity=block.kind;
  panel.append(activities[block.kind](...(block.args||[])));
  return panel;
}

function updateProgress() {
  $("progress").max=total;$("progress").value=complete.size;
  $("progress-text").textContent=`התקדמות בהפעלה זו · ${complete.size} מתוך ${total} נושאים`;
  const done=complete.has(chapter+":"+subject);
  $("done").textContent=done?"✓ נלמד · ביטול סימון":"סימון הנושא כנלמד";
  $("done").setAttribute("aria-pressed",String(done));
}
function open(index,sub=0,focus=true) {
  timers.forEach(clearInterval);timers.clear();
  chapter=index;subject=sub;
  const current=chapters[chapter], section=current.sections[sub];
  $("eyebrow").textContent=`פרק ${chapter} · ${sub+1} מתוך ${current.sections.length} נושאים`;
  $("title").textContent=chapter===0?"מה אנחנו בונים?":current.title;
  $("intro").textContent=current.intro;
  $("section").replaceChildren(...current.sections.map(({title},i)=>node("option",title,{value:i})));
  $("section").value=String(sub);
  $("position").textContent=`נושא ${sub+1} / ${current.sections.length}`;
  [...$("chapters").children].forEach((el,i)=>{
    if(i===index)el.setAttribute("aria-current","page");else el.removeAttribute("aria-current");
  });
  $("lesson").replaceChildren(node("h2",section.title),...section.blocks.map(blockView));
  if(index===0&&sub===0) {
    const home=box("card"), choices=box("controls");
    const targets=[["עקבי אחרי בקשה", "architecture"],["פתחי את חוקר הנתונים","data_explorer"]];
    for(const [label,kind] of targets) {
      const i=current.sections.findIndex(entry=>entry.blocks.some(block=>block.kind===kind));
      choices.append(button(label,()=>open(0,i)));
    }
    choices.firstChild.className="primary";
    home.append(h("של מי ההחלטה?"),p("ספק מודיע שמלאי הנייר יתעכב. נעקוב אחרי המודל שמבין את הבעיה, הכלים שמחשבים מה אפשר להזמין, והמסד שבודק אם ההזמנה חוקית."),
      grid([["מוצרים",12],["ספקים",4],["הצעות",18],["רשומות מכירה","2,160"]]),choices);
    $("lesson").append(home);
  }
  $("prev").disabled=chapter===0&&subject===0;
  $("next").disabled=chapter===chapters.length-1&&subject===current.sections.length-1;
  updateProgress();
  if(focus){$("title").focus({preventScroll:true});window.scrollTo(0,0);}
}
chapters.forEach(({title},i)=>{
  const control=button("",()=>open(i));
  control.append(node("span",String(i),{class:"badge","aria-hidden":"true"}),node("span",title));
  $("chapters").append(control);
});
$("section").onchange=()=>open(chapter,Number($("section").value),false);
$("next").onclick=()=>subject+1<chapters[chapter].sections.length?open(chapter,subject+1):open(chapter+1);
$("prev").onclick=()=>subject>0?open(chapter,subject-1):open(chapter-1,chapters[chapter-1].sections.length-1);
$("done").onclick=()=>{
  const key=chapter+":"+subject;
  if(complete.has(key))complete.delete(key);else complete.add(key);
  updateProgress();
};
open(0,0,false);
