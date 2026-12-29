/* Post-hoc test harness only; not loaded into normal UI. Identical scenes, goals, score and input limits. */
function runBench(seed, period, goals = ["coral", "teal"]) {
  const canvas = document.createElement("canvas"),
    world = makeWorld(canvas, seed),
    c = canvas.getContext("2d", { willReadFrequently: true });
  const result = {
    seed,
    periodMs: period,
    opportunities: 0,
    successfulWindows: 0,
    actions: 0,
    wrong: 0,
    scans: 0,
    decisionCount: 2,
    reactionMs: [],
    scanWallMs: [],
  };
  let phase = -1,
    ticket = null,
    next = 0,
    opened = null,
    scored = false,
    step = 1000 / 60;
  for (let f = 0; f <= 798; f++) {
    let now = f * step,
      stage = now < 6100 ? 0 : 1,
      target = goals[stage];
    world.render(now);
    if (stage !== phase) {
      if (period === 0) next = now;
      phase = stage;
      ticket = Finch.ticket(target, stage, now);
      opened = null;
      scored = false;
    }
    const op = world.opportunity(target);
    if (op && opened === null) {
      opened = now;
      scored = false;
      result.opportunities++;
    }
    if (!op) {
      opened = null;
      scored = false;
    }
    if (now + 0.001 < next) continue;
    if (period !== 0) next += period;
    let t = performance.now(),
      v = Finch.scan(c.getImageData(0, 0, canvas.width, canvas.height));
    result.scanWallMs.push(performance.now() - t);
    result.scans++;
    const p = Finch.act(ticket, v, now, stage, true);
    if (period === 0) next = now + Finch.interval(ticket, v, now) - 0.001;
    if (!p) continue;
    const shot = world.click(p.x, p.y);
    result.actions++;
    if (shot.color !== target || !shot.lit) {
      result.wrong++;
      continue;
    }
    if (op && !scored) {
      result.successfulWindows++;
      result.reactionMs.push(now - opened);
      scored = true;
    }
  }
  return result;
}
globalThis.runBench = runBench;
