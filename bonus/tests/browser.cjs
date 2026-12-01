/* Drive the production HTML inside the same sandboxed srcdoc as the notebook. */
const fs = require("node:fs");
const path = require("node:path");
const {pathToFileURL} = require("node:url");
const assert = require("node:assert/strict");
const {chromium} = require(process.env.PLAYWRIGHT_CORE_PATH || "playwright-core");

async function main() {
  const html=fs.readFileSync(process.argv[2],"utf8");
  const screenshots=process.env.ACADEMY_REVIEW_SCREENSHOTS;
  const browser=await chromium.launch({executablePath:process.env.CHROME_PATH,headless:true});
  try {
    const page=await browser.newPage({viewport:{width:1360,height:1060}});
    const errors=[], requests=[];
    page.on("pageerror",error=>errors.push(error.message));
    await page.route("http**/*",route=>{requests.push(route.request().url());return route.abort();});
    const escaped=html.replaceAll("&","&amp;").replaceAll('"',"&quot;").replaceAll("<","&lt;").replaceAll(">","&gt;");
    const wrapper=process.argv[2]+".preview.html";
    fs.writeFileSync(wrapper,'<style>body{margin:0}iframe{width:100%;height:1050px;border:0}</style><iframe title="academy" sandbox="allow-scripts allow-popups allow-popups-to-escape-sandbox" srcdoc="'+escaped+'"></iframe>');
    await page.goto(pathToFileURL(wrapper).href);
    const frame=page.frameLocator("iframe");
    const screenshot=async name=>{
      if(screenshots) await page.locator("iframe").screenshot({path:path.join(screenshots,name+".png")});
    };
    const nav=frame.locator("#chapters button");
    assert.equal(await nav.count(),6);
    const data=await frame.locator("#lesson-data").evaluate(el=>JSON.parse(el.textContent));
    const find=(chapter,kind,match=()=>true)=>{
      const i=data[chapter].sections.findIndex(section=>section.blocks.some(block=>block.kind===kind&&match(block)));
      assert.notEqual(i,-1,kind);
      return i;
    };
    const open=async(chapter,kind,match)=>{
      await nav.nth(chapter).click();
      const index=find(chapter,kind,match);
      await frame.locator("#section").selectOption(String(index));
      return frame.locator('[data-activity="'+kind+'"]').first();
    };
    await frame.getByRole("heading",{name:"מה אנחנו בונים?",exact:true}).waitFor();
    await screenshot("01-introduction");
    await frame.locator("#done").click();
    assert.match(await frame.locator("#progress-text").textContent(),/1 מתוך/);
    await frame.locator("#next").click();
    await frame.locator("#prev").click();
    assert.equal(await frame.locator("#done").getAttribute("aria-pressed"),"true");

    let section=await open(0,"architecture");
    await section.getByRole("button",{name:"PostgreSQL",exact:true}).click();
    assert.equal(await section.locator('[aria-current="step"]').first().textContent(),"PostgreSQL");
    await screenshot("02-architecture");
    section=await open(0,"data_explorer");
    await section.getByLabel("מוצר",{exact:true}).selectOption("PEN-BLU");
    await section.getByLabel("תרחיש",{exact:true}).selectOption("anomaly");
    await section.getByText("2026-02-14 · 910 יחידות ברשומה החריגה.",{exact:true}).waitFor();
    await section.getByLabel("ימי מכירות").selectOption("7");
    assert.equal(await section.locator(".chart span").count(),7);
    await section.getByLabel("ימי מכירות").selectOption("30");
    await screenshot("03-data-explorer");
    section=await open(1,"schema_map");
    await section.getByRole("button",{name:"inventory_checkpoints",exact:true}).click();
    await section.getByRole("heading",{name:"האזור ששומר שיחות"}).waitFor();
    await screenshot("04-database-schemas");
    section=await open(1,"code_lesson",block=>block.args[0][0][0]==="primary key");
    await section.getByRole("button",{name:"check (daily_units >= 0)",exact:true}).click();
    await section.getByText("דוחה ביקוש יומי שלילי.",{exact:true}).waitFor();
    await section.getByRole("button",{name:"שורה 13",exact:true}).click();
    assert.match(await section.locator(".source-line.active").textContent(),/cap/);
    await section.getByRole("button",{name:"check (daily_units >= 0)",exact:true}).click();
    const lab=frame.locator('[data-activity="local_experiment"]').first();
    await lab.getByRole("spinbutton").fill("-5");
    await lab.getByRole("status").getByText("נדחה: ביקוש יומי שלילי.").waitFor();
    await lab.getByRole("spinbutton").fill("20");
    await lab.getByRole("status").getByText(/עובר את בדיקת הביקוש/).waitFor();
    await screenshot("05-sql-expression");
    section=await open(1,"lifecycle");
    await section.getByRole("button",{name:"התקבלה",exact:true}).click();
    await section.getByText("340",{exact:true}).waitFor();

    section=await open(2,"tool_lesson",block=>block.args[0]==="estimate_demand");
    await section.getByRole("button",{name:"עקבי אחר הקוד"}).click();
    assert.match(await section.locator("pre").textContent(),/def estimate_demand/);
    assert.equal(await section.locator("pre").evaluate(el=>getComputedStyle(el).direction),"ltr");
    await screenshot("06-python-tool");
    section=await open(3,"trace_lesson");
    await section.getByRole("button",{name:"▶ ניגון"}).click();
    await section.getByText("2 / 9",{exact:true}).waitFor({timeout:7000});
    await section.getByRole("button",{name:"השהיה"}).click();
    await section.getByRole("button",{name:"מהתחלה"}).click();
    for(let i=0;i<5;i++) await section.getByRole("button",{name:"הבא",exact:true}).click();
    await section.getByText("6 / 9",{exact:true}).waitFor();
    assert.equal(await section.locator('[aria-current="step"]').textContent(),"ToolNode");
    await screenshot("07-langgraph");
    section=await open(4,"scenario_lesson",block=>block.args[0]==="איחוד");
    await section.getByRole("button",{name:/2 · חזי/}).click();
    await section.getByText(/איזה כלי כדאי לקרוא קודם/).waitFor();
    await section.getByRole("button",{name:/4 · מה נצפה/}).click();
    await section.getByText(/750 דולר בנפרד/).waitFor();
    await screenshot("08-scenario");
    section=await open(4,"basket_compare");
    await section.getByText("$750.00",{exact:true}).waitFor();
    await section.getByRole("button",{name:"סל אחד",exact:true}).click();
    await section.getByText("$620.00",{exact:true}).waitFor();
    section=await open(5,"review_check");
    await section.getByRole("button",{name:"השווי להסבר"}).click();
    await section.getByRole("heading",{name:"דרך אחת להסביר"}).waitFor();
    await screenshot("09-knowledge-review");

    section=await open(5,"question",block=>block.args[2]==="inventory_create_draft");
    // The section may include another quiz; select by the original prompt.
    section=frame.locator('[data-activity="question"]').filter({hasText:"חפשי בפרק 1 את שם"});
    await section.getByRole("textbox").fill("לא בטוחה");
    await section.getByRole("button",{name:"בדיקה",exact:true}).click();
    await section.getByRole("status").getByText("כדאי לבדוק שוב.",{exact:true}).waitFor();
    await section.getByRole("textbox").fill("inventory_create_draft");
    await section.getByRole("button",{name:"בדיקה",exact:true}).click();
    await section.getByRole("status").getByText("נכון.",{exact:true}).waitFor();

    let sections=0;
    for(const [chapter,entry] of data.entries()) {
      await nav.nth(chapter).click();
      for(const [index] of entry.sections.entries()) {
        await frame.locator("#section").selectOption(String(index));
        assert.ok((await frame.locator("#lesson").textContent()).trim());
        sections++;
      }
    }
    await page.setViewportSize({width:390,height:900});
    assert.equal(await frame.locator("html").getAttribute("dir"),"rtl");
    assert.ok(await frame.locator("html").evaluate(el=>el.scrollWidth<=el.clientWidth+1),"Mobile viewport overflows");
    assert.deepEqual(errors,[]);
    assert.deepEqual(requests,[]);
    console.log(`Chrome passed: six chapters, ${sections} topics, interactive controls, mobile layout and nine captures.`);
  } finally {
    await browser.close();
  }
}
main().catch(error=>{console.error(error);process.exitCode=1;});
