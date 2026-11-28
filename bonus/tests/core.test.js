"use strict";
const test = require("node:test");
const assert = require("node:assert/strict");
const A = require("../academy/core");

test("reference EOQ, zero demand and a zero ordering fee",()=>{
  assert.equal(A.eoq(A.defaults),100);
  assert.equal(A.lab({demand:0}).feasible,null);
  assert.deepEqual(A.lab({demand:0}).series,[]);
  const free = A.lab({fee:0,discount:false});
  assert.equal(free.theoretical,0);
  assert.equal(free.feasible.q,60);
  assert.equal(free.feasible.ordering,0);
});

test("MOQ and pack size constrain candidates and tiers change every unit",()=>{
  const x=A.lab({});
  assert.equal(x.theoretical,100);
  assert.equal(x.feasible.q,120);
  assert.equal(x.feasible.price,4.85);
  assert.ok(x.candidates.every(c=>c.q >= 60 && c.q % 12 === 0));
  const full=x.candidates.find(c=>c.q === 120);
  assert.equal(full.purchasing,4850);
  assert.ok(Math.abs(full.total-full.ordering-full.holding-full.purchasing)<1e-8);
  const plain=A.lab({discount:false});
  assert.ok([96,108].includes(plain.feasible.q));
  assert.ok(plain.series.every(c=>c.price===5));
});

test("threshold does not create an invalid quantity between packs",()=>{
  const plan=A.lab({threshold:121, moq:101});
  assert.ok(plan.candidates.every(c=>c.q >= 101 && c.q % 12 === 0));
  assert.equal(plan.candidates.find(c=>c.q===120).price,5);
  assert.equal(plan.candidates.find(c=>c.q===132).price,4.85);
});

test("invalid demand, holding cost, packs and discount are rejected",()=>{
  for(const input of [{demand:-1},{holding:0},{pack:2.5},{discountPrice:6},{price:NaN}]) {
    assert.throws(()=>A.lab(input),RangeError);
  }
});

test("progress saves only recognized answers, and permits further attempts",()=>{
  const state=A.progress({version:1,answers:{m1:{0:1,1:1,4:0,bad:0},lab:{0:99}},private:"ignored"});
  assert.deepEqual(A.score(state,"m1"),{attempted:2,correct:1,total:4});
  assert.deepEqual(A.score(state,"lab"),{attempted:0,correct:0,total:3});
  assert.equal(state.private,undefined);
  state.answers.m1[0]=0;
  assert.deepEqual(A.progress(JSON.parse(JSON.stringify(state))),state);
  assert.deepEqual(A.score(state,"m1"),{attempted:2,correct:2,total:4});
  assert.throws(()=>A.progress({version:2}),TypeError);
  assert.throws(()=>A.progress([]),TypeError);
});

test("the prototype has ten navigation entries and explanatory checks",()=>{
  assert.equal(A.modules.length,10);
  assert.equal(A.questions.m1.length,4);
  assert.equal(A.questions.lab.length,3);
  assert.equal(A.tasks.length,4);
  for (const item of [...A.questions.m1,...A.questions.lab]) {
    assert.ok(item.feedback.length>30);
    assert.ok(item.options[item.answer]);
  }
});
