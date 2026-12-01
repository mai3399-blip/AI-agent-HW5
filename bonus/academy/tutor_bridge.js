(() => {
  "use strict";
  const frame = document.getElementById("inventory-academy-frame");
  const channel = "inventory-academy-tutor-v1";
  let running = false;
  window.addEventListener("message", async event => {
    if (event.source !== frame.contentWindow || event.origin !== "null") return;
    const message = event.data;
    if (!message || message.channel !== channel || message.direction !== "request" ||
        !Number.isSafeInteger(message.id) || !["ask","reset"].includes(message.action)) return;
    const reply = result => frame.contentWindow.postMessage({
      channel, direction:"reply", id:message.id, result
    }, "*"); // srcdoc without allow-same-origin has an opaque origin.
    if (running) { reply({error:"המורה עדיין עונה. נסי שוב לאחר שהתשובה תופיע."}); return; }
    if (typeof globalThis.google?.colab?.kernel?.invokeFunction !== "function") {
      reply({error:"המורה זמין אחרי הרצת התא ב־Google Colab. אפשר להמשיך בכל השיעורים גם כאן."}); return;
    }
    if (message.action === "ask" && (typeof message.question !== "string" || message.question.length > 1800)) {
      reply({error:"כתבי שאלה קצרה, עד 1,800 תווים."}); return;
    }
    running = true;
    try {
      const response = await google.colab.kernel.invokeFunction("inventory_academy.tutor",
        [message.action, message.question || "", message.context || {}], {});
      reply(response?.data?.["application/json"] || {error:"לא התקבלה תשובה מהמורה. הריצי שוב את התא אם סביבת ההרצה נותקה."});
    } catch {
      reply({error:"החיבור לסביבת ההרצה לא זמין כרגע. השיעור שלך עדיין פתוח."});
    } finally {
      running = false;
    }
  });
})();
