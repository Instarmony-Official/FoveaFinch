(() => {
  "use strict";
  const $ = id => document.getElementById(id);
  const frag = location.hash.slice(1);
  let token;
  try { const p = new URLSearchParams(frag); token = p.get("token") || p.get("session") || p.get("sessionToken") || p.get("session_token") || p.get("ff-session") || (frag.includes("=") ? "" : decodeURIComponent(frag)); } catch { token = ""; }
  // Never echo or store the local session capability; it remains in the URL fragment only.
  const headers = () => ({ "X-FF-Session": token || "" });
  let state = null, displayed = null, frameBusy = false, pollBusy = false, actionBusy = false;
  let selection = null, dragging = null, blobURL = null, lastGoal = null, goalDirty = false, toastTimer = null;
  let capabilitySignature = "", anchorSignature = "", pendingSignature = "", historySignature = "", editSignature = "";
  const retained = new Map();
  let connected = false, closed = false;
  const reqOps = ["rename", "bold", "mark", "drag", "click", "hold"];

  const txt = (el, value) => { el.textContent = value === undefined || value === null ? "—" : String(value); };
  const show = (el, yes) => el.classList.toggle("hidden", !yes);
  const str = (v, fallback = "—") => v === undefined || v === null || v === "" ? fallback : typeof v === "object" ? JSON.stringify(v) : String(v);
  const json = v => { try { return JSON.stringify(v, null, 2); } catch { return String(v); } };
  const arr = v => Array.isArray(v) ? v : [];
  const idOf = a => str(a && (a.id ?? a.ticketId ?? a.ledgerId ?? a.operationId ?? a.ticket?.id), "");
  const same = (a, b) => String(a ?? "") === String(b ?? "");
  function node(tag, cls, text) { const e = document.createElement(tag); if (cls) e.className = cls; if (text !== undefined) e.textContent = String(text); return e; }
  function pill(el, text, tone = "muted") { el.className = "pill " + tone; txt(el, text); }
  function notice(el, text, tone = "") { el.className = "notice" + (tone ? " " + tone : ""); txt(el, text); }
  function toast(message, error = false) {
    const el = $("toast"); el.className = "toast" + (error ? " error" : ""); txt(el, message);
    clearTimeout(toastTimer); toastTimer = setTimeout(() => show(el, false), error ? 7500 : 4000);
  }
  function safeError(e) { return String(e && e.message ? e.message : e || "Request failed").slice(0, 500).replaceAll(token || "\u0000", "[session]"); }
  async function api(path, opts = {}) {
    const response = await fetch(path, { ...opts, credentials: "same-origin", cache: "no-store", headers: { ...headers(), ...(opts.headers || {}) } });
    let body;
    try { body = await response.json(); } catch { throw Error("Local API returned an unreadable response (" + response.status + ")"); }
    if (!response.ok || body?.ok === false) {
      const error = body?.error ?? body?.message ?? body?.result?.error ?? "Local request rejected (" + response.status + ")";
      throw Error(typeof error === "string" ? error : json(error));
    }
    return body && Object.prototype.hasOwnProperty.call(body, "result") && body.ok === true ? body.result : body;
  }
  async function action(name, payload = {}, options = {}) {
    if (actionBusy || closed) return null;
    actionBusy = true; updateControls();
    try {
      const result = await api("/api/action", { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify({ action: name, ...payload }) });
      if (!options.quiet) toast(options.success || "Request accepted: " + name.replaceAll("_", " "));
      if (name === "end_session") { closed = true; pill($("connection"), "Closed", "muted"); }
      return result;
    } catch (e) { toast(safeError(e), true); throw e; }
    finally { actionBusy = false; updateControls(); if (!closed) void poll(true); }
  }
  function fire(name, payload = {}, options) { void action(name, payload, options).catch(() => {}); }

  function statusTone(s) {
    const x = String(s || "").toLowerCase();
    if (/error|fail|reject|cancel|closed/.test(x)) return "bad";
    if (/hold|pause|stale|blocked|halt|pending|check/.test(x)) return "warn";
    if (/running|ready|verified|confirm|success|complete|active/.test(x)) return "good";
    return "muted";
  }
  function renderState() {
    if (!state) return;
    const s = state;
    closed = Boolean(s.closed) || closed;
    const status = s.cancelled ? "CANCELLED" : s.closed ? "CLOSED" : s.halted ? "HOLD / HALTED" : s.checking ? "CHECKING" : s.running ? "RUNNING" : str(s.status, "HOLD");
    pill($("session-status"), status, statusTone(status));
    txt($("app-name"), s.app?.name ?? s.app ?? "Local app");
    pill($("goal-version"), "v" + str(s.version, "—"), "accent");
    const newGoal = typeof s.goal === "string" ? s.goal : str(s.goal, "");
    if (!goalDirty || $("goal").value === lastGoal || $("goal").value === newGoal) {
      $("goal").value = newGoal; goalDirty = false;
    }
    lastGoal = newGoal;
    txt($("model-mode"), s.modelMode ?? "Unavailable");
    txt($("model-calls"), str(s.actualModelCalls, "0") + " / " + str(s.modelCallCap));
    txt($("model-state"), s.modelPending ? "Pending" : str(s.modelState, "Idle"));
    txt($("wall-ms"), Number.isFinite(Number(s.wallMs)) && s.wallMs !== null ? (Number(s.wallMs) / 1000).toFixed(2) + " s" : "—");
    txt($("verified"), Array.isArray(s.verified) ? s.verified.length : str(s.verified));
    txt($("admissions"), Array.isArray(s.admissions) ? s.admissions.length : str(s.admissions));
    txt($("inflight"), Array.isArray(s.inflight) ? s.inflight.length : s.inflight ? "Yes" : "No");
    const error = s.lastError || s.error;
    if (error) notice($("runtime-message"), str(error), "error");
    else if (s.exportViewNotice) notice($("runtime-message"),str(s.exportViewNotice),"warning");
    else if (s.cancelled || s.halted) notice($("runtime-message"), "HOLD: no active native execution. Review the current evidence and task version.", "warning");
    else if (s.checking) notice($("runtime-message"), "Checking live visual proof before admitting another operation.", "warning");
    else notice($("runtime-message"), "Session " + str(s.status, "ready") + " · task version " + str(s.version) + " · " + (s.running ? "execution running" : "awaiting explicit action"), s.running ? "good" : "");
    txt($("export-status"), s.latestExport ? "Verified native Save: "+str(s.latestExport.file)+" · "+str(s.latestExport.bytes)+" bytes · SHA-256 "+str(s.latestExport.sha256) : s.exportPending ? "Native Save in progress…" : "No native export yet.");
    txt($("download-frame"),s.frameFreshness==="last_verified"?"Download last verified frame":"Download current frame");
    renderCapabilities(); renderAnchors(); renderPending(); renderProposal(); renderHistory();
    renderFrameMeta(); renderAnchorOverlay(); updateControls();
  }
  function renderCapabilities() {
    const caps = arr(state?.capabilities).length ? arr(state.capabilities) : reqOps;
    const sig = caps.join("|"); if (sig === capabilitySignature) return;
    const prior = new Set([...$("capabilities").querySelectorAll("input:checked")].map(e => e.value));
    capabilitySignature = sig; $("capabilities").replaceChildren();
    for (const op of caps) {
      const label = node("label"); const input = node("input"); input.type = "checkbox"; input.value = String(op); input.checked = prior.has(String(op));
      input.addEventListener("change", updateControls); label.append(input, document.createTextNode(String(op))); $("capabilities").append(label);
    }
  }
  function fillAnchor(a) {
    $("target-id").value = idOf(a); $("target-label").value = str(a.label, "");
    $("replace-target").checked = true;
    const ops = new Set(arr(a.allowed).map(String));
    for (const input of $("capabilities").querySelectorAll("input")) input.checked = ops.has(input.value);
    clearSelection(false);
    toast("Draw a new rectangle on the current frame, then reconfirm " + idOf(a) + ".");
    updateControls();
  }
  function renderAnchors() {
    const anchors = arr(state?.anchors); const sig = JSON.stringify(anchors);
    if (sig === anchorSignature) return;
    anchorSignature = sig; txt($("anchor-count"), anchors.length); $("anchors").replaceChildren();
    if (!anchors.length) $("anchors").append(node("p", "empty", "No confirmed targets yet."));
    for (const a of anchors) {
      const item = node("div", "anchor-row"), main = node("div", "row-main");
      main.append(node("div", "row-title", idOf(a) + " · " + str(a.label, "(unlabeled)")));
      main.append(node("div", "row-meta mono", "Box " + str(a.box) + " · proof " + str(a.proofState)));
      if (a.confirmedNs !== undefined) main.append(node("div", "row-meta mono", "Confirmed ns: " + str(a.confirmedNs)));
      const tags = node("div", "row-tags"); for (const op of arr(a.allowed)) tags.append(node("span", "tag", op)); main.append(tags);
      const button = node("button", "btn secondary small", "Reconfirm"); button.type = "button"; button.addEventListener("click", () => fillAnchor(a));
      item.append(main, button); $("anchors").append(item);
    }
    for (const select of [$("macro-target"), $("macro-destination")]) {
      const prior = select.value; select.replaceChildren();
      const placeholder = node("option", "", select.id === "macro-target" ? "Choose confirmed target" : "Choose confirmed destination"); placeholder.value = ""; select.append(placeholder);
      for (const a of anchors) { const o = node("option", "", idOf(a) + " · " + str(a.label)); o.value = idOf(a); select.append(o); }
      if ([...select.options].some(o => o.value === prior)) select.value = prior;
    }
  }
  function renderPending() {
    const pending = arr(state?.pending); const ids = new Set(pending.map(idOf).filter(Boolean));
    for (const key of retained.keys()) if (!ids.has(key)) retained.delete(key);
    const sig = JSON.stringify(pending) + "|" + JSON.stringify([...retained]);
    if (sig === pendingSignature) return;
    pendingSignature = sig; txt($("pending-count"), pending.length); $("pending").replaceChildren();
    if (!pending.length) $("pending").append(node("p", "empty", "No pending authorized operations."));
    for (const t of pending) {
      const tid = idOf(t), op = t.operation ?? t.macro ?? t.op ?? t.action ?? t;
      const item = node("div", "ticket-row"), cb = node("input"); cb.type = "checkbox"; cb.checked = retained.get(tid) === true; cb.disabled = !tid;
      cb.dataset.ticketId = tid; cb.setAttribute("aria-label", "Retain ticket " + tid + " on revision");
      cb.addEventListener("change", () => { if (tid) retained.set(tid, cb.checked); syncRetainAll(); });
      const main = node("div", "row-main"); const title = typeof op === "string" ? op : str(op?.op ?? op?.action, "Operation");
      main.append(node("div", "row-title", title + " · " + str(op?.target ?? t.target ?? tid)));
      main.append(node("div", "row-meta mono", "Ticket " + str(tid) + " · v" + str(t.version) + " · " + str(t.status ?? t.state, "pending")));
      if (typeof op === "object") main.append(node("div", "row-meta mono", json(op)));
      const proof = t.proofState ?? t.proof ?? t.currentPixelProof; if (proof !== undefined) main.append(node("div", "row-meta", "Proof: " + str(proof)));
      item.append(cb, main); $("pending").append(item);
    }
    syncRetainAll();
  }
  function syncRetainAll() {
    const ids = arr(state?.pending).map(idOf).filter(Boolean), checked = ids.filter(id => retained.get(id) === true).length;
    $("retain-all").checked = ids.length > 0 && checked === ids.length;
    $("retain-all").indeterminate = checked > 0 && checked < ids.length;
  }
  function retainedIds() { return arr(state?.pending).map(idOf).filter(id => id && retained.get(id) === true); }
  function proposalId() { const p = state?.proposal; return p ? p.proposalId ?? p.id ?? p.ticketId ?? null : null; }
  function renderProposal() {
    const p = state?.proposal, el = $("proposal"); el.replaceChildren();
    if (!p) { pill($("proposal-status"), "None"); el.append(node("p", "empty", "No proposal. Ask Max or prepare explicitly supplied operations.")); return; }
    pill($("proposal-status"), str(p.status ?? "Awaiting review"), statusTone(p.status ?? "pending"));
    const id = proposalId(); if (id !== null) el.append(node("div", "row-meta mono", "Proposal " + str(id) + " · version " + str(p.version ?? state.version)));
    const origin = p.origin ?? p.source ?? p.model; if (origin !== undefined) el.append(node("div", "row-meta", "Origin: " + str(origin)));
    el.append(node("pre", "", json(p.operations ?? p.ops ?? p.plan ?? p)));
  }
  function renderList(el, values, empty) {
    el.replaceChildren(); if (!values.length) { el.append(node("p", "empty", empty)); return; }
    for (const r of values.slice(-20).reverse()) {
      const item = node("div", "history-row");
      const title = typeof r === "object" && r ? r.op ?? r.action ?? r.status ?? r.model ?? r.kind ?? "Record" : r;
      item.append(node("div", "row-title", str(title)));
      if (typeof r === "object") item.append(node("pre", "", json(r)));
      el.append(item);
    }
  }
  function renderHistory() {
    const hist = arr(state?.actualModelHistory), edits = arr(state?.recentEdits);
    const hs = JSON.stringify(hist), es = JSON.stringify(edits);
    if (hs !== historySignature) { historySignature = hs; renderList($("model-history"), hist, "No calls yet."); }
    if (es !== editSignature) { editSignature = es; renderList($("recent-edits"), edits, "No edits yet."); }
  }

  function frameFrozen() { return Boolean(dragging || selection); }
  function renderFrameMeta() {
    if (!displayed) { pill($("frame-badge"), "No frame"); txt($("frame-meta"), "Waiting for native RGB…"); }
    else {
      const stale = state && !same(displayed.frameId, state.frameId);
      pill($("frame-badge"), "Frame " + displayed.frameId, stale ? "warn" : "good");
      txt($("frame-meta"), displayed.width + " × " + displayed.height + " · receipt " + str(displayed.receiptNs) + (stale ? " · newer frame available" : ""));
    }
    show($("freeze-badge"), frameFrozen());
    const warning = $("selection-warning");
    if (selection && state && (!same(selection.frameId, state.frameId) || !same(selection.version, state.version))) {
      show(warning, true); notice(warning, "Draft is bound to displayed frame " + selection.frameId + " / v" + selection.version + ". The session has newer evidence. Clear and reselect if needed; the server will reject stale authority.", "warning");
    } else show(warning, false);
  }
  function renderAnchorOverlay() {
    const root = $("anchor-overlay"); root.replaceChildren();
    if (!displayed || !state || !same(displayed.frameId, state.frameId)) return;
    for (const a of arr(state.anchors)) {
      const b = a.box; if (!Array.isArray(b) || b.length !== 4 || b.some(x => !Number.isFinite(Number(x)))) continue;
      const [x,y,r,z] = b.map(Number); if (x < 0 || y < 0 || r <= x || z <= y || r > displayed.width || z > displayed.height) continue;
      const proof = str(a.proofState, "").toLowerCase();
      const marker = node("div", "anchor-marker" + (/hold|stale|missing|invalid|unconfirm/.test(proof) ? " stale" : ""));
      marker.style.left = (100*x/displayed.width) + "%"; marker.style.top = (100*y/displayed.height) + "%";
      marker.style.width = (100*(r-x)/displayed.width) + "%"; marker.style.height = (100*(z-y)/displayed.height) + "%";
      marker.append(node("span", "", idOf(a))); root.append(marker);
    }
  }
  async function loadFrame(s) {
    if (frameBusy || frameFrozen() || !s || s.frameId === undefined || s.frameId === null || same(displayed?.frameId, s.frameId)) return;
    frameBusy = true;
    const expected = {frameId:s.frameId, width:Number(s.frameWidth), height:Number(s.frameHeight), receiptNs:s.frameReceiptNs, version:s.version};
    let nextURL = null;
    try {
      const response = await fetch("/api/frame", {headers:headers(), credentials:"same-origin",cache:"no-store"});
      if (!response.ok) throw Error("Native frame unavailable (" + response.status + ")");
      const serverId = response.headers.get("X-FF-Frame-Id") || response.headers.get("X-Frame-Id");
      if (serverId && !same(serverId, expected.frameId)) return;
      const blob = await response.blob();
      // If the API has no explicit frame-ID header, recheck the state after bytes arrive.
      if (!serverId) {
        const check = await api("/api/state");
        if (!same(check?.frameId, expected.frameId)) { state = check; renderState(); return; }
      }
      nextURL = URL.createObjectURL(blob);
      const img = new Image(); img.src = nextURL;
      await new Promise((resolve,reject) => { if (img.complete && img.naturalWidth) resolve(); else { img.onload=resolve; img.onerror=()=>reject(Error("Frame image cannot be decoded")); } });
      if (frameFrozen() || !state || !same(state.frameId, expected.frameId)) return;
      if ((expected.width && img.naturalWidth !== expected.width) || (expected.height && img.naturalHeight !== expected.height)) throw Error("Native frame dimensions do not match state");
      const oldURL = blobURL; blobURL = nextURL; nextURL = null;
      displayed = { ...expected, width:img.naturalWidth, height:img.naturalHeight };
      $("frame").src = blobURL; show($("frame-wrap"), true); show($("frame-placeholder"), false);
      if (oldURL) URL.revokeObjectURL(oldURL);
      renderFrameMeta(); renderAnchorOverlay(); updateControls();
    } catch (e) { if (connected) notice($("runtime-message"), safeError(e), "error"); }
    finally { if (nextURL) URL.revokeObjectURL(nextURL); frameBusy = false; }
  }
  async function poll(force = false) {
    if (pollBusy || closed || !token) return;
    pollBusy = true;
    try {
      const s = await api("/api/state");
      if (!s || typeof s !== "object") throw Error("Invalid local session state");
      state = s; connected = true; pill($("connection"), "Local connected", "good");
      renderState(); if (!closed) await loadFrame(s);
    } catch (e) {
      connected = false; pill($("connection"), "Disconnected", "bad");
      notice($("runtime-message"), safeError(e), "error"); updateControls();
    } finally { pollBusy = false; }
  }
  function nativePoint(event) {
    const rect = $("frame").getBoundingClientRect();
    const x = Math.max(0, Math.min(displayed.width, (event.clientX - rect.left) * displayed.width / rect.width));
    const y = Math.max(0, Math.min(displayed.height, (event.clientY - rect.top) * displayed.height / rect.height));
    return [x,y];
  }
  function makeBox(a,b) { return [Math.floor(Math.min(a[0],b[0])),Math.floor(Math.min(a[1],b[1])),Math.ceil(Math.max(a[0],b[0])),Math.ceil(Math.max(a[1],b[1]))]; }
  function paintSelection(b) {
    const e = $("selection-rect"); if (!b || !displayed) { show(e,false); return; }
    e.style.left = 100*b[0]/displayed.width+"%"; e.style.top = 100*b[1]/displayed.height+"%";
    e.style.width = 100*(b[2]-b[0])/displayed.width+"%"; e.style.height = 100*(b[3]-b[1])/displayed.height+"%";
    show(e,true); txt($("selected-box"), "["+b.join(", ")+"] · "+(b[2]-b[0])+" × "+(b[3]-b[1])+" px · frame "+displayed.frameId);
  }
  function clearSelection(refresh = true) {
    selection = null; dragging = null; show($("selection-rect"),false); txt($("selected-box"),"Drag on the screenshot");
    renderFrameMeta(); updateControls(); if(refresh && state) void loadFrame(state);
  }
  const wrap = $("frame-wrap");
  wrap.addEventListener("pointerdown", e => {
    if (!displayed || !connected || closed || actionBusy || (e.pointerType === "mouse" && e.button !== 0)) return;
    if (!same(displayed.frameId,state?.frameId)) { toast("A newer native frame is available. Wait for it before selecting.",true); void loadFrame(state); return; }
    e.preventDefault(); selection = null; const start = nativePoint(e);
    dragging = { pointerId:e.pointerId, start, frameId:displayed.frameId, version:state?.version ?? displayed.version, startMs:performance.now() };
    wrap.setPointerCapture(e.pointerId); paintSelection(makeBox(start,start)); renderFrameMeta(); updateControls();
  });
  wrap.addEventListener("pointermove", e => { if (dragging && e.pointerId === dragging.pointerId) { e.preventDefault(); paintSelection(makeBox(dragging.start,nativePoint(e))); } });
  wrap.addEventListener("pointerup", e => {
    if (!dragging || e.pointerId !== dragging.pointerId) return; e.preventDefault();
    const drag = dragging, b=makeBox(drag.start,nativePoint(e)); dragging=null;
    if (wrap.hasPointerCapture(e.pointerId)) wrap.releasePointerCapture(e.pointerId);
    if (b[2]-b[0]<4 || b[3]-b[1]<4) { clearSelection(); toast("Draw a visible target rectangle at least 4 × 4 native pixels.",true); return; }
    selection={frameId:drag.frameId,version:drag.version,box:b,selectionMs:Math.max(0,Math.round(performance.now()-drag.startMs))};
    paintSelection(b); ["left","top","right","bottom"].forEach((k,i)=>$("box-"+k).value=b[i]); renderFrameMeta(); updateControls();
  });
  wrap.addEventListener("pointercancel", () => clearSelection());
  $("clear-selection").addEventListener("click", () => clearSelection());
  $("adjust-box").addEventListener("click",()=>{if(!selection||!displayed)return;const b=["left","top","right","bottom"].map(k=>Number($("box-"+k).value));if(!b.every(Number.isInteger)||b[0]<2||b[1]<2||b[2]>displayed.width-2||b[3]>displayed.height-2||b[2]-b[0]<8||b[3]-b[1]<8){toast("Fine rectangle must stay inside displayed native image.",true);return;}selection.box=b;paintSelection(b);updateControls();});
  for (const id of ["target-id","target-label","replace-target"]) $(id).addEventListener("input", updateControls);
  $("confirm-target").addEventListener("click", async () => {
    if (!selection || !state || actionBusy) return;
    const id=$("target-id").value.trim(),label=$("target-label").value.trim(), allowed=[...$("capabilities").querySelectorAll("input:checked")].map(e=>e.value);
    if (!id || !label || !allowed.length) {toast("Provide target ID, visible label and at least one allowed operation.",true);return;}
    if (arr(state.anchors).some(a=>same(idOf(a),id)) && !$("replace-target").checked) {toast("Existing ID requires explicit reconfirm / replace checkbox.",true);return;}
    try {
      await action("confirm_target",{frameId:selection.frameId,version:selection.version,id,label,box:[...selection.box],allowed,replace:$("replace-target").checked,selectionMs:selection.selectionMs},{success:"Target confirmation submitted."});
      clearSelection();
    } catch { /* retain screenshot and draft on failed authority confirmation */ }
  });

  $("macro-op").addEventListener("change", () => {
    const op=$("macro-op").value;
    show($("macro-argument-label"),op==="rename"); show($("macro-bold-label"),op==="bold"); show($("macro-color-label"),op==="mark"); show($("macro-destination-label"),op==="drag");
  });
  function manualOperations() {
    let value; try {value=JSON.parse($("manual-operations").value);} catch {throw Error("Manual operation input must be valid JSON.");}
    if (!Array.isArray(value)) throw Error("Manual operation input must be a JSON array.");
    return value;
  }
  $("add-operation").addEventListener("click", () => {
    try {
      const op=$("macro-op").value,target=$("macro-target").value;
      if (!target) throw Error("Select a confirmed target ID first.");
      const value={op,target};
      if(op==="rename"){value.newLabel=$("macro-argument").value.trim();if(!value.newLabel)throw Error("Enter a new label.");}
      else if(op==="bold")value.bold=$("macro-bold").checked;
      else if(op==="mark")value.color=$("macro-color").value;
      else if(op==="drag"){value.destination=$("macro-destination").value;if(!value.destination || value.destination===target)throw Error("Choose a different confirmed destination.");}
      const ops=manualOperations(); ops.push(value);$("manual-operations").value=json(ops);
    }catch(e){toast(safeError(e),true);}
  });
  $("clear-operations").addEventListener("click", () => {$("manual-operations").value="[]";});
  $("prepare").addEventListener("click", () => {
    try {const operations=manualOperations();if(!operations.length)throw Error("Add at least one typed operation.");fire("prepare",{operations,version:state?.version,origin:$("manual-origin").value},{success:"Manual proposal prepared. Review before approval."});}catch(e){toast(safeError(e),true);}
  });
  $("goal").addEventListener("input", () => {goalDirty=true; updateControls();});
  $("ask-model").addEventListener("click", () => {
    if (goalDirty && $("goal").value !== lastGoal) {toast("This goal is a draft. Use Revise with Ask Max checked to submit a new version.",true); return;}
    fire("ask_model",{version:state?.version},{success:"Actual Max request submitted; review the resulting proposal."});
  });
  $("approve").addEventListener("click", () => {const id=proposalId();if(id===null){toast("No explicit proposal ID to approve.",true);return;}fire("authorize",{proposalId:id,version:state?.version},{success:"Displayed proposal submitted for authorization."});});
  $("retain-all").addEventListener("change", () => {const checked=$("retain-all").checked;for(const t of arr(state?.pending)){const id=idOf(t);if(id)retained.set(id,checked);}pendingSignature="";renderPending();});
  $("revise").addEventListener("click", async () => {
    const goal=$("goal").value.trim();if(!goal){toast("Enter a revised natural-language goal.",true);return;}
    try {await action("revise",{goal,retainIds:retainedIds(),version:state?.version,runRetained:$("run-retained").checked,askModel:$("ask-on-revise").checked},{success:"Goal revision submitted. Review the new version and retained work."});goalDirty=false;retained.clear();pendingSignature="";} catch {}
  });
  for (const name of ["run","step","pause","cancel"]) $(name).addEventListener("click", () => fire(name,{version:state?.version}));
  $("download-frame").addEventListener("click", async () => {
    try {
      if(!displayed || !state || state.running || state.checking || state.inflight || !same(displayed.frameId,state.frameId)) throw Error("Wait for the current verified native view.");
      const expected={frameId:displayed.frameId,version:state.version,freshness:state.frameFreshness};
      const res=await fetch("/api/frame",{headers:headers(),credentials:"same-origin",cache:"no-store"});
      if(!res.ok || !same(res.headers.get("X-FF-Frame-Id"),expected.frameId))throw Error("Native frame changed. Review the latest view before downloading.");
      const bytes=await res.blob(),current=await api("/api/state");
      if(!same(current.frameId,expected.frameId)||!same(current.version,expected.version)||!same(current.frameFreshness,expected.freshness)||current.running||current.checking||current.inflight)throw Error("Native state changed. Download the newly reviewed frame instead.");
      const url=URL.createObjectURL(bytes),a=node("a");a.href=url;a.download=(expected.freshness==="last_verified"?"last-verified-frame-v":"native-frame-v")+expected.version+"-f"+expected.frameId+".png";document.body.append(a);a.click();a.remove();setTimeout(()=>URL.revokeObjectURL(url),3000);
      toast(expected.freshness==="last_verified"?"Last verified actual native PNG downloaded; not a currently reobserved frame.":"Actual current native PNG downloaded, not an edited illustration.");
    }catch(e){toast(safeError(e),true);}
  });
  async function downloadNative() {
    const st=await api("/api/state");
    if(!st.latestExport || !st.latestExport.actualNativeUiSave || st.exportPending)throw Error("No completed verified native Save yet.");
    const response=await fetch("/api/export",{headers:headers(),credentials:"same-origin",cache:"no-store"});
    if(!response.ok)throw Error("Verified native file could not be downloaded. Use Download saved native again; no additional Save will run.");
    const data=await response.blob();
    if(data.size!==Number(st.latestExport.bytes))throw Error("Native download byte length mismatch.");
    const hash=new Uint8Array(await crypto.subtle.digest("SHA-256",await data.arrayBuffer()));
    const hex=Array.from(hash,x=>x.toString(16).padStart(2,"0")).join("");
    if(hex!==st.latestExport.sha256)throw Error("Native download SHA-256 mismatch.");
    const url=URL.createObjectURL(data),a=node("a");
    a.href=url;a.download=String(st.latestExport.file).replace(/[^A-Za-z0-9._-]/g,"_");document.body.append(a);a.click();a.remove();setTimeout(()=>URL.revokeObjectURL(url),3000);
    toast("Verified native file downloaded; SHA-256 matched.");
  }
  $("download-native").addEventListener("click",()=>{void downloadNative().catch(e=>toast(safeError(e),true));});
  $("export").addEventListener("click", async () => {
    try {
      await action("export",{version:state?.version},{quiet:true});
      let until=Date.now()+20000,st=null;
      while(Date.now()<until){
        st=await api("/api/state");
        if(st.latestExport&&!st.exportPending)break;
        if(st.error&&!st.exportPending&&!st.latestExport)throw Error(st.error);
        await new Promise(r=>setTimeout(r,250));
      }
      if(!st || !st.latestExport || st.exportPending)throw Error("Native Save has not resolved. Wait for Verified native Save, then Download saved native; do not repeat the Save.");
      await downloadNative();
    }catch(e){toast(safeError(e),true);}
  });
  $("close").addEventListener("click", () => fire("end_session",{version:state?.version},{success:"Session ended."}));

  function updateControls() {
    const blocked=!connected||!state||closed||actionBusy;
    const hasId=$("target-id").value.trim(),hasLabel=$("target-label").value.trim();
    const hasCaps=Boolean($("capabilities").querySelector("input:checked"));
    $("confirm-target").disabled=blocked||!selection||Boolean(dragging)||!hasId||!hasLabel||!hasCaps||!same(selection?.version,state?.version);
    $("clear-selection").disabled=!selection&&!dragging;
    $("prepare").disabled=blocked||Boolean(state?.checking);
    $("ask-model").disabled=blocked||Boolean(state?.modelPending)||state?.modelMode==="offline"||(Number.isFinite(Number(state?.modelCallCap))&&state?.modelCallCap!==null&&Number(state?.actualModelCalls)>=Number(state?.modelCallCap));
    $("approve").disabled=blocked||proposalId()===null||Boolean(state?.checking)||Boolean(state?.cancelled)||!same(state?.proposal?.version??state?.version,state?.version);
    $("run").disabled=blocked||Boolean(state?.running)||Boolean(state?.cancelled)||!arr(state?.pending).length;
    $("step").disabled=blocked||Boolean(state?.running)||Boolean(state?.checking)||Boolean(state?.cancelled)||!arr(state?.pending).length;
    $("pause").disabled=blocked||!state?.running;
    $("cancel").disabled=blocked||Boolean(state?.cancelled);
    $("revise").disabled=blocked||!$("goal").value.trim();
    $("retain-all").disabled=blocked||!arr(state?.pending).length;
    $("download-frame").disabled=blocked||!displayed||!same(displayed?.frameId,state?.frameId)||Boolean(state?.running)||Boolean(state?.checking)||Boolean(state?.inflight);
    $("export").disabled=blocked||Boolean(state?.running)||Boolean(state?.checking)||Boolean(state?.exportPending)||Boolean(state?.latestExport);
    $("download-native").disabled=blocked||!state?.latestExport||Boolean(state?.exportPending);
    $("close").disabled=blocked;
  }
  window.addEventListener("beforeunload", () => {if(blobURL)URL.revokeObjectURL(blobURL);});
  if(!token){pill($("connection"),"Session token missing","bad");notice($("runtime-message"),"Open the local Visual Studio URL supplied by the runtime. Session authority is required.","error");updateControls();}
  else {void poll();setInterval(()=>{if(!closed)void poll();},300);}
})();
