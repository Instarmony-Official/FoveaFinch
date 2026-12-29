(() => {
  const $ = (id) => document.getElementById(id),
    arena = $("arena"),
    ctx = arena.getContext("2d", { willReadFrequently: true }),
    F = Finch;
  let nextScan = 0,
    exposure = null;
  let world,
    active = false,
    scripted = false,
    rev = 0,
    ticket = null,
    lastGoal = "",
    frame = 0,
    lastWall = 0,
    ms = 0,
    changed = false,
    anim = 0,
    ready = false,
    hadFirst = false,
    marks = [],
    shots = [],
    calls = 0,
    scans = 0,
    notes = [],
    modelIo = null,
    loading = false,
    waitingSince = 0,
    seq = 0;
  function line(level, msg) {
    notes.unshift({ level, msg, ms });
    notes.length = Math.min(notes.length, 35);
    $("trace").replaceChildren(
      ...notes.slice(0, 12).map((o) => {
        let p = document.createElement("p"),
          b = document.createElement("b");
        b.textContent = (o.ms / 1000).toFixed(2) + "s " + o.level;
        p.append(b, document.createTextNode(o.msg));
        return p;
      }),
    );
  }
  function getScan() {
    const v = F.scan(ctx.getImageData(0, 0, arena.width, arena.height));
    scans++;
    return v;
  }
  function drawStats() {
    $("led").className = active ? "on" : "";
    $("clock").textContent = "场景 " + (ms / 1000).toFixed(1) + " s";
    if (loading && active) $("status").textContent = "全局决策中 · 已等 " + ((performance.now() - waitingSince)/1000).toFixed(1) + " s";
    $("ncalls").textContent = calls;
    $("nscan").textContent = scans;
    $("ms").textContent =
      shots.filter((x) => x.lit).length + "/" + shots.length;
    $("counts").textContent = shots.length + " 张曝光";
  }
  function initial(seed = 27) {
    world = makeWorld(arena, seed);
    world.render(0);
    ms = frame = 0;
    nextScan = 0;
    exposure = null;
    ready = hadFirst = changed = false;
    lastGoal = "";
    marks = [];
    shots = [];
    calls = scans = 0;
    notes = [];
    modelIo = null;
    ticket = null;
    lastWall = 0;
    $("roll").textContent = "等待第一张曝光。";
    $("details").textContent = "";
    $("ticket").textContent = "尚未签发动作票";
    drawStats();
  }
  function expose(ev) {
    if (!active || loading) return;
    let r = arena.getBoundingClientRect(),
      x = ((ev.clientX - r.left) * arena.width) / r.width,
      y = ((ev.clientY - r.top) * arena.height) / r.height;
    let result = world.click(x, y);
    result.rev = rev;
    result.by = ev.isTrusted ? "human" : "agent";
    shots.push(result);
    let tile = document.createElement("span");
    tile.className = "tile";
    tile.textContent =
      (ms / 1000).toFixed(1) +
      "s " +
      (F.names[result.color] || "空拍") +
      " " +
      (result.lit ? "✓" : "×");
    const crop = document.createElement("canvas");
    crop.width = 70;
    crop.height = 42;
    crop
      .getContext("2d")
      .drawImage(
        arena,
        Math.max(0, x - 35),
        Math.max(0, y - 21),
        70,
        42,
        0,
        0,
        70,
        42,
      );
    tile.prepend(crop);
    if (result.lit) {
      exposure = document.createElement("canvas");
      exposure.width = arena.width;
      exposure.height = arena.height;
      const k = exposure.getContext("2d");
      k.drawImage(arena, 0, 0);
      k.strokeStyle = "#fff";
      k.lineWidth = 1;
      k.strokeRect(x - 17, y - 11, 34, 22);
    }
    if (shots.length === 1) $("roll").replaceChildren();
    $("roll").append(tile);
    line("L0", tile.textContent);
    drawStats();
  }
  arena.addEventListener("pointerdown", expose);
  function pointer(p) {
    let r = arena.getBoundingClientRect();
    arena.dispatchEvent(
      new PointerEvent("pointerdown", {
        bubbles: true,
        clientX: r.left + (p.x * r.width) / arena.width,
        clientY: r.top + (p.y * r.height) / arena.height,
        button: 0,
        pointerType: "mouse",
      }),
    );
  }
  function halt(msg) {
    active = false;
    ready = false;
    loading = false;
    ticket = null;
    seq++;
    rev++;
    cancelAnimationFrame(anim);
    $("status").textContent = msg;
    $("ticket").textContent = "无有效动作票 · 输入已释放";
    line("L2", msg);
    drawStats();
  }
  async function plan(goal) {
    let epoch = seq,
      version = ++rev;
    ticket = null;
    loading = true;
    waitingSince = performance.now();
    ready = false;
    $("ticket").textContent = "旧票已撤销 · 等待新目标";
    $("status").textContent = "全局决策中";
    line("L2", "使旧票失效，提交指令：" + goal);
    let prior = lastGoal;
    lastGoal = goal;
    let scene = F.evidence(getScan()),
      start = performance.now();
    calls++;
    drawStats();
    try {
      let out;
      if ($("backend").value === "model") {
        if (location.protocol === "file:")
          throw Error("模型模式请先启动 serve.py，再打开 localhost 页面。");
        let res = await fetch("/plan", {
          method: "POST",
          signal: AbortSignal.timeout(150000),
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify({ goal, previous: prior, scene }),
        });
        out = await res.json();
        if (!res.ok) throw Error(out.error || "模型不可用");
      } else {
        await Promise.resolve();
        out = F.localPlan(goal, scene);
      }
      if (!active || seq !== epoch || rev !== version) return;
      loading = false;
      const dt = Math.round(performance.now() - start);
      modelIo = out;
      ready = true;
      hadFirst = true;
      nextScan = ms;
      ticket = F.ticket(out.color, version, ms);
      marks.push({
        ms,
        version,
        goal,
        scene,
        color: out.color,
        backend: out.backend,
        roundTripMs: dt,
        inferenceMs: out.inferenceMs,
        backendMs: out.totalMs,
        // This is historical once loaded; do not add it to every request.
        processModelLoadMs: out.modelLoadMs,
        outputTokens: out.outputTokens,
        schemaValid: out.schemaValid,
        inputTokens: out.inputTokens,
        selector: out.selector ?? null,
        device: out.device || "browser",
      });
      $("ticket").textContent = ticket
        ? "v" + version + " · 跟踪" + F.names[ticket.color] + "，仅在光带内曝光"
        : "v" + version + " · 不曝光";
      $("status").textContent = ticket ? "像素跟踪中" : "等待新指令";
      line(
        "L3",
        out.backend +
          " → " +
          (F.names[out.color] || "停拍") +
          " · " +
          dt +
          " ms",
      );
      $("details").textContent =
        "决策器：" +
        out.backend +
        " / " +
        (out.device || "浏览器") +
        " · 最近一次指令往返 " +
        dt +
        " ms；没有外部 API 调用。";
      drawStats();
    } catch (e) {
      if (active && epoch === seq && version === rev) {
        halt("决策失败，已停止");
        $("details").textContent = e.message;
        line("L3", e.message);
      }
    }
  }
  function loop(wall) {
    if (!active) return;
    if (!lastWall) lastWall = wall;
    // First model cold start is a pre-roll; subsequent decisions never pause the simulated clock.
    if (hadFirst) ms += Math.min(100, wall - lastWall);
    lastWall = wall;
    frame++;
    world.render(ms);
    if (scripted && hadFirst && !changed && ms >= 6100) {
      changed = true;
      $("goal").value = "改主意了，不拍红鸟，换成湖蓝色";
      plan($("goal").value);
    }
    if (ready && ticket && ms >= ticket.expires) {
      ticket = null;
      $("ticket").textContent = "动作票到期，不能继续曝光";
      $("status").textContent = "等待新指令";
      line("L2", "16 秒票据已到期");
    }
    if (ready && ticket && ms + 0.5 >= nextScan) {
      const v = getScan(),
        p = F.act(ticket, v, ms, rev, active);
      nextScan = ms + F.interval(ticket, v, ms);
      if (p) pointer(p);
    }
    if (frame % 4 === 0) drawStats();
    if (scripted && ms >= 45000 && marks.length < 2) {
      halt("第二次决策超时，演示未完成");
      return;
    }
    if (scripted && marks.length >= 2 && ms >= Math.max(13300, marks[1].ms + 6000)) {
      // Report only: never feed the evaluator into the next decision or alter the time limit.
      const demonstrated = marks.every(m => shots.some(s => s.by === "agent" && s.rev === m.version && s.lit && s.color === m.color));
      halt(demonstrated ? "双阶段演示完成" : "演示结束，未命中全部阶段");
      return;
    }
    anim = requestAnimationFrame(loop);
  }
  function start(script) {
    if (active) halt("重开");
    seq++;
    scripted = script;
    active = true;
    initial();
    if (script) $("goal").value = "只拍珊瑚红色的鸟";
    line("L1", "仅从画布读取 RGBA；不读取鸟的坐标。");
    lastWall = 0;
    plan($("goal").value);
    anim = requestAnimationFrame(loop);
  }
  $("start").onclick = () => start(true);
  $("apply").onclick = () => {
    if (!$("goal").value.trim()) return;
    if (active) {
      scripted = false;
      plan($("goal").value);
    } else start(false);
  };
  $("stop").onclick = () => halt("人工急停");
  $("backend").onchange = () => {
    if (active) halt("决策器已更换，请重新开始");
  };
  document.querySelectorAll("[data-goal]").forEach(
    (b) =>
      (b.onclick = () => {
        $("goal").value = b.dataset.goal;
        $("apply").click();
      }),
  );
  window.addEventListener("blur", () => {
    if (active) halt("窗口失焦，已停止");
  });
  document.addEventListener("visibilitychange", () => {
    if (document.hidden && active) halt("页面隐藏，已停止");
  });
  window.addEventListener("offline", () => {
    if (active) halt("网络断开，已停止");
  });
  window.addEventListener("keydown", (e) => {
    if (e.key === "Escape" && active) halt("Esc 急停");
  });
  $("save").onclick = () => {
    const c = document.createElement("canvas");
    c.width = 920;
    c.height = 680;
    const k = c.getContext("2d");
    k.fillStyle = "#15201b";
    k.fillRect(0, 0, 920, 680);
    k.fillStyle = "#c8ef99";
    k.font = "bold 19px sans-serif";
    k.fillText("FOVEAFINCH  /  FIELD NOTE 001", 35, 40);
    k.fillStyle = "#eef3e8";
    k.font = "bold 38px sans-serif";
    k.fillText("只拍这一瞬。", 35, 95);
    k.drawImage(exposure || arena, 35, 117, 850, 385);
    k.font = "20px sans-serif";
    k.fillText(
      "指令 " +
        marks.length +
        " 轮  /  曝光 " +
        shots.length +
        " 张  /  光带命中 " +
        shots.filter((s) => s.lit).length +
        " 张",
      35,
      542,
    );
    k.font = "17px sans-serif";
    for (const [i, m] of marks.slice(-2).entries())
      k.fillText(
        m.goal.slice(0, 28) + " → " + (F.names[m.color] || "停拍"),
        35,
        583 + i * 27,
      );
    k.fillStyle = "#acbdaf";
    k.font = "14px sans-serif";
    k.fillText(
      "本地合成场景 · " + (modelIo?.backend || "无决策") + " · 非 Skydive 测评",
      35,
      652,
    );
    let a = document.createElement("a");
    a.href = c.toDataURL("image/png");
    a.download = "FoveaFinch-field-note.png";
    a.click();
  };
  // Read-only post-hoc diagnostics, not read by planner or executor.
  window.finchReport = () =>
    JSON.parse(
      JSON.stringify({
        active,
        ms,
        marks,
        shots,
        calls,
        scans,
        status: $("status").textContent,
      }),
    );
  initial();
  if (location.protocol !== "file:")
    fetch("/health")
      .then((r) => r.json())
      .then((r) => {
        if (!active && r.model) {
          $("backend").value = "model";
          $("details").textContent =
            "可用本机模型：" + r.name + "。首次加载可能较慢。";
        }
      })
      .catch(() => {});
})();
