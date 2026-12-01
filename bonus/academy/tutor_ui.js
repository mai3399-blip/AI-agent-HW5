(() => {
  "use strict";
  const channel = "inventory-academy-tutor-v1";
  const dialog = $("tutor-dialog"), input = $("tutor-question"), log = $("tutor-log");
  const status = $("tutor-status"), send = $("tutor-send"), reset = $("tutor-reset");
  let ref = null, request = null, serial = 0;
  function busy(text) {
    status.textContent = text;
    send.disabled = reset.disabled = Boolean(request);
  }
  function current() {
    const optional = $("deeper").open ? chapters[chapter].sections[subject].title : "";
    return {chapter:chapters[chapter].foundation.title, lesson:optional || chapters[chapter].foundation.title,
            ...(ref || {})};
  }
  function updateContext() {
    const scope = current();
    $("tutor-context").textContent = scope.lesson + (ref ? ` · ${ref.file} · שורה ${ref.line}` : "");
  }
  function openTutor(source) {
    ref = source || null;
    updateContext();
    if(!dialog.open) dialog.showModal();
    if(ref && !input.value) input.value = "מה עושה השורה שנבחרה, ולמה היא נחוצה?";
    input.focus();
  }
  window.academyAskAbout = openTutor;
  $("tutor-open").onclick = () => openTutor();
  $("tutor-close").onclick = () => dialog.close();
  function sendRequest(action, question="") {
    if(request) return;
    if(window.parent===window) {
      status.textContent = "המורה זמין לאחר הרצת התא ב־Google Colab. אפשר להמשיך ללמוד גם כאן.";
      return;
    }
    const id = ++serial;
    request = {id, action, timer:setTimeout(()=>{
      if(request?.id!==id) return;
      request=null;
      busy("לא התקבלה תשובה בזמן. בדקי שסביבת ההרצה ב־Colab מחוברת.");
    },85000)};
    busy(action==="reset"?"מאפסים את השיחה…":"המורה קוראת את הקוד ומכינה תשובה…");
    window.parent.postMessage({channel,direction:"request",id,action,question,context:current()},"*");
  }
  function ask() {
    const question=input.value.trim().replace(/(?:sk-[A-Za-z0-9_-]{12,}|sb_secret_[A-Za-z0-9_-]{12,}|postgres(?:ql)?:\/\/[^\s]+)/gi,"[ערך גישה הוסר]");
    if(!question||request) return;
    log.append(node("p",question,{class:"tutor-turn student"}));
    input.value="";
    sendRequest("ask",question);
  }
  send.onclick = ask;
  input.onkeydown = event => {
    if((event.ctrlKey || event.metaKey) && event.key==="Enter") {event.preventDefault();ask();}
  };
  reset.onclick = () => {
    if(window.parent===window){log.replaceChildren();status.textContent="השיחה נוקתה.";return;}
    sendRequest("reset");
  };
  window.addEventListener("message",event=>{
    if(event.source!==window.parent || !request) return;
    const message=event.data;
    if(!message||message.channel!==channel||message.direction!=="reply"||message.id!==request.id) return;
    clearTimeout(request.timer);
    request=null;
    const result=message.result||{};
    if(typeof result.error==="string") {busy(result.error);return;}
    if(result.reset===true) {log.replaceChildren();input.value="";ref=null;updateContext();busy("השיחה נוקתה.");return;}
    if(typeof result.answer!=="string"){busy("לא התקבלה תשובה תקינה.");return;}
    const reply=node("div",undefined,{class:"tutor-turn"});
    reply.append(node("div",result.answer));
    for(const source of Array.isArray(result.sources)?result.sources:[]) {
      if(typeof source.text!=="string"||typeof source.file!=="string") continue;
      const original=node("pre",source.text,{dir:"ltr"});
      if(/[\u0590-\u05ff]/.test(source.file)) original.setAttribute("dir","auto");
      reply.append(fold(`${source.id} · ${source.file} · שורות ${source.first}–${source.last}`,original));
    }
    log.append(reply);
    busy("");
    reply.scrollIntoView({block:"nearest"});
  });
})();
