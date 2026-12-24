(() => {
  const byId = id => document.getElementById(id);
  const put = (id, text) => { byId(id).textContent = text; };
  const data = JSON.parse(byId("path-data").textContent);
  const { current, position, xp, levels, records, topics, target, earned } = data;
  const at = n => levels[n - 1];
  const max = levels.length;
  const fmt = n => n.toLocaleString("en-US");
  const plot = byId("plot");
  const pace = document.querySelector(".plan-form [name=pace]");
  const range = byId("level-range");
  const entry = byId("level");
  const guide = window.fieldGuide;
  let inspected = target;
  let overview = false;
  let low, high;

  document.querySelectorAll(".path-tabs button").forEach(button => {
    button.onclick = () => {
      for (const tab of button.parentElement.children) {
        tab.setAttribute("aria-pressed", tab === button);
        byId(tab.getAttribute("aria-controls")).hidden = tab !== button;
      }
    };
  });

  // XP is the horizontal coordinate. Fractional position comes from the scoring module.
  const x = value => (value - at(low).xp) / (at(high).xp - at(low).xp);
  const y = n => (high - n) / (high - low);
  const point = (value, n) => [1000 * x(value), 200 * y(n)];
  function dot(id, value, n) {
    const node = byId(id);
    node.hidden = n < low || n > high;
    node.style.left = 100 * x(value) + "%";
    node.style.top = 100 * y(n) + "%";
    node.classList.toggle("align-left", x(value) < .25);
    node.classList.toggle("align-right", x(value) > .75);
  }

  function draw() {
    const center = inspected >= current - 2 && inspected <= current + 5 ? current : inspected;
    low = overview ? 1 : Math.max(1, Math.min(center - 2, max - 7));
    high = overview ? max : low + 7;
    const solid = [], dashed = [];
    for (let n = low; n <= high; n++) {
      const pt = point(at(n).xp, n);
      if (n <= position) solid.push(pt);
      if (n >= position) dashed.push(pt);
    }
    const here = Math.min(xp, at(max).xp);
    if (position >= low && position <= high) {
      solid.push(point(here, position));
      dashed.unshift(point(here, position));
    }
    byId("earned").setAttribute("d", solid.length ? "M" + solid.join(" L") : "");
    byId("future").setAttribute("d", dashed.length ? "M" + dashed.join(" L") : "");
    dot("here", here, position);
    dot("target-dot", at(target).xp, target);
    byId("target-dot").hidden ||= target <= current || target > data.possible;
    byId("target-dot").querySelector("b").textContent = "Goal " + target;
    put("low", "L" + low);
    put("high", "L" + high);
    put("min-x", fmt(at(low).xp));
    put("max-x", fmt(at(high).xp));
    put("zoom", overview ? "Nearby" : "Overview");
  }

  const question = byId("question");
  let related = "";
  function showQuestion(id) {
    put("related-title", id && id === related ? "Compare with others · Related question" : "Browse maths questions");
    byId("unmatched").hidden = Boolean(id);
    question.value = id;
    document.querySelectorAll("[data-question]").forEach(section => {
      section.hidden = section.dataset.question !== id;
    });
  }
  byId("browse").onclick = () => {
    question.hidden = !question.hidden;
    showQuestion(question.hidden ? related : related || question.options[0].value);
    put("browse", question.hidden ? "Browse questions" : "Done browsing");
    if (!question.hidden) question.focus();
  };
  question.onchange = () => showQuestion(question.value);
  const returned = new URLSearchParams(location.search).get("result");

  function forecast(n) {
    const { count, short, gap } = at(n);
    const speed = pace.checkValidity() ? pace.valueAsNumber : data.pace;
    const stretch = levels.findLastIndex(item => item.count !== null && item.count <= speed) + 1;
    const gain = records.slice(earned, earned + speed).reduce((sum, item) => sum + item[3], 0);
    byId("stretch").hidden = current === max || !gain;
    byId("stretch").dataset.level = Math.max(stretch, current + 1);
    put("stretch", "Week plan · +" + fmt(gain) + " XP" + (stretch > current ? " → L" + stretch : ""));
    const ratio = fmt(xp) + " / " + fmt(at(n).xp) + " XP";
    put("timing", ratio);
    put("scenario", "");
    if (!gap) return n === max ? "Path complete" : "Reached · 0 XP to go";
    if (short) return fmt(gap) + " XP to go · " + fmt(short) + " XP short after all planned exercises. Broaden the route or add content.";
    const days = Math.ceil(7 * count / speed);
    const timing = days < 14 ? "about " + days + (days === 1 ? " day" : " days")
      : "about " + Math.ceil(count / speed) + " weeks";
    put("timing", ratio + " · Planned pace · " + timing + " at " + speed + "/week");
    if (data.rates) {
      const [slow, fast] = data.rates;
      const spread = slow ? Math.ceil(count / fast) + "–" + Math.ceil(count / slow) + " weeks"
        : "at least " + Math.ceil(count / fast) + " weeks, with no upper bound at zero pace";
      put("scenario", "Observed pace scenario · " + spread);
    } else {
      put("scenario", "Insufficient recent practice for an observed range. Timing uses your plan.");
    }
    return fmt(count) + (count === 1 ? " exercise left" : " exercises left") + " · " + fmt(gap) + " XP to go";
  }

  const earnedXP = [0];
  for (let i = 0; i < earned; i++) earnedXP.push(earnedXP[i] + records[i][3]);

  // Only construct potentially long lists when the learner opens them.
  function workList(id, start, end, title) {
    const details = byId(id);
    details.open = false;
    details.hidden = end <= start;
    details.querySelector("summary").textContent = title;
    const body = details.querySelector("div");
    body.replaceChildren();
    details.ontoggle = () => {
      if (!details.open || body.childElementCount) return;
      const seen = new Set();
      const base = inspected > 1 ? at(inspected-1).xp : 0;
      let balance = earnedXP[start] || 0;
      let previous, line;
      for (const [key, identifier, exerciseId, award] of records.slice(start, end)) {
        if (seen.has(exerciseId)) continue;
        seen.add(exerciseId);
        if (previous !== key) {
          const heading = document.createElement("strong");
          heading.textContent = topics[key].label;
          line = document.createElement("p");
          body.append(heading, line);
          previous = key;
        }
        const item = document.createElement("span");
        item.textContent = identifier + " · +" + award + " XP";
        if (id === "counted") {
          const applied = Math.min(balance + award, at(inspected).xp) - Math.max(balance, base);
          if (applied !== award) item.textContent += " (" + applied + " toward this level)";
          balance += award;
        }
        line.append(item);
      }
    };
  }

  function showChallenge(open) {
    byId("worked").hidden = !open;
    byId("try").setAttribute("aria-expanded", open);
    put("try", open ? "Close challenge" : "Try the challenge");
    if (!open) byId("worked").querySelectorAll("details").forEach(d => d.open = false);
  }
  byId("try").onclick = () => showChallenge(byId("worked").hidden);

  function topicKey(n) {
    const goal = at(n);
    if (goal.short) return null;
    if (n === current + 1) return records[earned]?.[0];
    return goal.stop ? records[goal.stop - 1][0] : null;
  }

  function content(n) {
    const topic = topics[topicKey(n)];
    if (topic?.alternative) {
      const group = records.slice(at(n).first, at(n).stop);
      if (!group.some(([key, name]) => key === topicKey(n) && ["2.7-53", "2.7-54"].includes(name))) {
        return topic.alternative;
      }
    }
    return topic?.lesson;
  }

  function describe(n) {
    const goal = at(n);
    const key = topicKey(n);
    const topic = topics[key];
    const card = content(n);
    const past = n <= current;
    guide?.show(n);
    dot("inspecting", goal.xp, n);
    byId("inspecting").hidden ||= n === target && target <= data.possible || goal.xp === xp;
    put("target-kind", past ? "Recall" : n === target ? "Target" : "Inspecting");
    put("level-title", "Level " + n + " · " + (card?.title || (goal.short ? "More practice needed" : "Starting point")));
    put("forecast", forecast(n));
    byId("pin").value = n;
    byId("pin").hidden = past;
    const stop = Math.min(goal.stop, earned);
    workList("counted", goal.first, stop, "Already counted · " + Math.max(0, stop - goal.first));
    const pending = past ? 0 : goal.count ?? records.length - earned;
    workList("pending", earned, earned + pending, "Next " + fmt(pending) + (pending === 1 ? " exercise" : " exercises"));
    byId("lesson").hidden = byId("try").hidden = byId("edit-lesson").hidden = !card;
    showChallenge(false);
    put("evidence", "Self-reported practice. Help and correctness were not recorded.");
    if (card) {
      put("objective-label", past ? "Recall · " + topic.label : n === current+1 ? "What changed" : "Ahead · " + topic.label);
      put("objective", card.contrast);
      put("use-title", card.label || (past ? "Can you explain this without notes?" : "Try this"));
      put("challenge", card.challenge);
      put("use", card.use);
      put("hint", card.hint);
      put("answer", card.worked);
      put("error", card.error);
      byId("math-check").hidden = !card.reasoning;
      put("reasoning", card.reasoning || "");
      put("evidence", topic.label + " · " + topic.practiced + " chapter solves. Help and correctness were not recorded. " +
        "Skill · " + card.skill + ". Builds on " + card.prerequisite + ".");
      byId("edit-lesson").href = byId("path-data").dataset.editor.replace("KEY", encodeURIComponent(key));
    }
    related = card?.benchmark || "";
    question.hidden = true;
    put("browse", "Browse questions");
    showQuestion(related);
  }

  function preview(n) {
    const goal = at(n);
    const lesson = content(n);
    put("level-preview", "L" + n + " · " + fmt(goal.xp) + " XP · " + fmt(goal.gap) + " XP to go · " +
      (lesson?.title || (goal.short ? "Beyond this route" : "Starting point")));
    guide?.preview(n);
    byId("level-preview").hidden = false;
  }

  function inspect(n) {
    if (!Number.isInteger(n) || n < 1 || n > max) return;
    byId("level-preview").hidden = true;
    inspected = n;
    entry.value = range.value = n;
    draw();
    describe(n);
  }

  function nearest(event) {
    const rect = plot.getBoundingClientRect();
    const value = at(low).xp + (event.clientX - rect.left) / rect.width * (at(high).xp - at(low).xp);
    let left = low, right = high;
    while (left < right) {
      const mid = Math.floor((left + right) / 2);
      if (value > (at(mid).xp + at(mid+1).xp) / 2) left = mid + 1;
      else right = mid;
    }
    return left;
  }

  plot.onpointermove = e => { if (e.pointerType === "mouse") preview(nearest(e)); };
  plot.onpointerleave = () => { byId("level-preview").hidden = true; };
  for (const control of [range, entry]) {
    control.onfocus = () => preview(inspected);
    control.onblur = () => { byId("level-preview").hidden = true; };
  }
  plot.onclick = e => inspect(nearest(e));
  range.oninput = () => inspect(range.valueAsNumber);
  entry.oninput = () => inspect(entry.valueAsNumber);
  entry.onchange = () => inspect(inspected);
  byId("current").onclick = () => { overview = false; inspect(current); };
  byId("zoom").onclick = () => { overview = !overview; inspect(inspected); };
  for (const button of document.querySelectorAll(".goals [data-level], #stretch")) {
    button.onclick = () => inspect(Number(button.dataset.level));
  }
  function drawTimeline() {
    const { points, scenario } = data.timeline;
    const speed = pace.checkValidity() ? pace.valueAsNumber : data.pace;
    const today = Date.parse(data.today);
    const day = 86400000;
    const start = points.length ? Date.parse(points[0][0]) : today;
    const end = today + 84 * day;
    const future = Array.from({length: 12}, (_, i) => scenario[Math.min((i+1)*speed, scenario.length-1)]);
    const peak = points.reduce((v, point) => Math.max(v, point[1]), Math.max(2, future.at(-1)));
    const row = n => 150 * (peak - n) / (peak - 1);
    const col = date => 1000 * (date - start) / (end - start);
    let history = "M0 " + row(points.length ? points[0][1] : position);
    for (const [date, n] of points) history += " H" + col(Date.parse(date)) + " V" + row(n);
    byId("recorded").setAttribute("d", history + " H" + col(today));
    byId("today-mark").setAttribute("d", "M" + col(today) + " 0 V150");
    let path = "M" + col(today) + " " + row(position);
    future.forEach((n, i) => { path += " H" + col(today + (i+1)*7*day) + " V" + row(n); });
    byId("planned").setAttribute("d", path);
    put("time-summary", "Level " + current + " today · projected level " + Math.floor(future.at(-1)) +
      " after 12 weeks at " + speed + "/week, limited to the selected route.");
    const axis = byId("time-axis");
    axis.replaceChildren();
    for (const text of [points.length ? points[0][0] + " · L" + Math.floor(points[0][1]) : "No dated activity",
                       "Today · L" + current, "12 weeks · L" + Math.floor(future.at(-1))]) {
      const span = document.createElement("span");
      span.textContent = text;
      axis.append(span);
    }
  }
  drawTimeline();
  pace.oninput = () => { put("forecast", forecast(inspected)); drawTimeline(); };
  byId("scope").onchange = () => { byId("mix").hidden = byId("scope").value !== "mixed"; };
  byId("scope").onchange();
  guide?.connect(inspect);
  inspect(target);
  if (Array.from(question.options).some(option => option.value === returned)) {
    showQuestion(returned);
    question.hidden = false;
    put("browse", "Done browsing");
    document.querySelector("[data-question='" + returned + "'] .result-entry").open = true;
  }
})();
