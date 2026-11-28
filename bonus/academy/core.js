"use strict";
const Academy = (() => {
  const modules = [
    "Meet the Inventory Agent", "Database and Supabase", "Demand, EOQ and Inventory Calculations",
    "Understanding the 13 Tools", "LangGraph Architecture", "Smart Order Planning",
    "Budget and Database Safety", "Memory, Persistence and Idempotency", "Prompt Injection Lab", "Final Challenge"
  ];
  const defaults = {demand:1000, fee:10, holding:2, moq:60, pack:12, price:5,
                    discount:true, threshold:120, discountPrice:4.85};

  function eoq({demand, fee, holding}) {
    if (demand === 0) return 0;
    return Math.sqrt(2 * demand * fee / holding);
  }

  function lab(input) {
    const x = {...defaults, ...input};
    const numbers = ["demand","fee","holding","moq","pack","price","threshold","discountPrice"];
    if (numbers.some(key => !Number.isFinite(x[key]) || x[key] < 0) ||
        x.holding === 0 || x.price === 0 || x.discountPrice === 0 ||
        !["moq","pack","threshold"].every(key => Number.isSafeInteger(x[key]) && x[key] > 0) ||
        (x.discount && x.discountPrice > x.price)) {
      throw new RangeError("Use finite nonnegative demand and fee, positive costs and whole-number order rules. The tier price must be at or below the base price.");
    }
    const theoretical = eoq(x);
    const snap = q => Math.ceil(Math.max(x.moq, q) / x.pack) * x.pack;
    function costs(q) {
      const price = x.discount && q >= x.threshold ? x.discountPrice : x.price;
      const ordering = x.demand * x.fee / q;
      const holding = q / 2 * x.holding * price / x.price;
      const purchasing = x.demand * price;
      return {q, price, ordering, holding, purchasing, total:ordering + holding + purchasing};
    }
    if (!x.demand) return {theoretical, feasible:null, candidates:[], series:[]};
    const tiers = x.discount
      ? [{low:1, high:x.threshold, price:x.price}, {low:x.threshold, high:Infinity, price:x.discountPrice}]
      : [{low:1, high:Infinity, price:x.price}];
    const quantities = new Set();
    for (const tier of tiers) {
      const ideal = eoq({...x, holding:x.holding * tier.price / x.price});
      const points = [snap(tier.low), snap(ideal), snap(ideal) - x.pack];
      if (Number.isFinite(tier.high)) points.push(Math.floor((tier.high - 1) / x.pack) * x.pack);
      for (const q of points) {
        if (q >= x.moq && q >= tier.low && q < tier.high && q > 0) quantities.add(q);
      }
    }
    const candidates = [...quantities].map(costs).sort((a,b) => a.total - b.total || a.q - b.q);
    const max = Math.ceil(Math.max(snap(theoretical), ...quantities, x.discount ? x.threshold : 1) * 1.45);
    const min = Math.max(1, Math.floor(Math.max(1, theoretical) / 4));
    const points = new Set([min,max,...quantities]);
    for (let i=0; i<100; i++) points.add(Math.round(min + (max - min)*i/99));
    if (x.discount && x.threshold > 1) {
      points.add(x.threshold - 1);
      points.add(x.threshold);
    }
    return {theoretical, feasible:candidates[0], candidates, series:[...points].sort((a,b)=>a-b).map(costs)};
  }

  const questions = {
    m1:[
      {prompt:"Code reading · The write guard sees allow_replenishment = False. What happens to a proposed draft?",
       options:["The tool rejects the draft before calling PostgreSQL.","The tool reserves money and waits for approval.","The supplier message can override the flag."], answer:0,
       feedback:"The graph blocks order writes on an analysis-only turn. The supplier message is evidence and has no authority to change that flag."},
      {prompt:"Prediction · The model asks for a supplier lookup. Where does LangGraph go next?",
       options:["END, because the model has spoken.","ToolNode, then back to the agent with the result.","PostgreSQL writes an order automatically."], answer:1,
       feedback:"The conditional route sees a tool call. ToolNode runs the tool and adds its result to the messages, then control returns to the agent."},
      {prompt:"Debugging · A model quote looks right, but two drafts reserve the same balance. Where belongs the shared-budget check?",
       options:["Only in the model prompt.","Only in the displayed quote.","In the PostgreSQL draft transaction while the shared row is locked."], answer:2,
       feedback:"A quote uses a snapshot. A lock lets the second transaction check the balance after the first reservation is visible."},
      {prompt:"Scenario · North reports a 21-day delay. Who interprets the notice and who controls the allowed price?",
       options:["The model interprets the notice; SQL recalculates the draft price.","The supplier note controls both.","The graph calculates the price from the note."], answer:0,
       feedback:"The model can explain why the notice matters and choose a tool. SQL uses trusted supplier offers to price drafts."}
    ],
    lab:[
      {prompt:"Prediction · With demand 1,000 per year, cost $10 per order, and $2 holding per unit per year, what is the raw EOQ?",
       options:["50 units","100 units","200 units"], answer:1,
       feedback:"√(2 × 1,000 × 10 ÷ 2) = 100 units. Constraints and purchase prices are considered afterward."},
      {prompt:"Code reading · MOQ is 60 and a pack contains 12. Which choice is feasible?",
       options:["59 units","100 units","108 units"], answer:2,
       feedback:"108 is at least 60 and is divisible by 12. The theoretical EOQ of 100 does not fit into whole packs."},
      {prompt:"Scenario · An all-unit discount starts at 120 units. How many units get the lower price in a 120-unit order?",
       options:["All 120 units","Only the final unit","None until the order is larger than 120"], answer:0,
       feedback:"The condition is quantity at least 120. Once it is met, the tier price applies to every unit."}
    ]
  };

  const tasks = [
    {prompt:"Interpret North’s free-text delay notice", answer:"Model", reason:"The model interprets the evidence and can recommend comparing suppliers."},
    {prompt:"Calculate EOQ for the given demand and costs", answer:"Python tools", reason:"The same inputs give the same result under a fixed formula."},
    {prompt:"Route a tool call back to the agent with its result", answer:"LangGraph", reason:"The graph runs the tool node and routes execution back."},
    {prompt:"Reject concurrent drafts that exceed the shared budget", answer:"PostgreSQL", reason:"The database locks the shared state and checks funds before reserving them."}
  ];

  function progress(value = {}) {
    if (!value || typeof value !== "object" || Array.isArray(value)) throw new TypeError("Use a progress object.");
    if (value.version !== undefined && value.version !== 1) throw new TypeError("Unsupported progress file version.");
    const result = {version:1, answers:{}};
    for (const [section, items] of Object.entries(questions)) {
      result.answers[section] = {};
      for (const [index, answer] of Object.entries(value.answers?.[section] ?? {})) {
        if (/^(0|[1-9][0-9]*)$/.test(index) && items[index] &&
            Number.isInteger(answer) && answer >= 0 && answer < items[index].options.length) {
          result.answers[section][index] = answer;
        }
      }
    }
    return result;
  }

  function score(state, key) {
    const items = questions[key];
    const attempts = state.answers[key];
    return {attempted:Object.keys(attempts).length, correct:items.filter((q,i) => q.answer === attempts[i]).length,
            total:items.length};
  }

  return {modules, defaults, questions, tasks, eoq, lab, progress, score};
})();
if (typeof module !== "undefined") module.exports = Academy;
