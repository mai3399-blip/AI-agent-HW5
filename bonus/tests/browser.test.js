"use strict";
const test = require("node:test");
const assert = require("node:assert/strict");
const fs = require("node:fs");
const {chromium} = require(process.env.PLAYWRIGHT_CORE_PATH || "playwright-core");

test("six Hebrew chapters, exercises, code explorer and highlighted agent loop work offline in a sandbox", async()=>{
  const browser = await chromium.launch({executablePath:process.env.CHROME_PATH,headless:true});
  try {
    const page = await browser.newPage({viewport:{width:1200,height:850}});
    const errors = [], outbound = [];
    page.on("pageerror",error=>errors.push(error.message));
    await page.route("http**/*",route=>{outbound.push(route.request().url()); return route.abort();});
    const markup = fs.readFileSync(process.env.ACADEMY_HTML,"utf8").replaceAll("&","&amp;").replaceAll('"',"&quot;");
    await page.route("https://academy.test/prototype",route=>route.fulfill({
      contentType:"text/html; charset=utf-8",
      body:'<iframe sandbox="allow-scripts" style="width:100%;height:800px" srcdoc="'+markup+'"></iframe>'
    }));
    await page.goto("https://academy.test/prototype");
    const frame = page.frameLocator("iframe");
    const nav = frame.locator("#nav button");
    assert.equal(await nav.count(),6);
    assert.equal(await frame.locator("html").getAttribute("lang"),"he");
    assert.equal(await frame.locator("html").getAttribute("dir"),"rtl");
    const sidebar = await frame.locator("aside").boundingBox();
    const main = await frame.locator("main").boundingBox();
    assert.ok(sidebar.x >= main.x + main.width);
    assert.match(await frame.locator("h1:visible").textContent(),/הבנת המטלה/);
    await frame.getByText("12 המוצרים, מלאי פתיחה והצעות",{exact:true}).click();
    assert.equal(await frame.locator("table:visible tbody tr").count(),12);
    await frame.locator("#next").click();
    assert.match(await frame.locator("h1:visible").textContent(),/Prompt 1/);
    await frame.getByRole("button",{name:"כל מפתח ניסיון חוזר יידחה"}).click();
    assert.match(await frame.locator(".feedback").textContent(),/כדאי לבדוק שוב/);
    assert.match(await frame.locator(".feedback ~ details .focus:visible").textContent(),/for update/);
    await frame.getByRole("button",{name:"שתי בקשות יכולות לקרוא את אותה יתרה"}).click();
    assert.match(await frame.locator("#progress").textContent(),/1 מתוך 6/);
    await nav.nth(2).click();
    assert.ok(await frame.getByText("calculate_eoq",{exact:true}).isVisible());
    await nav.nth(3).click();
    const steps = frame.getByRole("heading",{name:/שורה אחר שורה/}).locator("..");
    const code = steps.locator(".focus .source-line");
    for (const [index, expected] of [/START/,/invoke/,/tools_condition/,/ToolNode/,/tools.*agent/,/END/].entries()) {
      assert.match(await code.textContent(),expected);
      if (index<5) await frame.getByRole("button",{name:"שלב הבא",exact:true}).click();
    }
    assert.ok(await frame.getByRole("button",{name:"שלב הבא",exact:true}).isDisabled());
    await nav.nth(4).click();
    assert.ok(await frame.getByText("מכירה חריגה · anomaly",{exact:true}).isVisible());
    await nav.nth(5).click();
    assert.match(await frame.locator("h1:visible").textContent(),/מה המרצה מצפה שנדע/);
    assert.ok(await frame.getByText("שחזור בלי כפילות",{exact:true}).isVisible());

    await frame.locator("#open-search").click();
    await frame.getByText("שאלות נפוצות על הקוד",{exact:true}).click();
    assert.equal(await frame.locator("#quick-search button").count(),9);
    await frame.getByRole("button",{name:"איפה התקציב נאכף?",exact:true}).click();
    assert.match(await frame.locator("#selected .focus").first().textContent(),/for update/);
    await frame.locator("#search").fill("calculate_eoq");
    await frame.locator("#results").getByRole("button",{name:"calculate_eoq",exact:true}).click();
    const selected = frame.locator("#selected");
    assert.match(await selected.locator("pre").first().textContent(),/return \(2 \* annual \* ordering/);
    assert.equal(await selected.locator("pre").first().evaluate(n=>getComputedStyle(n).direction),"ltr");
    assert.match(await selected.locator("a").first().getAttribute("href"),/72198544941cfc6befe877170e667f71c4712556.*#L47-L52$/);
    await selected.getByText("הצגת השורות מסביב",{exact:true}).first().click();
    assert.ok(await selected.locator("details[open] pre").first().isVisible());
    await frame.locator("#search").fill("תקציב");
    await frame.locator("#results").getByRole("button",{name:/הגנת טיוטה/}).click();
    await selected.getByText(/המשך הנתיב · inventory_create_draft · מחיר/).click();
    assert.match(await selected.locator("pre:visible .focus").last().textContent(),/subtotal \+ vendor.fee/);
    await frame.locator("#search").fill("abcdef-no-match");
    assert.match(await frame.locator("#result-count").textContent(),/לא נמצאו/);
    await page.setViewportSize({width:360,height:850});
    assert.ok(await frame.locator("html").evaluate(n=>n.scrollWidth <= n.clientWidth + 1));
    assert.deepEqual(errors,[]);
    assert.deepEqual(outbound,[]);
  } finally {
    await browser.close();
  }
});
