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
      await frame.getByRole("heading",{name:"Understand the agent you built"}).waitFor();
      return frame;
    };
    let frame=await open();
    assert.equal(await frame.locator("#navigation button").count(),11);
    for (const n of [2,4,5,6,7,8,9,10]) {
      await frame.locator("#navigation button[data-open=m"+n+"]").click();
      assert.ok(await frame.locator("#preview").isVisible());
    }
    assert.match(await frame.locator("#preview-copy").textContent(),/20 questions.*80%/);
    await frame.locator("#navigation button[data-open=m1]").click();
    await frame.locator("#flow").getByRole("button",{name:"PostgreSQL"}).click();
    assert.match(await frame.locator("#trace-title").textContent(),/5 \/ 6/);
    await frame.getByRole("button",{name:"Previous",exact:true}).click();
    assert.match(await frame.locator("#trace-title").textContent(),/4 \/ 6/);
    await frame.getByRole("button",{name:"Reset",exact:true}).click();
    await frame.getByRole("button",{name:"Play",exact:true}).click();
    await frame.locator("#trace-title").filter({hasText:/^2 \/ 6/}).waitFor();
    await frame.getByRole("button",{name:"Pause",exact:true}).click();
    assert.ok(await frame.getByRole("button",{name:"Play",exact:true}).isEnabled());
    await frame.getByRole("button",{name:"Next",exact:true}).click();
    assert.match(await frame.locator("#trace-title").textContent(),/3 \/ 6/);

    const task=frame.locator("#classification fieldset").first();
    await task.getByRole("button",{name:"PostgreSQL",exact:true}).click();
    assert.match(await task.locator(".feedback").textContent(),/^Try again/);
    await task.getByRole("button",{name:"Model",exact:true}).click();
    assert.match(await task.locator(".feedback").textContent(),/^Correct/);

    const quiz=frame.locator("#quiz-m1 fieldset");
    await quiz.nth(0).getByRole("radio").nth(1).check();
    assert.match(await quiz.nth(0).locator(".feedback").textContent(),/^Try again/);
    for (const [index,answer] of [0,1,2,0].entries()) await quiz.nth(index).getByRole("radio").nth(answer).check();
    assert.match(await frame.locator("#progress-text").textContent(),/^1 of 10 modules complete/);
    await frame.getByText("Save or restore progress",{exact:true}).click();
    await frame.getByRole("button",{name:"Export JSON"}).click();
    const exported=await frame.locator("#progress-json").inputValue();
    assert.equal(JSON.parse(exported).answers.m1[0],0);

    frame=await open();
    assert.match(await frame.locator("#progress-text").textContent(),/^0 of 10/);
    await frame.getByText("Save or restore progress",{exact:true}).click();
    await frame.locator("#progress-json").fill("invalid");
    await frame.getByRole("button",{name:"Import JSON"}).click();
    assert.match(await frame.locator("#progress-message").textContent(),/^Could not import/);
    await frame.locator("#progress-json").fill(exported);
    await frame.getByRole("button",{name:"Import JSON"}).click();
    assert.match(await frame.locator("#progress-text").textContent(),/^1 of 10/);

    await frame.locator("#navigation button[data-open=m3]").click();
    assert.match(await frame.locator("#eoq-metrics").textContent(),/100 units.*120 units/);
    assert.equal(await frame.locator("#charts canvas").count(),3);
    assert.ok(await frame.locator("#charts canvas").first().evaluate(canvas=>
      canvas.getContext("2d").getImageData(0,0,canvas.width,canvas.height).data.some(channel=>channel>0)));
    await frame.getByLabel("Apply the all-unit discount").uncheck();
    assert.doesNotMatch(await frame.locator("#eoq-metrics").textContent(),/120 units/);
    await frame.locator("#lab-demand").fill("2000");
    assert.match(await frame.locator("#eoq-metrics").textContent(),/141.42 units/);
    await frame.locator("#lab-demand").fill("0");
    assert.match(await frame.locator("#eoq-metrics").textContent(),/No order needed/);
    await frame.locator("#lab-holding").fill("0");
    assert.match(await frame.locator("#lab-error").textContent(),/within the shown limits/);
    const prediction=frame.locator("#quiz-lab fieldset").first();
    await prediction.getByRole("radio").nth(0).check();
    assert.match(await prediction.locator(".feedback").textContent(),/^Try again/);
    await prediction.getByRole("radio").nth(1).check();
    assert.match(await prediction.locator(".feedback").textContent(),/^Correct/);
    await page.setViewportSize({width:460,height:850});
    assert.ok(await frame.locator("#navigation").isVisible());
    assert.deepEqual(errors,[]);
    assert.deepEqual(outbound,[]);
  } finally {
    await browser.close();
  }
});
