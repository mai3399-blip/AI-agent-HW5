/* Drive the production HTML inside the same sandboxed srcdoc as the notebook. */
const fs = require("node:fs");
const path = require("node:path");
const {pathToFileURL} = require("node:url");
const assert = require("node:assert/strict");
const {execFileSync} = require("node:child_process");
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
    assert.match(html,/inventory-academy-frame/);
    const wrapper=process.argv[2]+".preview.html";
    fs.writeFileSync(wrapper,'<style>body{margin:0}</style>'+html);
    const verifiedLine=execFileSync("git",["show","72198544941cfc6befe877170e667f71c4712556:inventory_service.py"],
      {encoding:"utf8"}).split(/\r?\n/)[268];
    await page.addInitScript(line => {
      if(window!==window.top) return;
      window.tutorProbe={calls:[],mode:"missing",hold:true,release:null};
      window.google={colab:{kernel:{invokeFunction:async (name,args)=>{
        const probe=window.tutorProbe;
        probe.calls.push({name,args});
        if(probe.hold) await new Promise(resolve=>{probe.release=resolve;});
        const [action]=args;
        const result=action==="reset"?{reset:true}:probe.mode==="missing"?{error:"חסרים Colab Secrets"}:
          {answer:"תשובת בדיקה מדומה: כאן הכלי מחשב את אומדן הביקוש [S1].",
            sources:[{id:"S1",file:"inventory_service.py",first:269,last:269,text:line}]};
        return {data:{"application/json":result}};
      }}}};
    },verifiedLine);
    await page.goto(pathToFileURL(wrapper).href);
    const frame=page.frameLocator("iframe");
    const screenshot=async name=>{
      if(screenshots) await page.locator("iframe").screenshot({path:path.join(screenshots,name+".png")});
    };
    const nav=frame.locator("#chapters button");
    assert.equal(await nav.count(),6);
    const data=await frame.locator("#lesson-data").evaluate(el=>JSON.parse(el.textContent));
    assert.deepEqual(data.map(chapter=>chapter.sections.length),[4,6,6,5,6,4]);
    const componentGrid=frame.locator("#core .concept-grid");
    const cardLayout=()=>componentGrid.evaluate(grid=>[...grid.children].map(card=>{
      const {x,y,height}=card.getBoundingClientRect();
      return {x,y,height};
    }));
    assert.deepEqual(await componentGrid.locator("h3 bdi").allTextContents(),
      ["LLM","Python","LangGraph","Supabase & PostgreSQL"]);
    assert.equal(await componentGrid.locator(".concept-example").count(),4);
    const desktopCards=await cardLayout();
    assert.equal(new Set(desktopCards.map(card=>card.x)).size,2);
    assert.equal(new Set(desktopCards.map(card=>card.y)).size,2);
    assert.equal(new Set(desktopCards.map(card=>card.height)).size,1);
    const introText=data[0].foundation.text.split("# ארבעת הרכיבים המרכזיים\n")[1].split("\n# איך בנינו")[0];
    const renderedCards=await componentGrid.textContent();
    for(const paragraph of introText.split("\n").filter(line=>!line.includes(" — "))){
      assert.ok(renderedCards.includes(paragraph),"The cards must retain every original paragraph");
    }
    const introArchitecture=frame.locator('#core [data-activity="architecture"]');
    assert.ok(await componentGrid.evaluate(grid=>grid.nextElementSibling.dataset.activity==="architecture"));
    await introArchitecture.getByRole("button",{name:"PostgreSQL",exact:true}).click();
    assert.equal(await introArchitecture.locator('[aria-current="step"]').first().textContent(),"PostgreSQL");
    await introArchitecture.getByRole("button",{name:"הבא",exact:true}).click();
    await screenshot("16-intro-desktop");
    await nav.nth(1).click();
    assert.deepEqual(await componentGrid.locator("h3 bdi").allTextContents(),
      ["products","suppliers","supplier_products"]);
    await nav.nth(0).click();
    const find=(chapter,kind,match=()=>true)=>{
      const matches=block=>block.kind===kind&&match(block);
      for(const [index,section] of data[chapter].sections.entries()) {
        if(section.blocks.some(matches)) return [index,-1];
        const part=section.parts.findIndex(item=>item.blocks.some(matches));
        if(part>=0) return [index,part];
      }
      assert.fail("Missing lesson: "+kind);
    };
    const open=async(chapter,kind,match)=>{
      await nav.nth(chapter).click();
      await frame.locator("#deeper > summary").click();
      const [index,part]=find(chapter,kind,match);
      await frame.locator("#section").selectOption(String(index));
      if(part>=0) await frame.locator("[data-parts] > .offset > .controls > button").nth(part).click();
      return frame.locator('#lesson [data-activity="'+kind+'"]').first();
    };
    await frame.getByRole("heading",{name:"מה אנחנו בכלל בונים?",level:1,exact:true}).waitFor();
    await frame.locator("#core").getByText(/אנחנו בונים סוכן AI עבור עסק שמוכר ציוד משרדי/).waitFor();
    await screenshot("01-introduction");
    await frame.locator("#done").click();
    assert.match(await frame.locator("#progress-text").textContent(),/1 מתוך/);
    await frame.locator("#next").click();
    await frame.locator("#prev").click();
    assert.equal(await frame.locator("#done").getAttribute("aria-pressed"),"true");
    assert.equal(await frame.locator("#progress").getAttribute("max"),"6");
    await frame.locator("#tutor-open").click();
    assert.deepEqual(await page.evaluate(()=>window.tutorProbe.calls),[]);
    await frame.locator("#tutor-question").fill("מה זה RPC?");
    await frame.locator("#tutor-send").click();
    try {
      await frame.locator("#tutor-status").filter({hasText:/מכינה תשובה/}).waitFor({timeout:5000});
    } catch(error) {
      console.error("Tutor smoke test:",await frame.locator("#tutor-status").innerText(),
        await page.evaluate(()=>window.tutorProbe?.calls),errors);
      throw error;
    }
    await page.waitForFunction(()=>typeof window.tutorProbe.release==="function");
    await page.evaluate(()=>{window.tutorProbe.hold=false;window.tutorProbe.release();});
    await frame.locator("#tutor-status").filter({hasText:/חסרים Colab Secrets/}).waitFor();
    await frame.locator("#tutor-close").click();
    assert.equal(await frame.locator("#done").getAttribute("aria-pressed"),"true");

    let section=await open(0,"technology_lesson");
    for(const title of ["מודל השפה · LLM","כלי Python","LangGraph","Supabase ו־PostgreSQL"]) {
      await section.getByRole("button",{name:title,exact:true}).click();
      assert.equal(await section.locator(".node.active").textContent(),title);
    }
    for(let chapter=1;chapter<=4;chapter++){
      section=await open(chapter,"stage_journey");
      await section.getByRole("heading",{name:"מה כבר יש לנו?"}).waitFor();
      await section.getByRole("heading",{name:"מה שמרנו כתוצר?"}).waitFor();
    }
    await screenshot("11-prompt-overview");
    section=await open(0,"architecture");
    await section.getByRole("button",{name:"PostgreSQL",exact:true}).click();
    assert.equal(await section.locator('[aria-current="step"]').first().textContent(),"PostgreSQL");
    await screenshot("02-architecture");
    section=await open(0,"paper_intro");
    await section.getByRole("button",{name:"מלאי ביטחון · 40",exact:true}).click();
    await section.getByText(/כמות שרוצים לשמור ככרית/).waitFor();
    await section.getByRole("slider").fill("7");
    await section.getByText(/ירדנו מתחת לכרית הביטחון/).waitFor();
    await screenshot("12-guided-paper");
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
    const lab=frame.locator('#lesson [data-activity="local_experiment"]').first();
    await lab.getByRole("spinbutton").fill("-5");
    await lab.getByRole("status").getByText("נדחה: ביקוש יומי שלילי.").waitFor();
    await lab.getByRole("spinbutton").fill("20");
    await lab.getByRole("status").getByText(/עובר את בדיקת הביקוש/).waitFor();
    await screenshot("05-sql-expression");
    section=await open(1,"lifecycle");
    await section.getByRole("button",{name:"התקבלה",exact:true}).click();
    await section.getByText("340",{exact:true}).waitFor();
    section=await open(1,"test_lab");
    await section.getByRole("button",{name:"שתי הזמנות של 700",exact:true}).click();
    await section.getByLabel("מה צפוי לקרות?").selectOption("limit");
    await section.getByRole("button",{name:"הדגימי את שתי הבקשות"}).click();
    await section.getByText(/1,400 גדול מ־1,200/).waitFor();
    await section.getByText("איפה בודקים בקוד?",{exact:true}).click();
    assert.match(await section.locator("pre").textContent(),/split-two/);
    await screenshot("10-test-walkthrough");
    await section.getByLabel("יחידות בבקשה השנייה").fill("500");
    await section.getByRole("button",{name:"הדגימי את שתי הבקשות"}).click();
    await section.getByText(/לא עוברת את הגבול/).waitFor();
    for(let chapter=2;chapter<=4;chapter++){
      section=await open(chapter,"test_lab");
      await section.getByRole("button",{name:"חשפי תוצאה",exact:true}).click();
      await section.getByRole("heading",{name:"מה ידוע מהבדיקה המקורית?"}).waitFor();
    }

    section=await open(2,"tool_lesson",block=>block.args[0]==="estimate_demand");
    await section.getByRole("button",{name:"עקבי אחר הקוד"}).click();
    assert.match(await section.locator("pre").textContent(),/def estimate_demand/);
    assert.equal(await section.locator("pre").evaluate(el=>getComputedStyle(el).direction),"ltr");
    await section.getByText("מספר שורה בקובץ המקורי",{exact:true}).waitFor();
    await screenshot("06-python-tool");
    await page.evaluate(()=>{window.tutorProbe.mode="answer";});
    await section.getByRole("button",{name:"שאלו את המורה על הקוד הזה"}).click();
    await frame.locator("#tutor-context").getByText(/inventory_service.py/).waitFor();
    await frame.locator("#tutor-send").click();
    await frame.locator("#tutor-log").getByText("תשובת בדיקה מדומה: כאן הכלי מחשב את אומדן הביקוש [S1].",{exact:true}).waitFor();
    const first=await page.evaluate(()=>window.tutorProbe.calls.at(-1));
    assert.equal(first.name,"inventory_academy.tutor");
    assert.equal(first.args[2].file,"inventory_service.py");
    assert.equal(first.args[2].chapter,"פרומפט 2: הכלים");
    await frame.locator("#tutor-log summary").click();
    assert.equal(await frame.locator("#tutor-log pre").getAttribute("dir"),"ltr");
    await frame.locator("#tutor-question").fill("לא הבנתי, תסבירי בפשטות");
    await frame.locator("#tutor-send").click();
    await frame.locator("#tutor-log .tutor-turn").nth(4).waitFor();
    await screenshot("13-tutor-mocked");
    await frame.locator("#tutor-reset").click();
    await frame.locator("#tutor-status").filter({hasText:"השיחה נוקתה."}).waitFor();
    assert.equal(await frame.locator("#tutor-log .tutor-turn").count(),0);
    await frame.locator("#tutor-close").click();
    await section.getByRole("button",{name:"עקבי אחר הקוד"}).waitFor();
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
    await nav.nth(4).click();
    const core=frame.locator("#core");
    await core.getByRole("button",{name:/מפעילים את התרחיש פעם אחת/}).click();
    await core.getByText("התא המקורי",{exact:true}).click();
    await core.locator('pre[dir="ltr"]').getByText("if run_scenario_prompt:",{exact:true}).waitFor();
    await core.getByRole("button",{name:"חמשת התרחישים והתוצאות בפועל"}).click();
    for(const row of data[4].testing.scenarios){
      await core.getByRole("button",{name:row[1],exact:true}).click();
      await core.getByText("הבקשה המקורית למודל באנגלית",{exact:true}).click();
      assert.equal(await core.locator("pre").textContent(), row[4]);
      await core.getByRole("button",{name:"3 · התוצאה בפועל"}).click();
      await core.getByText(row[8][0][2],{exact:true}).waitFor();
    }
    await core.getByRole("button",{name:"איחור אצל ספק",exact:true}).click();
    await core.getByRole("button",{name:"2 · כלים וראיות"}).click();
    await core.getByText("reorder_point",{exact:true}).click();
    await core.getByText(/שתי קריאות כשלו/).waitFor();
    await screenshot("14-scenario-evidence");
    await core.getByRole("button",{name:"איפוס, הזזת שעון, קליטת הזמנות והמשך שיחה"}).click();
    await core.getByRole("button",{name:"receive_now",exact:true}).click();
    await core.getByRole("button",{name:"True",exact:true}).click();
    await core.getByText(/קולט הזמנות שנשלחו/).waitFor();
    await core.getByRole("button",{name:"False",exact:true}).click();
    await core.getByText("מדלג על קליטה.",{exact:true}).waitFor();
    await core.getByRole("button",{name:"טיוטה, שליחה וקבלה",exact:true}).click();
    await core.getByRole("button",{name:/קבלה חוזרת/}).click();
    await core.getByText(/0 הזמנות נוספות/).waitFor();
    await screenshot("15-notebook-operator");
    await core.getByRole("button",{name:"הבדיקות בקוד והמשמעות שלהן"}).click();
    await core.getByRole("button",{name:"אינטגרציה",exact:true}).click();
    await core.getByText(/החיבור השני ממתין/).waitFor();
    await core.getByText("פתחי את הקוד או את תיעוד ההרצה",{exact:true}).click();
    const code=core.locator('pre[dir="ltr"]');
    const firstLine=code.locator(".source-line button").first();
    await firstLine.click();
    assert.equal(await code.locator(".source-line.active").getAttribute("data-line"),"149");
    await core.getByRole("button",{name:"שאלו את המורה על הקוד הזה",exact:true}).click();
    assert.match(await frame.locator("#tutor-context").textContent(), /tests\/test_postgres\.py · שורה 149/);
    await frame.locator("#tutor-close").click();
    section=await open(5,"review_check");
    await section.getByRole("button",{name:"השווי להסבר"}).click();
    await section.getByRole("heading",{name:"דרך אחת להסביר"}).waitFor();
    await screenshot("09-knowledge-review");

    section=await open(5,"question",block=>block.args[2]==="inventory_create_draft");
    // The section may include another quiz; select by the original prompt.
    section=frame.locator('#lesson [data-activity="question"]').filter({hasText:"חפשי בפרק 1 את שם"});
    await section.getByRole("textbox").fill("לא בטוחה");
    await section.getByRole("button",{name:"בדיקה",exact:true}).click();
    await section.getByRole("status").getByText("כדאי לבדוק שוב.",{exact:true}).waitFor();
    await section.getByRole("textbox").fill("inventory_create_draft");
    await section.getByRole("button",{name:"בדיקה",exact:true}).click();
    await section.getByRole("status").getByText("נכון.",{exact:true}).waitFor();

    let sections=0;
    for(const [chapter,entry] of data.entries()) {
      await nav.nth(chapter).click();
      await frame.locator("#deeper > summary").click();
      for(const [index] of entry.sections.entries()) {
        await frame.locator("#section").selectOption(String(index));
        assert.ok((await frame.locator("#lesson").textContent()).trim());
        const parts=frame.locator("[data-parts] > .offset > .controls > button");
        for(let part=0;part<await parts.count();part++){
          await parts.nth(part).click();
          assert.ok((await frame.locator(".lesson-parts").textContent()).trim());
        }
        sections++;
      }
    }
    await nav.nth(0).click();
    await page.setViewportSize({width:390,height:900});
    const mobileCards=await cardLayout();
    assert.equal(new Set(mobileCards.map(card=>card.x)).size,1);
    assert.equal(new Set(mobileCards.map(card=>card.y)).size,4);
    await screenshot("17-intro-mobile");
    assert.equal(await frame.locator("html").getAttribute("dir"),"rtl");
    assert.ok(await frame.locator("html").evaluate(el=>el.scrollWidth<=el.clientWidth+1),"Mobile viewport overflows");
    assert.deepEqual(errors,[]);
    assert.deepEqual(requests,[]);
    console.log(`Chrome passed: six lessons, ${sections} optional sections, Chapter 4 workflow and evidence, mock Colab tutor bridge and mobile layout.`);
  } finally {
    await browser.close();
  }
}
main().catch(error=>{console.error(error);process.exitCode=1;});
