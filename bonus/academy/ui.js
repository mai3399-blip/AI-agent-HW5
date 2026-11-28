"use strict";
const $ = id => document.getElementById(id);
function element(tag, text, attributes={}) {
  const node = document.createElement(tag);
  if (text !== undefined) node.textContent = text;
  for (const [key,value] of Object.entries(attributes)) node.setAttribute(key,value);
  return node;
}

let state = Academy.progress();
let screen = "home";
let step = 0;
let timer = null;
const scenes = [
  ["User request","The user asks to replenish paper before March 15. The selected notebook mode permits a simulated order."],
  ["Model","The model reads the request and asks for current inventory and orders, then compares the supplier evidence."],
  ["LangGraph","The graph routes the call to ToolNode. It adds the result to the conversation and returns control to the model."],
  ["Python tools","The model asks for a quote. The tool calculates merchandise, fees and shipping from the selected basket."],
  ["PostgreSQL","If the model requests a draft, the graph guard checks the turn. PostgreSQL prices and validates the draft inside its transaction."],
  ["Model reply","The tool result returns through the graph. The model explains the outcome, then the turn ends if it requests no further tools."]
];

function updateProgress() {
  const lesson = Academy.score(state,"m1");
  const lab = Academy.score(state,"lab");
  const complete = Number(lesson.correct === lesson.total);
  $("progress").value = complete;
  $("progress-text").textContent = complete + " of 10 modules complete · EOQ lab " + lab.correct + "/" + lab.total + " correct";
  for (const button of $("navigation").querySelectorAll("button")) {
    const active = button.dataset.open === screen;
    if (active) button.setAttribute("aria-current","page");
    else button.removeAttribute("aria-current");
  }
}

function openScreen(id) {
  stop();
  screen = id;
  const preview = id !== "home" && id !== "m1" && id !== "m3";
  $("home").hidden = id !== "home";
  $("start-guide").hidden = id !== "home";
  $("m1").hidden = id !== "m1";
  $("m3").hidden = id !== "m3";
  $("preview").hidden = !preview;
  if (preview) {
    const n = Number(id.slice(1));
    $("preview-title").textContent = Academy.modules[n-1];
    $("preview-copy").textContent = n === 10
      ? "Planned final exam: 20 questions, a suggested 80% passing score, unlimited attempts, and review suggestions by topic."
      : "This lesson is planned. You can return to Module 1 or try the EOQ lab now.";
  }
  updateProgress();
  if (id === "m3") updateLab();
  $(preview ? "preview" : id).querySelector("h1").focus({preventScroll:true});
  window.scrollTo(0,0);
}

const nav = $("navigation");
const homeButton = element("button","Overview",{"data-open":"home"});
nav.append(homeButton);
Academy.modules.forEach((name,i) => {
  const button = element("button",undefined,{"data-open":"m"+(i+1)});
  button.append(element("span",String(i+1).padStart(2,"0")),element("span",name + (i === 2 ? " · Lab" : "")));
  nav.append(button);
});
document.querySelectorAll("[data-open]").forEach(button => {
  button.addEventListener("click",()=>openScreen(button.dataset.open));
});

function renderStep() {
  $("trace-title").textContent = (step+1) + " / " + scenes.length + " · " + scenes[step][0];
  $("trace-text").textContent = scenes[step][1];
  $("flow").querySelectorAll("button").forEach((button,i)=>button.setAttribute("aria-pressed",String(i===step)));
  $("previous-step").disabled = step === 0;
  $("next-step").disabled = step === scenes.length-1;
  $("pause").disabled = timer === null;
  $("play").disabled = timer !== null;
}
function stop() {
  if (timer !== null) clearInterval(timer);
  timer = null;
  renderStep();
}
function go(index) {
  stop();
  step = Math.max(0,Math.min(index,scenes.length-1));
  renderStep();
}
scenes.forEach(([name],i) => {
  if (i) $("flow").append(element("span","→",{"aria-hidden":"true"}));
  const button = element("button",name,{"aria-pressed":"false"});
  button.addEventListener("click",()=>go(i));
  $("flow").append(button);
});
$("previous-step").addEventListener("click",()=>go(step-1));
$("next-step").addEventListener("click",()=>go(step+1));
$("reset-step").addEventListener("click",()=>go(0));
$("pause").addEventListener("click",stop);
$("play").addEventListener("click",()=>{
  if (timer !== null) return;
  if (step === scenes.length-1) step = 0;
  timer = setInterval(()=>{
    step += 1;
    if (step === scenes.length-1) stop();
    else renderStep();
  },1400);
  renderStep();
});
document.addEventListener("visibilitychange",()=>{if (document.hidden) stop();});

const owners = ["Model","Python tools","LangGraph","PostgreSQL"];
Academy.tasks.forEach(item => {
  const fieldset = element("fieldset");
  fieldset.append(element("legend",item.prompt));
  const controls = element("div",undefined,{class:"controls"});
  const feedback = element("p","",{class:"feedback",role:"status"});
  for (const owner of owners) {
    const button = element("button",owner);
    button.addEventListener("click",()=>{
      const correct = owner === item.answer;
      feedback.dataset.state = correct ? "correct" : "retry";
      feedback.textContent = (correct ? "Correct. " : "Try again. ") + item.reason;
    });
    controls.append(button);
  }
  fieldset.append(controls,feedback);
  $("classification").append(fieldset);
});

function renderQuiz(section) {
  const host = $("quiz-"+section);
  host.replaceChildren();
  Academy.questions[section].forEach((question,index)=>{
    const fieldset = element("fieldset");
    fieldset.append(element("legend",(index+1)+". "+question.prompt));
    const feedback = element("p","",{class:"feedback",role:"status"});
    const update = answer => {
      const correct = question.answer === answer;
      feedback.dataset.state = correct ? "correct" : "retry";
      feedback.textContent = (correct ? "Correct. " : "Try again. ") + question.feedback;
    };
    question.options.forEach((option,answer)=>{
      const label = element("label",undefined,{class:"choice"});
      const radio = element("input",undefined,{type:"radio",name:section+index,value:String(answer)});
      radio.checked = state.answers[section][index] === answer;
      radio.addEventListener("change",()=>{
        state.answers[section][index] = answer;
        update(answer);
        updateProgress();
      });
      label.append(radio,element("span",option)); fieldset.append(label);
    });
    fieldset.append(feedback);
    host.append(fieldset);
    if (index in state.answers[section]) update(state.answers[section][index]);
  });
}
$("export").addEventListener("click",()=>{
  $("progress-json").value = JSON.stringify(Academy.progress(state),null,2);
  $("progress-message").textContent = "JSON is ready to copy.";
});
$("import").addEventListener("click",()=>{
  try {
    state = Academy.progress(JSON.parse($("progress-json").value));
    renderQuiz("m1"); renderQuiz("lab"); updateProgress();
    $("progress-message").textContent = "Progress restored.";
  } catch {
    $("progress-message").textContent = "Could not import. Paste a valid Academy progress JSON object.";
  }
});

const fields = [
  ["demand","Annual demand (units)",0,100000,1],
  ["fee","Ordering cost (USD/order)",0,10000,.01],
  ["holding","Annual holding cost (USD/unit)",.01,10000,.01],
  ["moq","Minimum order quantity (units)",1,10000,1],
  ["pack","Pack size (units)",1,10000,1],
  ["price","Base purchase price (USD/unit)",.01,10000,.01],
  ["threshold","Discount starts at (units)",1,10000,1],
  ["discountPrice","Discount price (USD/unit)",.01,10000,.01]
];
for (const [key,label,min,max,interval] of fields) {
  const field = element("label",label);
  field.append(element("input",undefined,{id:"lab-"+key,type:"number",min,max,step:interval,value:Academy.defaults[key],required:""}));
  $("lab-fields").append(field);
}
const usd = new Intl.NumberFormat("en-US",{style:"currency",currency:"USD"});
const quantity = new Intl.NumberFormat("en-US",{maximumFractionDigits:2});

function draw(canvas, series, best) {
  const width = Math.max(180,canvas.clientWidth);
  const height = 150;
  canvas.width=width; canvas.height=height;
  const ctx = canvas.getContext("2d");
  if (!ctx || !series.length) return;
  const key=canvas.dataset.key, xs=series.map(p=>p.q), ys=series.map(p=>p[key]);
  const lo=xs[0], hi=xs[xs.length-1], ymin=Math.min(...ys), ymax=Math.max(...ys);
  const x = q => 65 + (width-73)*(q-lo)/Math.max(1,hi-lo);
  const y = cost => 12 + (height-36)*(1-(cost-ymin)/Math.max(.01,ymax-ymin));
  ctx.strokeStyle="#adc1d2"; ctx.beginPath(); ctx.moveTo(65,height-20); ctx.lineTo(width-8,height-20); ctx.stroke();
  ctx.strokeStyle="#07695e"; ctx.lineWidth=2.5; ctx.beginPath();
  series.forEach((p,i)=>i===0?ctx.moveTo(x(p.q),y(p[key])):ctx.lineTo(x(p.q),y(p[key])));
  ctx.stroke();
  ctx.fillStyle="#a05100"; ctx.beginPath(); ctx.arc(x(best.q),y(best[key]),4,0,2*Math.PI); ctx.fill();
  ctx.fillStyle="#40536a"; ctx.font="11px system-ui";
  ctx.fillText(usd.format(ymax),2,12);
  if (ymin !== ymax) ctx.fillText(usd.format(ymin),2,height-24);
  ctx.fillText(lo+" units",65,height-5);
  ctx.textAlign="right"; ctx.fillText(hi+" units",width-8,height-5);
}
function metric(label,value) {
  const card=element("div",undefined,{class:"metric"});
  card.append(element("span",label),element("strong",value));
  return card;
}
function updateLab() {
  const form=$("eoq-inputs");
  const discount=$("discount").checked;
  $("lab-threshold").disabled=!discount;
  $("lab-discountPrice").disabled=!discount;
  try {
    if (!form.checkValidity()) throw new RangeError("Enter values within the shown limits.");
    const input=Object.fromEntries(fields.map(([key])=>[key,$("lab-"+key).disabled ? Academy.defaults[key] : $("lab-"+key).valueAsNumber]));
    input.discount=discount;
    const result=Academy.lab(input);
    $("lab-error").textContent="";
    $("eoq-metrics").replaceChildren(metric("Theoretical EOQ",quantity.format(result.theoretical)+" units"),
      metric("Best feasible candidate",result.feasible?quantity.format(result.feasible.q)+" units":"No order needed"),
      metric("Estimated annual total",result.feasible?usd.format(result.feasible.total):usd.format(0)));
    $("candidates").replaceChildren(...result.candidates.map(row=>{
      const tr=element("tr"); tr.append(element("th",quantity.format(row.q),{scope:"row"}),
        ...["price","ordering","holding","total"].map(key=>element("td",usd.format(row[key])))); return tr;
    }));
    $("charts").hidden=!result.series.length;
    $("charts").querySelectorAll("canvas").forEach(canvas=>draw(canvas,result.series,result.feasible));
  } catch (error) {
    $("lab-error").textContent=error instanceof RangeError?error.message:"The lab could not update.";
    $("eoq-metrics").replaceChildren();
    $("candidates").replaceChildren();
    $("charts").hidden=true;
  }
}
$("eoq-inputs").addEventListener("input",updateLab);
$("eoq-inputs").addEventListener("submit",event=>event.preventDefault());
window.addEventListener("resize",()=>{if (screen==="m3") updateLab();});
renderStep(); renderQuiz("m1"); renderQuiz("lab"); updateProgress();
