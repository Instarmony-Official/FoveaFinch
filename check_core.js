// No game truth or screenshots required to exercise safety/intent contracts.
const { readFileSync } = require("node:fs"),
  assert = require("node:assert/strict"),
  vm = require("node:vm");
vm.runInThisContext(readFileSync(__dirname + "/agent.js", "utf8"));
const F = globalThis.Finch;
const view = (x) => ({
  anchor: 200,
  w: 400,
  h: 230,
  items: [{ color: "teal", x, y: 60 }],
});
let t = F.ticket("teal", 4, 0);
assert(!F.act(t, view(201), 10, 3, true));
assert(!F.act(t, view(201), 10, 4, false));
assert(!F.act(t, { ...view(201), anchor: null }, 10, 4, true));
assert.deepEqual(F.act(t, view(201), 10, 4, true), { x: 201, y: 60 });
assert(!F.act(t, view(202), 320, 4, true));
F.act(t, view(240), 500, 4, true);
assert(F.act(t, view(204), 540, 4, true));
assert(!F.act(t, view(201), 16001, 4, true));
t = F.ticket("teal", 1, 0);
t.used = t.budget;
assert(!F.act(t, view(200), 1, 1, true));
assert.equal(F.ticket("arbitrary", 1, 0), null);
const obs = [
  { color: "coral", distance: 0.4 },
  { color: "teal", distance: 0.1 },
  { color: "gold", distance: 0.3 },
];
assert.equal(F.localPlan("停拍", obs).color, null);
assert.equal(F.localPlan("拍最近的那只", obs).color, "teal");
assert.equal(F.localPlan("不拍红色，改拍金色", obs).color, "gold");
assert.equal(F.localPlan("未知目标", obs).color, null);
let data = new Uint8ClampedArray(400 * 230 * 4);
assert.equal(F.scan({ data, width: 400, height: 230 }).items.length, 0);
console.log(
  "PASS: version, enable, anchor, budget, expiry, duplicate suppression/rearm, grammar, empty scene",
);
