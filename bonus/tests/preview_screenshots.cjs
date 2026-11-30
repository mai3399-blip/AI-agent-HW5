/* Chrome layout review of actual Python-rendered states, without a notebook frontend. */
const fs = require("node:fs");
const path = require("node:path");
const assert = require("node:assert/strict");
const { chromium } = require(process.env.PLAYWRIGHT_CORE_PATH || "playwright-core");
const choices = [0, 4, 1, 1, 3, 1, 5, 3, 1];

async function main() {
  const output = process.env.ACADEMY_REVIEW_SCREENSHOTS;
  fs.mkdirSync(output, { recursive: true });
  const browser = await chromium.launch({ executablePath: process.env.CHROME_PATH, headless: true });
  try {
    const page = await browser.newPage({ viewport: { width: 1200, height: 1020 } });
    const sections = JSON.parse(fs.readFileSync(process.argv[2], "utf8"));
    for (const [index, [name, header, states]] of sections.entries()) {
      await page.setContent(`<!doctype html><html lang="he" dir="rtl"><meta charset="utf-8">
<style>
body{margin:0;background:#eef4f8;color:#163048;font:16px system-ui,Arial}
main{max-width:980px;margin:22px auto;padding:18px;background:white;border:1px solid #cfe1e8;border-radius:18px}
button{font:inherit;background:#e6f3f5;border:1px solid #9cc8c7;border-radius:8px;padding:5px 11px;margin:3px;cursor:pointer}
button[aria-pressed=true]{background:#bdece4} button:focus-visible{outline:3px solid #076b64} h3{margin:5px 0}
small{display:block;color:#405e73;margin:0 0 12px}
</style><main><small>סקירה מקומית · תצוגת מצבים מהמחברת</small>
<section id="head"></section><div id="choices"></div><section id="view" aria-live="polite"></section></main></html>`);
      await page.evaluate(([header, states]) => {
        document.querySelector("#head").innerHTML = header;
        const controls = document.querySelector("#choices");
        const view = document.querySelector("#view");
        view.innerHTML = states[0][1];
        if (states.length === 1) return;
        states.forEach(([label, markup], position) => {
          const button = document.createElement("button");
          button.textContent = label;
          button.setAttribute("aria-pressed", String(position === 0));
          button.onclick = () => {
            for (const item of controls.children) item.setAttribute("aria-pressed", String(item === button));
            view.innerHTML = markup;
          };
          controls.append(button);
        });
      }, [header, states]);
      if (index > 0) await page.locator("#choices button").nth(choices[index]).click();
      assert.equal(await page.locator("#view").innerHTML(), await page.evaluate(markup => {
        const el = document.createElement("div");
        el.innerHTML = markup;
        return el.innerHTML;
      }, states[choices[index]][1]));
      assert.equal(await page.locator('[dir="rtl"]').last().evaluate(el => getComputedStyle(el).direction), "rtl");
      assert.equal(await page.getByText("question(", { exact: false }).count(), 0);
      const code = page.locator('pre[dir="ltr"]');
      if (await code.count()) assert.equal(await code.first().evaluate(el => getComputedStyle(el).direction), "ltr");
      await page.locator("main").screenshot({ path: path.join(output, name + ".png") });
    }
    assert.equal(sections.length, 9);
    console.log("Captured nine Chrome views of Python-rendered lesson states.");
  } finally {
    await browser.close();
  }
}
main().catch(error => { console.error(error); process.exitCode = 1; });
