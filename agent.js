/* Screen-only agent core. No DOM/world/scoring imports. */
globalThis.Finch = (() => {
  const names = { coral: "珊瑚红", teal: "湖蓝", gold: "金黄" },
    keys = Object.keys(names);
  const rgb = [
    [255, 115, 107],
    [72, 212, 189],
    [251, 196, 80],
  ];
  function scan(frame) {
    const { width: w, height: h, data: d } = frame;
    let sum = 0,
      n = 0;
    for (let x = 0; x < w; x++) {
      let k = (4 * w + x) * 4;
      if (
        Math.abs(d[k] - 235) +
          Math.abs(d[k + 1] - 215) +
          Math.abs(d[k + 2] - 153) <
        14
      ) {
        sum += x;
        n++;
      }
    }
    const anchor = n >= 6 ? sum / n : null;
    const acc = keys.map(() => ({ sx: 0, sy: 0, n: 0 }));
    for (let y = 10; y < h; y += 2)
      for (let x = 0; x < w; x += 2) {
        let k = 4 * (w * y + x);
        for (let i = 0; i < 3; i++) {
          let p = rgb[i];
          if (
            Math.abs(d[k] - p[0]) +
              Math.abs(d[k + 1] - p[1]) +
              Math.abs(d[k + 2] - p[2]) <
            40
          ) {
            acc[i].sx += x;
            acc[i].sy += y;
            acc[i].n++;
            break;
          }
        }
      }
    return {
      anchor,
      w,
      h,
      items: acc.flatMap((a, i) =>
        a.n >= 6 ? [{ color: keys[i], x: a.sx / a.n, y: a.sy / a.n }] : [],
      ),
    };
  }
  function evidence(v) {
    return v.items.map((p) => ({
      color: p.color,
      x: +(p.x / v.w).toFixed(3),
      distance:
        v.anchor === null ? 1 : +(Math.abs(p.x - v.anchor) / v.w).toFixed(3),
    }));
  }
  function localPlan(goal, obs) {
    const terms = {
      coral: /珊瑚红|红色?|coral|red/gi,
      teal: /湖蓝|蓝色?|青色?|teal|blue/gi,
      gold: /金黄|金色?|黄色?|gold|yellow/gi,
    };
    let g = goal.trim(),
      sel = null;
    if (/暂停|停拍|别拍了|stop|cancel|halt/i.test(g)) {
    } else if (/最近|nearest|closest/i.test(g) && obs.length)
      sel = [...obs].sort((a, b) => a.distance - b.distance)[0].color;
    else if (/最远|farthest|furthest/i.test(g) && obs.length)
      sel = [...obs].sort((a, b) => b.distance - a.distance)[0].color;
    else {
      const pos = [];
      for (const [color, re] of Object.entries(terms)) {
        for (const m of g.matchAll(re)) {
          let before = g
            .slice(0, m.index)
            .split(/[，,。.;；!！]/)
            .pop();
          if (
            !/(?:不要|别|不拍|避开|排除|not|avoid|except|no)\s*(?:拍|the)?\s*$/i.test(
              before,
            )
          )
            pos.push({ idx: m.index, color });
        }
      }
      pos.sort((a, b) => a.idx - b.idx);
      sel = pos.at(-1)?.color ?? null;
    }
    return {
      color: sel,
      backend: "Grammar · 非模型",
      inputTokens: 0,
      inferenceMs: 0,
    };
  }
  function ticket(color, version, now) {
    if (!keys.includes(color)) return null;
    return {
      version,
      color,
      expires: now + 16000,
      anchor: "visible light band",
      budget: 12,
      armed: true,
      used: 0,
      lastAt: -1e5,
    };
  }
  function act(t, v, now, version, enabled) {
    if (
      !enabled ||
      !t ||
      t.version !== version ||
      now >= t.expires ||
      t.used >= t.budget ||
      v.anchor === null
    )
      return null;
    const p = v.items.find((i) => i.color === t.color);
    if (!p) {
      t.armed = true;
      return null;
    }
    const dx = Math.abs(p.x - v.anchor);
    if (dx > 18) {
      t.armed = true;
      return null;
    }
    if (dx > 8 || !t.armed || now - t.lastAt < 280) return null;
    t.armed = false;
    t.used++;
    t.lastAt = now;
    return { x: p.x, y: p.y };
  }
  function interval(t, v, now) {
    const p = t && v.items.find((i) => i.color === t.color);
    if (!p || v.anchor === null) return 50;
    let dx = p.x - v.anchor;
    // Normalised screen motion prior plus observed relative speed; never asks world for velocity.
    let vBound = 0.55 * v.w;
    if (t.lastObs && now > t.lastObs.time) {
      vBound = Math.max(
        vBound,
        (1.6 * Math.abs(dx - t.lastObs.dx) * 1000) / (now - t.lastObs.time),
      );
    }
    t.lastObs = { dx, time: now };
    return Math.max(
      1000 / 60,
      Math.min(200, (1000 * (Math.abs(dx) - 26)) / vBound),
    );
  }
  return { names, scan, evidence, localPlan, ticket, act, interval };
})();
