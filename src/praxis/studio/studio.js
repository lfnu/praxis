"use strict";
(() => {
  const $ = id => document.getElementById(id);
  const put = (id, text) => { $(id).textContent = text; };
  const node = (tag, text) => {
    const item = document.createElement(tag);
    item.textContent = text;
    return item;
  };
  const token = location.hash.slice(1);
  if (token) history.replaceState(null, "", location.pathname);
  let report, current, shown, busy = false, changed = false;
  const drafts = new Map();
  const card = id => report.concepts.find(c => c.id === id);
  const status = {discover:"Make a prediction", compare:"Compare results", retry:"Try without help",
    transfer:"Try another context", explore:"Check your model", extend:"Create a brief"};
  const support = {solo:"Reported solo", assisted:"Help reported", ai:"AI reported"};
  const title = id => card(id).title;
  const describe = f => f.label + " " + f.value + " " + f.unit;
  const details = trial => trial.factors.map(describe).join(" · ");

  // Only the stand-alone build supplies a WebAssembly adapter.
  async function request(payload, extra = {}) {
    const body = JSON.stringify(payload);
    if (new TextEncoder().encode(body).length > 524288) throw Error("The notebook is too large.");
    let data;
    if (window.praxisLocal) {
      data = await window.praxisLocal(body);
    } else {
      const r = await fetch("/study", {method:"POST", body,
        headers:{"Content-Type":"application/json", Authorization:"Bearer " + token, ...extra}});
      if (r.status === 403) throw Error("Use the private link from the Studio terminal.");
      if (!r.ok && r.status !== 400) throw Error("Check the local Studio connection.");
      data = await r.json();
    }
    if (data.error) throw Error(data.error);
    return data;
  }

  async function run(fn) {
    if (busy) return;
    busy = true;
    document.querySelector("main").inert = true;
    $("drawer").inert = true;
    put("notice", "");
    try { await fn(); }
    catch (e) {
      if ($("drawer").open) $("drawer").close();
      put("notice", e.message);
      $("notice").scrollIntoView({block:"nearest"});
    } finally {
      busy = false;
      document.querySelector("main").inert = false;
      $("drawer").inert = false;
    }
  }

  async function apply(kind, fields, headers) {
    const action = {kind, at:report.book.revision, concept:current, ...fields};
    report = await request({book:report.book, action}, headers);
    changed = true;
    path();
  }

  function path() {
    const goal = $("goal");
    goal.replaceChildren();
    $("path").replaceChildren();
    report.concepts.forEach((c, i) => {
      goal.add(new Option(c.title, c.id));
      const b = node("button","");
      const label = node("span",c.title);
      label.append(node("small",status[c.inference.state] + (c.id === report.next ? " · Next" : "")));
      b.append(node("b",String(i+1)),label);
      b.setAttribute("aria-current",String(current === c.id));
      b.title = c.requires.length ? "Builds on " + c.requires.map(title).join(", ") : "Starting concept";
      b.onclick = () => select(c.id);
      $("path").append(b);
    });
    goal.value = report.goal;
    goal.disabled = report.full;
    if (report.full) { $("hint").disabled = true; $("predict").querySelector("button[type=submit]").disabled = true; $("reflection").hidden = true; $("ai").hidden = true; }
    put("rev","Revision " + report.book.revision);
    put("count",report.observations.length);
    const c = card(current);
    const reason = c.inference;
    put("agent",reason.role);
    put("reason",reason.reason + (reason.basis.length ? " Based on " + reason.basis.map(i => "#" + i).join(" and ") + "." : ""));
    put("jump","Suggested · " + title(report.next) + " →");
    put("status",report.full ? "Notebook full · save a copy" : changed ? "Unsaved local draft" : "Local draft");
    put("prompt","/learn " + reason.step + " " + c.question + " " + details(shown?.trial || c.trial));
    $("continue").textContent = "Next · " + title(report.next) + " →";
    $("jump").hidden = !shown && report.next === current;
    $("again").hidden = report.next === current;
  }

  function select(id) {
    if (current && !shown) drafts.set(current, [$("estimate").value,$("note").value,$("support").value]);
    if (shown && $("response").value && !confirm("Leave this unsaved reflection?")) return;
    current = id;
    shown = null;
    $("response").value = "";
    const c = card(id);
    $("predict").hidden = false;
    $("result").hidden = true;
    $("predict").reset();
    [$("estimate").value,$("note").value,$("support").value] = drafts.get(id) || ["","",""];
    scene(c.trial);
    put("unit",c.trial.unit);
    put("suggestion","");
    help();
    path();
  }

  function scene(trial) {
    const c = card(current);
    put("number","Case " + String(trial.case).padStart(2,"0"));
    put("room",trial.site);
    put("field",c.field + "  /  " + c.title);
    put("question",c.question);
    $("factors").replaceChildren(...trial.factors.map(f => {
      const block = node("div",f.label);
      block.className = "factor";
      block.append(node("strong",f.value + " " + f.unit));
      return block;
    }));
  }

  function help() {
    const c = card(current);
    $("help").hidden = !c.hintUsed;
    $("hint").hidden = c.hintUsed;
    $("hint").disabled = report.full;
    $("predict").querySelector("button[type=submit]").disabled = report.full;
    $("support").options[1].disabled = c.hintUsed;
    if (c.hintUsed && $("support").value !== "ai") $("support").value = "assisted";
    put("hintText",c.hint);
    $("ai").hidden = !report.mentor || report.full;
    put("recipient","Send only this exercise, its rule and practice state to " + report.mentor +
      " on this computer. Verify the server’s data policy. Suggestions can be wrong.");
  }

  function result(obs) {
    shown = obs;
    current = obs.concept;
    const event = report.book.events[obs.id-1];
    const c = card(current);
    scene(obs.trial);
    $("predict").hidden = true;
    $("result").hidden = false;
    put("verdict",obs.matched ? "Your number matches the model." : "The model gives a different result.");
    put("outcome","You predicted " + event.estimate + " " + obs.trial.unit + ". The simulation gives " +
      obs.expected + " " + obs.trial.unit + ". " + (obs.supported ? "Support recorded." : "No help reported.") +
      " Your reasoning is open for review." + (obs.probe ? " Check this possibility. " + obs.probe : ""));
    const {points,label,unit} = obs.experiment;
    const peak = Math.max(1,...points.map(p => p[1]));
    $("plot").replaceChildren(...points.map(([,y]) => {
      const bar = node("div","");
      bar.style.height = y/peak*100 + "%";
      return bar;
    }));
    const slider = $("slider");
    slider.value = 2;
    slider.setAttribute("aria-label",label);
    slider.oninput = () => {
      const [x,y] = points[slider.value];
      const reading = label + " " + x + " " + unit + " → " + y + " " + obs.trial.unit;
      put("reading",reading);
      slider.setAttribute("aria-valuetext",reading);
      Array.from($("plot").children).forEach((bar,i) => bar.classList.toggle("chosen",i === Number(slider.value)));
    };
    slider.oninput();
    put("model",c.model + "  ·  " + obs.source);
    put("brief",c.project);
    $("reflection").querySelector("button").textContent = "Save reflection";
    $("response").value = "";
    $("reflection").hidden = obs.disputed || report.full;
    path();
  }

  function records() {
    const root = $("records");
    root.replaceChildren();
    if (!report.book.events.length) root.append(node("p","Test a prediction to begin your notebook."));
    report.book.events.forEach((e,i) => {
      const row = node("section","");
      row.append(node("strong","#" + (i+1) + " · " + title(e.concept)));
      if (e.kind === "attempt") {
        const obs = report.observations.find(o => o.id === i+1);
        row.append(node("p",obs.trial.site + " · " + details(obs.trial)),
          node("p","Prediction " + e.estimate + " · Model " + obs.expected + " " + obs.trial.unit +
            " · " + support[e.support] + (obs.hint ? " · Hint opened" : "")),
          node("p",e.note),node("p",obs.source + (obs.disputed ? " · Disputed and excluded" : "")));
        const open = node("button","Inspect");
        open.onclick = () => {
          if ($("response").value && !confirm("Leave this unsaved reflection?")) return;
          if (!shown) drafts.set(current,[$("estimate").value,$("note").value,$("support").value]);
          $("drawer").close();
          result(obs);
          $("verdict").focus();
        };
        row.append(open);
        if (!obs.disputed && !report.full) {
          const challenge = node("button","Challenge");
          challenge.onclick = () => {
            const note = prompt("What needs correcting? The original stays visible.");
            if (note?.trim()) run(async () => {
              await apply("challenge",{target:i+1,concept:e.concept,note:note.trim()});
              if (shown?.id === i+1) $("reflection").hidden = true;
              records();
            });
          };
          row.append(challenge);
        }
      } else {
        const label = {consult:"AI coaching requested · " + e.role + " · case " + e.case, hint:"Hint opened for case " + e.case,goal:"Goal selected",reflect:"Reflection",challenge:"Challenge"};
        row.append(node("p",label[e.kind] + (e.target ? " on #" + e.target + " · " + e.note : "")));
      }
      root.prepend(row);
    });
  }

  $("goal").onchange = () => run(async () => {
    const concept = $("goal").value;
    $("goal").value = report.goal;
    await apply("goal",{concept});
    select(report.next);
  });
  $("hint").onclick = () => run(async () => {
    await apply("hint",{case:card(current).trial.case});
    help();
    $("help").scrollIntoView({block:"nearest"});
  });
  $("ask").onclick = () => run(async () => {
    put("suggestion","Thinking…");
    $("support").value = "ai";
    await apply("consult",{case:card(current).trial.case,role:$("role").value},{"X-Mentor":"ask"});
    const data = report;
    help();
    put("suggestion",data.suggestion ? "AI suggestion · " + data.suggestion : "Mentor unavailable. Use the course hint above.");
  });
  $("predict").onsubmit = event => {
    event.preventDefault();
    run(async () => {
      await apply("attempt",{case:card(current).trial.case,estimate:Number($("estimate").value),
        support:$("support").value,note:$("note").value.trim()});
      drafts.delete(current);
      result(report.observations.at(-1));
      requestAnimationFrame(() => $("verdict").focus());
    });
  };
  $("reflection").onsubmit = event => {
    event.preventDefault();
    run(async () => {
      await apply("reflect",{target:shown.id,note:$("response").value.trim()});
      $("response").value = "";
      $("reflection").hidden = true;
      put("outcome",$("outcome").textContent + " Reflection saved to Evidence.");
      $("continue").focus();
    });
  };
  function advance(id) { select(id); $("question").focus(); $("question").scrollIntoView({block:"center"}); }
  $("continue").onclick = $("jump").onclick = () => advance(report.next);
  $("again").onclick = () => advance(current);
  $("history").onclick = () => {
    if (!report || busy) return;
    records();
    $("drawer").showModal();
  };
  $("close").onclick = () => $("drawer").close();
  $("save").onclick = () => {
    if (!report || busy) return;
    const a = document.createElement("a");
    a.href = URL.createObjectURL(new Blob([JSON.stringify(report.book)], {type:"application/json"}));
    a.download = "praxis-solar-r" + report.book.revision + ".json";
    a.click();
    setTimeout(() => URL.revokeObjectURL(a.href),1500);
    changed = false;
    path();
    put("notice","Download requested. Check the file before closing. Only recorded events are included.");
  };
  $("load").onclick = () => { if (!busy) $("file").click(); };
  $("file").onchange = () => run(async () => {
    const file = $("file").files[0];
    $("file").value = "";
    if (!file) return;
    if (file.size > 524288) throw Error("Choose a notebook of 512 KiB or less.");
    if (report && !confirm("Open this draft instead? Save your current work first.")) return;
    let book;
    try { book = JSON.parse(await file.text()); } catch { throw Error("Choose a Praxis notebook in JSON format."); }
    const restored = await request({book});
    start(restored);
  });
  function start(data) {
    drafts.clear();
    changed = false;
    current = shown = null;
    report = data;
    document.querySelector("main").hidden = false;
    select(report.next);
  }
  window.addEventListener("beforeunload",event => {
    if (changed || [...drafts.values()].some(([v,n]) => v || n) || $("response").value || (!shown && ($("note").value || $("estimate").value))) {
      event.preventDefault();
      event.returnValue = true;
    }
  });
  run(async () => start(await request({})));
})();
