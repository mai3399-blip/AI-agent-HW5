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
const total = chapters.length;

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
  let selectedLine=focus;
  if (location) {
    const match = /^([^:]+):(\d+) · (.+)$/.exec(location);
    if (match) {
      const ref = box("stats");
      for (const [caption,value] of [["קובץ",match[1]],["פונקציה או חלק בקוד",match[3]],["מספר שורה בקובץ המקורי",match[2]]]) {
        const item=box("stat");
        item.append(node("small",caption),node("div",value,{class:"location",dir:"auto"}));
        ref.append(item);
      }
      output.append(ref);
      const ask=button("שאלו את המורה על הקוד הזה",()=>window.academyAskAbout({file:match[1],line:selectedLine}));
      ask.className="offset";
      output.append(ask);
    } else output.append(node("div",location,{class:"location",dir:"ltr"}));
  }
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
      const link = button("",()=>{
        selectedLine=number;
        onLine(number);
      });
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
const plainTopics = {
  suppliers:"מי מוכר לנו?", products:"איך שומרים מוצר?", supplier_products:"איזה ספק מוכר איזה מוצר?",
  price_breaks:"מתי המחיר יורד?", stock:"כמה יש במחסן?", sales_history:"מה נמכר בכל יום?",
  supplier_messages:"מה הספק סיפר?", demo_state:"מה מצב ההרצה?", purchase_orders:"איך נשמרת הזמנה?",
  po_lines:"מה כלול בהזמנה?", agent_decisions:"איך נשמר הנימוק?",
  list_inventory:"מצב המלאי",get_sales_history:"מכירות קודמות",get_supplier_options:"הצעות ספקים",
  get_supplier_messages:"הודעות ספקים",estimate_demand:"אומדן ביקוש",calculate_eoq:"כמות כלכלית להזמנה",
  reorder_point:"מתי להזמין",predict_stockout:"מתי ייגמר המלאי",order_total_cost:"עלות כוללת",
  plan_orders:"תכנון הזמנות",create_purchase_order:"שמירת טיוטה",send_purchase_order:"שליחת טיוטה",
  log_decision:"תיעוד ההחלטה"
};

const activities = {
  tutor_cards(entries) {
    const panel=box("offset");
    for(const [title,text] of entries)panel.append(h(title),p(text));
    return panel;
  },
  technology_lesson(components) {
    const panel=box("offset");
    panel.append(h("ארבעה חברים לצוות אחד"),p("לחצי על רכיב ועקבי אחר האחריות שלו. אחר כך חברי את כל החלקים בבקשת הנייר."),
      tabs(components.map((row,index)=>[row[0],index]),index=>{
        const [name,role,note]=components[index], body=box("effect");
        body.append(flow(components.map(row=>row[0]),[name]),h(role),p(note));
        return body;
      }));
    return panel;
  },
  stage_journey(stages, selected) {
    function show([name,before,build,deliver,verify],index) {
      const panel=box("offset");
      panel.append(h("שלב "+(index+1)+" · "+name));
      for(const [caption,text] of [["מה כבר יש לנו?",before],["מה בנינו ולמה?",build],
        ["מה שמרנו כתוצר?",deliver],["איך בדקנו ומה זה מאפשר בהמשך?",verify]]) panel.append(h(caption),p(text));
      return panel;
    }
    return selected===null?tabs(stages.map(row=>[row[0],row]),show):show(stages[selected],selected);
  },
  paper_intro(fixtures, fields) {
    const paper=fixtures.products.find(item=>item.sku==="paper");
    const north=fixtures.offers.find(item=>item.sku==="paper"&&item.supplier==="north");
    const desk=fixtures.suppliers.find(item=>item.code==="desk");
    const values=[paper.stock,paper.daily,paper.safety,paper.cap,"North / West",money(north.price),"2 → 21 ימים",north.pack,north.moq,
      money(desk.fee)+" · Desk",money(desk.shipping)+" · Desk",money(desk.free_at)+" · Desk","לפי הספק",
      money(north.tier.price)+" מ־"+north.tier.threshold];
    const panel=box("offset"), slider=node("input",undefined,{type:"range",min:0,max:10,value:0}), numbers=box("offset");
    const update=()=>{
      const days=Number(slider.value), remaining=Math.max(0,paper.stock-days*paper.daily);
      numbers.replaceChildren(grid([["ימים שעברו",days],["נייר שנשאר",remaining],["מלאי ביטחון",paper.safety]]),
        p(remaining<paper.safety?"ירדנו מתחת לכרית הביטחון.":remaining===paper.safety?
          "הגענו בדיוק לכרית הביטחון.":"עדיין יש יותר מכרית הביטחון."));
    };
    slider.addEventListener("input",update);update();
    panel.append(h("מתחילים עם נייר אחד"),p("בחנות יש מוצרים, ספקים, מלאי זמין ויומן מכירות לפי יום. הודעות הספקים מוסיפות הקשר. השעון המדומה מתחיל ב־1 במרץ, היעד 15 במרץ, ומכל הרכישות יחד מותר לשמור עד 20,000 דולר."),
      p("לחצי על ערך כדי להבין מאיפה הוא מגיע ומתי משתמשים בו. עמלות Desk מובאות כדוגמה נפרדת מתנאי הנייר."),
      tabs(Object.keys(fields).map((name,i)=>[name+" · "+values[i],name]),name=>{
        const content=box("effect");
        content.append(h(name),...fields[name].map(p));return content;
      }),h("מה קורה אם נחכה?"),p("המחשה פשוטה של 20 יחידות ביום, בלי משלוחים ובלי שינוי בביקוש. זו אינה תחזית הסוכן."),
      label("ימים מאז הפתיחה",slider),numbers,
      p("בחוקר המלאי, בחרי מוצר כדי לשנות את הנתונים, ספק כדי לצמצם את ההצעות, חלון ימים כדי לשנות את הגרף, ותרחיש כדי לראות אילו מוצרים והודעות רלוונטיים."));
    return panel;
  },
  test_lab(stage, cases) {
    const wrap=box("offset");
    wrap.append(p("בחרי בדיקה, קראי את המצב ההתחלתי ונסי לחזות מה יקרה. ההמחשה כאן מקומית; קוד הבדיקה המקורי מוצג לקריאה."),
      p("בבדיקה המבודדת של המטלה תועדו 90 בדיקות שעברו. התרגול כאן לא מריץ אותן מחדש."),
      tabs(cases.map(row=>[row[0],row]),([name,setup,expected,evidence,location,source,simulation,prediction],index)=>{
        const panel=box("offset"), outcome=box("effect"), controls=box("controls");
        const options=prediction?[[prediction[0],"pass"],[prediction[1],"other"]]:[];
        if(index%2===0) options.reverse();
        const prompt=simulation?[["בחרי תחזית",""],["שתיהן יישמרו","both"],
          ["ראשונה תישמר, שנייה תידחה","limit"],["שתיהן יידחו","neither"]]:[["בחרי תחזית",""],...options];
        const answer=select(prompt,()=>{});
        const second=simulation?node("input",undefined,{type:"number",min:1,step:1,
          value:simulation==="cap"?700:8580}):null;
        const reveal=button(simulation?"הדגימי את שתי הבקשות":"חשפי תוצאה",()=>{
          if(second&&(!second.validity.valid||second.value==="")) {
            outcome.replaceChildren(p("הזיני מספר חיובי שלם."));return;
          }
          const value=second?Number(second.value):0;
          const passes=simulation==="cap"?value+700<=1200:value<=8570;
          const right=answer.value===(simulation?(passes?"both":"limit"):"pass");
          outcome.replaceChildren(h(answer.value?(right?"נכון.":"בואי נבדוק את ההיגיון"):"מה הבדיקה מצפה לראות?"),
            ...(simulation?[grid(simulation==="cap"?[["כבר שמור",700],["אחרי בקשה שנייה",700+value],["תקרה",1200]]:
              [["הזמנה ראשונה","$11,430"],["נותר","$8,570"],["הזמנה שנייה",money(value)]]),
              p(passes?"במודל המצומצם הבקשה לא עוברת את הגבול. שאר התנאים אינם נבדקים כאן.":
                "במודל המצומצם הבקשה השנייה חורגת ולכן נדחית."),h("ועכשיו הבדיקה המקורית עם הקלט הקבוע")]:[]),
            p(expected),h("מה ידוע מהבדיקה המקורית?"),p(evidence));
        });
        if(second) controls.append(label(simulation==="cap"?"יחידות בבקשה השנייה":"דולרים בבקשה השנייה",second));
        controls.append(label("מה צפוי לקרות?",answer),reveal);
        panel.append(h(name),h("איך מכינים ובודקים?"),p(setup),controls,outcome,
          fold("איפה בודקים בקוד?",snippet(location,source)));
        return panel;
      }));
    if(stage===4) wrap.append(p("תוצאות הרצה חיה מתארות מה קרה בחמש ההרצות. בדיקות SQL מבודדות מבררות מה המסד אוכף גם בלי מודל."));
    return wrap;
  },
  architecture(components, journey) {
    const wrap = box("offset"), names = Object.keys(components);
    wrap.append(h("איך בקשה הופכת לפעולה?"), tabs(names.map(name=>[name,name]),name=>{
      const [role, reason, example, links, location, source] = components[name], panel = box("offset");
      panel.append(flow(names,[name]),h(role),p(reason),p(example),p(links),fold("איפה זה נמצא בקוד?",snippet(location,source)));
      return panel;
    }),h("עקבי אחר בקשת מלאי אחת"),
    p("המודל מבקש כלי, LangGraph מנתב אליו והכלי מחזיר תוצאה לשיחה. המודל קורא אותה ומחליט אם לבקש כלי נוסף או לסיים."),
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
    wrap.append(h("העמקה בנתוני המחסן"),p("בחרי מוצר להשוואה, ספק לצמצום הצעות, חלון מכירות לגרף, ותרחיש לסינון הודעות ומוצרים פעילים."),filters,view);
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
    content.prepend(button("שאלו את המורה על הקוד הזה",()=>window.academyAskAbout({
      file:block.ref.file,line:block.ref.focus
    })));
    return fold(`קוד מקורי · ${block.ref.file}:${block.ref.first}–${block.ref.last}`,content);
  }
  const panel=box("card");
  panel.dataset.activity=block.kind;
  panel.append(activities[block.kind](...(block.args||[])));
  return panel;
}

function updateProgress() {
  $("progress").max=total;$("progress").value=complete.size;
  $("progress-text").textContent=`התקדמות בהפעלה זו · ${complete.size} מתוך ${total} שיעורים`;
  const done=complete.has(chapter);
  $("done").textContent=done?"✓ נלמד · ביטול סימון":"סימון השיעור כנלמד";
  $("done").setAttribute("aria-pressed",String(done));
}
function showSubject(sub) {
  subject=sub;
  const current=chapters[chapter], section=current.sections[sub];
  $("section").value=String(sub);
  $("position").textContent="";
  $("lesson").replaceChildren(node("h2",section.title),...section.blocks.map(blockView));
  if(section.parts.length) {
    const body=box("card");
    body.dataset.parts="";
    body.append(h(section.blocks.length?"להעמקה והדגמה":"בחרי היבט אחד כדי להתמקד בו"),
      tabs(section.parts.map(part=>[plainTopics[part.title]||part.title,part]),part=>{
        const view=box("lesson-parts");
        view.append(...part.blocks.map(blockView));return view;
      }));
    $("lesson").append(body);
  }
}
function lessonBlocks(current) {
  return current.sections.flatMap(section=>[...section.blocks,...section.parts.flatMap(part=>part.blocks)]);
}
function appendFoundation(panel, lines) {
  let list=null;
  for(const line of lines) {
    if(line.startsWith("- ")||/^\d+\. /.test(line)) {
      if(!list) {list=node(line.startsWith("- ")?"ul":"ol");panel.append(list);}
      list.append(node("li",line.replace(/^(?:-|\d+\.) /,"")));
    } else {
      list=null;
      if(line.startsWith("# ")) panel.append(h(line.slice(2)));
      else if(line.trim()) panel.append(p(line));
    }
  }
}
const architectureCards = [
  ["LLM — המוח של הסוכן", "LLM", "המוח של הסוכן", "🧠", "lilac", 1],
  ["Python — הכלים של הסוכן", "Python", "הכלים של הסוכן", "🛠", "mint", 1],
  ["LangGraph — מנהל תהליך העבודה", "LangGraph", "מנהל תהליך העבודה", "🔀", "sky", -1,
    "בבדיקת מלאי הנייר, LangGraph מעביר את הבקשה לכלי המלאי ומחזיר את התוצאה למודל כדי שיוכל להחליט אם לבדוק גם ספקים."],
  ["Supabase ו-PostgreSQL — מסד הנתונים", "Supabase & PostgreSQL", "מסד הנתונים", "🗄", "peach", 2],
];
const databaseCards = [
  ["# דוגמה: טבלת המוצרים", "products", "טבלת המוצרים", "📦", "mint"],
  ["# דוגמה: טבלת הספקים", "suppliers", "טבלת הספקים", "🚚", "sky"],
  ["# דוגמה: הקשר בין מוצרים לספקים", "supplier_products", "הקשר בין מוצרים לספקים", "🔗", "lilac"],
];
function conceptGrid(lines, specs) {
  const grid = box("concept-grid");
  specs.forEach(([marker, technology, role, icon, color, exampleIndex, extraExample], index) => {
    const start = lines.indexOf(marker);
    const end = index + 1 < specs.length ? lines.indexOf(specs[index + 1][0]) : lines.length;
    const description = lines.slice(start + 1, end);
    const example = exampleIndex >= 0 ? description.splice(exampleIndex, 1)[0] : extraExample;
    const card = node("article", undefined, {class:`concept-card ${color}`});
    const header = box("concept-header");
    const title = node("h3");
    title.append(node("bdi", technology, {dir:"ltr"}), node("span", role));
    header.append(node("span", icon, {class:"concept-icon", "aria-hidden":"true"}), title);
    card.append(header);
    appendFoundation(card, description);
    if (example) {
      const inset = box("concept-example");
      inset.append(node("strong","דוגמה מהתרגיל"), p(example));
      card.append(inset);
    }
    grid.append(card);
  });
  return grid;
}
function foundationView(index, current) {
  const panel=box("card foundation");
  const lines=current.foundation.text.split("\n");
  if(index===0 || index===1) {
    const intro=index===0;
    const first=lines.indexOf(intro ? "# ארבעת הרכיבים המרכזיים" : databaseCards[0][0]);
    const last=lines.indexOf(intro ? "# איך בנינו את המערכת?" : "# מה זה RPC?");
    appendFoundation(panel, lines.slice(0,first));
    panel.append(h(intro ? lines[first].slice(2) : "שלוש טבלאות שעובדות יחד"),
      conceptGrid(lines.slice(first,last), intro ? architectureCards : databaseCards));
    if(intro) {
      panel.append(blockView(lessonBlocks(current).find(block=>block.kind==="architecture")));
    }
    appendFoundation(panel, lines.slice(last));
  } else {
    appendFoundation(panel, lines);
  }
  return panel;
}
function coreLesson(index, current) {
  const blocks=lessonBlocks(current), first=(kind,test=()=>true)=>blocks.find(block=>block.kind===kind&&test(block));
  const activities=[];
  if(index===0) activities.push(first("stage_journey"),first("paper_intro"));
  if(index===1) {
    activities.push(first("schema_map"),first("database_map"),first("code_lesson",block=>block.args[0][0][0]==="primary key"),
      first("local_experiment",block=>block.args[0]==="demand"));
    const cap=blocks.find(block=>block.kind==="code_lesson"&&block.args[0].some(
      entry=>entry[1].includes("inventory_create_draft · ספק, אריזה ותקרה")));
    if(cap) {
      const note=box("card");
      note.append(p("התקרה בטבלת המוצרים היא נתון. כדי לאכוף אותה, פונקציית הטיוטה מחברת את הכמות שכבר נשמרה ואת הכמות החדשה לפני השמירה."),
        fold("איך נאכפת תקרת הכמות בקוד?",blockView(cap)));
      $("core").append(note);
    }
  }
  if(index===2) {
    const group=box("card");
    group.append(p("InventoryService הוא המקום שבו הפונקציות קוראות את תמונת המלאי, מחשבות ופונות לפעולות המוגדרות במסד. מעטפת הכלים מוסיפה לכל פונקציה שם, תיאור וסכמת קלט: החוזה שמגדיר אילו שדות מותר למודל למסור."));
    const tools=blocks.filter(block=>block.kind==="tool_lesson");
    const groups=[["קבלת מידע",tools.slice(0,4)],["חישובים",tools.slice(4,9)],
      ["תכנון",tools.slice(9,10)],["פעולות ותיעוד",tools.slice(10)]];
    group.append(h("גלי את 13 הכלים"),tabs(groups,entries=>tabs(entries.map(block=>
      [plainTopics[block.args[0]]||block.args[0],block]),blockView)));
    $("core").append(group);
  }
  if(index===3) {
    const guide=box("card");
    guide.append(h("מה בדיוק עובר בין המודל לכלי?"),
      p("מצב השיחה הוא אוסף ההודעות שנצברו. MessagesState שומר את האוסף הזה, ו־StateGraph מחבר את תחנות העבודה. בתחנת agent המודל קורא את ההודעות; ToolNode מפעיל את הכלי ומוסיף את התוצאה. tools_condition בודק אם נדרשת קריאת כלי או אם אפשר לסיים."),
      p("START מסמן היכן נכנסים, והקשת חזרה מהכלים מחזירה את התוצאה למודל. END מסיים את התור. מגבלת 30 הצעדים מונעת מצב שבו מסלול לא נגמר ממשיך להפעיל כלים."),
      fold("מה ההבדל בין זיכרון שיחה להגנת הזמנה?",p("Checkpoint שומר את מצב ההודעות לפי מזהה שיחה, thread ID. גם אם שחזרנו את כל ההודעות, רק מפתח הבקשה במסד מונע שמירה של הזמנה זהה פעמיים. אלו שתי הגנות למטרות שונות.")));
    $("core").append(guide);
    activities.push(first("trace_lesson"));
  }
  if(index===4) {
    $("core").append(chapterFour(current.testing));
    return;
  }
  if(index===5) activities.push(first("review_check"),first("question",block=>block.args[2]==="inventory_create_draft"));
  for(const block of activities.filter(Boolean)) $("core").append(blockView(block));
}
function open(index,focus=true) {
  timers.forEach(clearInterval);timers.clear();
  chapter=index;
  const current=chapters[index];
  $("eyebrow").textContent=`שיעור ${index+1} מתוך ${chapters.length}`;
  $("title").textContent=current.foundation.title;
  $("intro").textContent=["מכירים את הבעיה ואת מי שמטפל בה.","בונים מקום לנתונים וכללים להזמנות.",
    "נותנים למודל דרך מדויקת לקרוא ולחשב.","מחברים את המודל, הכלים והזיכרון.",
    "מפרידים בין מה שציפינו לו למה שקרה.","מסבירים את המערכת במילים שלך."][index];
  $("section").replaceChildren(...current.sections.map(({title},i)=>node("option",title,{value:i})));
  $("deeper").open=false;
  [...$("chapters").children].forEach((el,i)=>{
    if(i===index)el.setAttribute("aria-current","page");else el.removeAttribute("aria-current");
  });
  $("core").replaceChildren(...(index===4 ? [] : [foundationView(index,current)]));
  coreLesson(index,current);
  showSubject(0);
  $("prev").disabled=index===0;
  $("next").disabled=index===chapters.length-1;
  updateProgress();
  if(focus){$("title").focus({preventScroll:true});window.scrollTo(0,0);}
}
chapters.forEach(({title},i)=>{
  const control=button("",()=>open(i));
  control.append(node("span",String(i+1),{class:"badge","aria-hidden":"true"}),node("span",chapters[i].foundation.title));
  $("chapters").append(control);
});
$("section").onchange=()=>showSubject(Number($("section").value));
$("next").onclick=()=>open(chapter+1);
$("prev").onclick=()=>open(chapter-1);
$("done").onclick=()=>{
  if(complete.has(chapter))complete.delete(chapter);else complete.add(chapter);
  updateProgress();
};
open(0,false);
