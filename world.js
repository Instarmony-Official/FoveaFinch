/* World owns its actor state. The agent sees no fields of this closure. */
globalThis.makeWorld = function (canvas, seed = 27) {
  const W = 400,
    H = 230,
    c = canvas.getContext("2d", { willReadFrequently: true });
  canvas.width = W;
  canvas.height = H;
  const palette = { coral: "#ff736b", teal: "#48d4bd", gold: "#fbc450" };
  let s = seed >>> 0;
  function rand() {
    s = (Math.imul(s, 1664525) + 1013904223) >>> 0;
    return s / 4294967296;
  }
  const birds = Object.keys(palette).map((color, i) => ({
    color,
    y: 73 + 44 * i,
    speed: 86 + 74 * rand(),
    phase: rand() * 720,
    bob: rand() * 6.28,
  }));
  let now = 0,
    live = [],
    ax = 0,
    flash = null;
  function poly(points, fill) {
    c.beginPath();
    points.forEach(([x, y], i) => (i ? c.lineTo(x, y) : c.moveTo(x, y)));
    c.closePath();
    c.fillStyle = fill;
    c.fill();
  }
  function render(ms) {
    now = ms;
    let t = ms / 1000;
    ax = 202 + 30 * Math.sin(t * 0.57 + seed * 0.09);
    const g = c.createLinearGradient(0, 0, 0, H);
    g.addColorStop(0, "#162535");
    g.addColorStop(0.62, "#3a5262");
    g.addColorStop(1, "#a37865");
    c.fillStyle = g;
    c.fillRect(0, 0, W, H);
    c.fillStyle = "#ffffff55";
    for (let i = 0; i < 29; i++) {
      const x = (i * 97 + seed * 7) % 400,
        y = (i * 41 + seed * 5) % 119;
      c.fillRect(x, y, 1, 1);
    }
    c.fillStyle = "#e2c1a533";
    c.beginPath();
    c.arc(323, 56, 31, 0, Math.PI * 2);
    c.fill();
    poly(
      [
        [0, 178],
        [44, 136],
        [98, 162],
        [159, 106],
        [216, 161],
        [255, 141],
        [307, 164],
        [371, 128],
        [400, 154],
        [400, 230],
        [0, 230],
      ],
      "#334955",
    );
    poly(
      [
        [0, 197],
        [54, 166],
        [111, 185],
        [175, 158],
        [241, 191],
        [306, 156],
        [365, 174],
        [400, 166],
        [400, 230],
        [0, 230],
      ],
      "#263c44",
    );
    c.fillStyle = "#e5c36f23";
    c.fillRect(ax - 13, 0, 26, H);
    c.fillStyle = "#ebd799";
    c.fillRect(Math.round(ax - 13), 0, 26, 6);
    c.fillStyle = "#f0d99180";
    c.fillRect(ax - 13, 6, 1, H);
    c.fillRect(ax + 12, 6, 1, H);
    live = birds.map((b) => {
      let raw = (b.phase + t * b.speed) % 720;
      let dir = raw < 360 ? 1 : -1;
      let x = 20 + (dir === 1 ? raw : 720 - raw),
        y = b.y + 9 * Math.sin(2.1 * t + b.bob);
      c.save();
      c.translate(x, y);
      c.scale(dir, 1);
      poly(
        [
          [-13, 2],
          [-6, 5],
          [9, 1],
          [14, -3],
          [5, -3],
          [0, -5],
          [-5, -3],
        ],
        palette[b.color],
      );
      poly(
        [
          [-5, 0],
          [-15, -9 - 4 * Math.sin(t * 6 + b.bob)],
          [-3, -6],
          [4, -1],
        ],
        palette[b.color],
      );
      poly(
        [
          [-4, 0],
          [-10, 6],
          [-1, 4],
          [6, 0],
        ],
        "#e5e9ed",
      );
      c.fillStyle = "#263849";
      c.fillRect(7, -2, 1, 1);
      c.restore();
      return { ...b, x, y };
    });
    if (flash && ms - flash.at < 265) {
      let a = 1 - (ms - flash.at) / 265;
      c.strokeStyle = "rgba(255,255,255," + a + ")";
      c.lineWidth = 1;
      c.beginPath();
      c.arc(flash.x, flash.y, 12 + (1 - a) * 8, 0, Math.PI * 2);
      c.stroke();
    }
  }
  function click(x, y) {
    flash = { x, y, at: now };
    let b = live.find(
      (p) => Math.abs(x - p.x) <= 14 && Math.abs(y - p.y) <= 12,
    );
    return {
      color: b?.color ?? null,
      lit: !!b && Math.abs(b.x - ax) <= 13,
      x: Math.round(x),
      y: Math.round(y),
      at: now,
    };
  }
  // Independent hidden evaluator; solely for the harness AFTER decision execution.
  function opportunity(target) {
    return !!live.find((b) => b.color === target && Math.abs(b.x - ax) <= 13);
  }
  return { render, click, opportunity };
};
