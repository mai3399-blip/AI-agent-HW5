"use strict";
const test = require("node:test");
const assert = require("node:assert/strict");
const fs = require("node:fs");
const {chromium} = require(process.env.PLAYWRIGHT_CORE_PATH || "playwright-core");

test("academy dashboard, diagram, playback, quizzes, progress and EOQ in a sandbox frame", async()=>{
  const browser=await chromium.launch({executablePath:process.env.CHROME_PATH,headless:true});
  try {
    const page=await browser.newPage({viewport:{width:1200,height:850}});
    const errors=[], outbound=[];
    page.on("pageerror",error=>errors.push(error.message));
    await page.route("http**/*",route=>{outbound.push(route.request().url()); return route.abort();});
    const html=fs.readFileSync(process.env.ACADEMY_HTML,"utf8");
    const attribute=html.replaceAll("&","&amp;").replaceAll('"',"&quot;");
    await page.route("https://academy.test/prototype",route=>route.fulfill({
      contentType:"text/html; charset=utf-8",body:'<iframe title="Inventory Agent Academy" sandbox="allow-scripts" style="width:100%;height:760px" srcdoc="'+attribute+'"></iframe>'
    }));
    const open=async()=>{
      await page.goto("https://academy.test/prototype");
      const frame=page.frameLocator("iframe");
      await frame.getByRole("heading",{name:"להבין את סוכן המלאי שבניתם"}).waitFor();
      return frame;
    };
    let frame=await open();
    assert.equal(await frame.locator("#navigation button").count(),5);
    assert.equal(await frame.locator("html").getAttribute("lang"),"he");
    assert.equal(await frame.locator("html").getAttribute("dir"),"rtl");
    const sidebar = await frame.locator("aside").boundingBox();
    const main = await frame.locator("main").boundingBox();
    assert.ok(sidebar.x >= main.x + main.width, "The navigation is on the right");
    assert.match(await frame.locator("#home h1").textContent(),/[\u0590-\u05ff]/);
    await frame.locator("#next-lesson").click();
    assert.ok(await frame.locator("#data").isVisible());
    assert.match(await frame.locator("#warehouse-summary").textContent(),/20,000/);
    assert.match(await frame.locator("#fixture-stock").textContent(),/160.*40.*20.*1,200/);
    assert.equal(await frame.locator("#fixture-product option").count(),12);
    assert.equal(await frame.locator("#fixture-offers tr").count(),2);
    await frame.locator("#supplier-prediction").selectOption("north");
    assert.match(await frame.locator("#supplier-feedback").textContent(),/לא יגיע בזמן/);
    await frame.locator("#supplier-prediction").selectOption("west");
    assert.match(await frame.locator("#supplier-feedback").textContent(),/נכון.*1,008/);
    await frame.locator("#fixture-supplier").selectOption("desk");
    assert.match(await frame.locator("#fixture-offers").textContent(),/אינו מוכר/);
    await frame.locator("#fixture-supplier").selectOption("");
    await frame.locator("#fixture-product").selectOption("PEN-BLU");
    assert.match(await frame.locator("#fixture-sales").textContent(),/2026-02-14.*910/);
    assert.equal(await frame.locator("#fixture-sales progress").count(),7);
    assert.equal(await frame.locator("#fixture-messages li").count(),5);
    await frame.locator("#previous-lesson").click();
    assert.ok(await frame.locator("#home").isVisible());
    await frame.locator("#navigation button[data-open=review]").click();
    assert.equal(await frame.locator("#instructor-goals section").count(),9);
    await frame.locator("#instructor-goals summary").last().click();
    assert.ok(await frame.locator("#instructor-goals details p").last().isVisible());
    await frame.locator("#navigation button[data-open=m1]").click();
    await frame.locator("#flow").getByRole("button",{name:"PostgreSQL"}).click();
    assert.match(await frame.locator("#trace-title").textContent(),/5\/6/);
    assert.equal(await frame.locator("#m1 pre").first().evaluate(n=>getComputedStyle(n).direction),"ltr");
    await frame.getByRole("button",{name:"הקודם",exact:true}).click();
    assert.match(await frame.locator("#trace-title").textContent(),/4\/6/);
    await frame.getByRole("button",{name:"חזרה להתחלה",exact:true}).click();
    await frame.getByRole("button",{name:"הפעלה",exact:true}).click();
    await frame.locator("#trace-title").filter({hasText:/2\/6/}).waitFor();
    await frame.getByRole("button",{name:"השהיה",exact:true}).click();
    assert.ok(await frame.getByRole("button",{name:"הפעלה",exact:true}).isEnabled());
    await frame.getByRole("button",{name:"הבא",exact:true}).click();
    assert.match(await frame.locator("#trace-title").textContent(),/3\/6/);

    const task=frame.locator("#classification fieldset").first();
    await task.getByRole("button",{name:"PostgreSQL",exact:true}).click();
    assert.match(await task.locator(".feedback").textContent(),/^כדאי לנסות שוב/);
    await task.getByRole("button",{name:"מודל השפה",exact:true}).click();
    assert.match(await task.locator(".feedback").textContent(),/^נכון/);

    const quiz=frame.locator("#quiz-m1 fieldset");
    await quiz.nth(0).getByRole("radio").nth(1).check();
    assert.match(await quiz.nth(0).locator(".feedback").textContent(),/^כדאי לנסות שוב/);
    for (const [index,answer] of [0,1,2,0].entries()) await quiz.nth(index).getByRole("radio").nth(answer).check();
    assert.match(await frame.locator("#progress-text").textContent(),/1\/2/);
    await frame.getByText("שמירה או שחזור של ההתקדמות",{exact:true}).click();
    await frame.getByRole("button",{name:"ייצוא JSON"}).click();
    const exported=await frame.locator("#progress-json").inputValue();
    assert.equal(JSON.parse(exported).answers.m1[0],0);

    frame=await open();
    assert.match(await frame.locator("#progress-text").textContent(),/0\/2/);
    await frame.getByText("שמירה או שחזור של ההתקדמות",{exact:true}).click();
    await frame.locator("#progress-json").fill("invalid");
    await frame.getByRole("button",{name:"ייבוא JSON"}).click();
    assert.match(await frame.locator("#progress-message").textContent(),/^הייבוא נכשל/);
    await frame.locator("#progress-json").fill(exported);
    await frame.getByRole("button",{name:"ייבוא JSON"}).click();
    assert.match(await frame.locator("#progress-text").textContent(),/1\/2/);

    await frame.locator("#navigation button[data-open=m3]").click();
    assert.match(await frame.locator("#eoq-metrics").textContent(),/100 יחידות.*120 יחידות/);
    assert.equal(await frame.locator("#charts canvas").count(),3);
    assert.ok(await frame.locator("#charts canvas").first().evaluate(canvas=>
      canvas.getContext("2d").getImageData(0,0,canvas.width,canvas.height).data.some(channel=>channel>0)));
    await frame.getByLabel("החלת הנחה על כל היחידות").uncheck();
    assert.doesNotMatch(await frame.locator("#eoq-metrics").textContent(),/120 יחידות/);
    await frame.locator("#lab-demand").fill("2000");
    assert.match(await frame.locator("#eoq-metrics").textContent(),/141\.42 יחידות/);
    await frame.locator("#lab-demand").fill("0");
    assert.match(await frame.locator("#eoq-metrics").textContent(),/אין צורך בהזמנה/);
    await frame.locator("#lab-holding").fill("0");
    assert.match(await frame.locator("#lab-error").textContent(),/בטווח המותר/);
    const prediction=frame.locator("#quiz-lab fieldset").first();
    await prediction.getByRole("radio").nth(0).check();
    assert.match(await prediction.locator(".feedback").textContent(),/^כדאי לנסות שוב/);
    await prediction.getByRole("radio").nth(1).check();
    assert.match(await prediction.locator(".feedback").textContent(),/^נכון/);
    await page.setViewportSize({width:360,height:850});
    assert.ok(await frame.locator("#navigation").isVisible());
    assert.ok(await frame.locator("html").evaluate(n=>n.scrollWidth <= n.clientWidth + 1),"No horizontal overflow at mobile width");
    assert.deepEqual(errors,[]);
    assert.deepEqual(outbound,[]);
  } finally {
    await browser.close();
  }
});
