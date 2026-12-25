(() => {
  const byId = id => document.getElementById(id);
  const put = (id, text) => { byId(id).textContent = text; };
  const data = JSON.parse(byId("path-data").textContent);
  const { current, position, xp, levels, records, labels, target } = data;
  const at = n => levels[n - 1];
  const max = levels.length;
  const fmt = n => n.toLocaleString("en-US");
  const plot = byId("plot");
  const range = byId("level-range");
  const entry = byId("level");
  const guide = window.fieldGuide;
  let inspected = target;
  let overview = target > current + 5;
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
    byId("target-dot").hidden ||= target <= current;
    byId("target-dot").querySelector("b").textContent = "Goal " + target;
    put("low", "L" + low);
    put("high", "L" + high);
    put("min-x", fmt(at(low).xp));
    put("max-x", fmt(at(high).xp));
    put("zoom", overview ? "Nearby" : "Overview");
  }

  // Assign only the portion of each actual credit that falls inside this interval.
  const cumulative = [0];
  for (const record of records) cumulative.push(cumulative.at(-1) + record[3]);
  const counted = byId("counted");
  const body = counted.querySelector("div");
  counted.ontoggle = () => {
    if (!counted.open || body.childElementCount) return;
    const {first, stop, xp: end} = at(inspected);
    const base = inspected === 1 ? 0 : at(inspected - 1).xp;
    let previous, line;
    for (let i = first; i < stop; i++) {
      const [key, identifier, , award] = records[i];
      if (previous !== key) {
        const heading = document.createElement("strong");
        heading.textContent = labels[key];
        line = document.createElement("p");
        body.append(heading, line);
        previous = key;
      }
      const applied = Math.min(cumulative[i+1], end) - Math.max(cumulative[i], base);
      const item = document.createElement("span");
      item.textContent = identifier + " · +" + award + " XP";
      if (applied !== award) item.textContent += " (" + applied + " toward this level)";
      line.append(item);
    }
  };

  function threshold(n) {
    const goal = at(n);
    return fmt(goal.xp) + " XP · " + (goal.gap ? fmt(goal.gap) + " XP to go" : "Reached");
  }

  function describe(n) {
    const goal = at(n);
    dot("inspecting", goal.xp, n);
    byId("inspecting").hidden ||= n === target || goal.xp === xp;
    put("level-title", "Level " + fmt(n));
    put("threshold", n === current + 1 ? fmt(goal.xp) + " XP" : threshold(n));
    byId("pin").value = n;
    byId("pin").hidden = n <= current;
    counted.open = false;
    counted.hidden = goal.stop <= goal.first;
    counted.querySelector("summary").textContent = "Already counted · " + (goal.stop-goal.first);
    body.replaceChildren();
    guide.show(n);
  }

  function preview(n) {
    put("level-preview", "L" + fmt(n) + " · " + threshold(n));
    guide.preview(n);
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
  for (const button of document.querySelectorAll(".goals [data-level]")) {
    button.onclick = () => inspect(Number(button.dataset.level));
  }

  function drawTimeline() {
    const { points } = data.timeline;
    if (!points.length) return;
    const start = Date.parse(points[0][0]);
    const last = points.at(-1);
    const endDate = last[0] > data.today ? last[0] : data.today;
    const end = Date.parse(endDate);
    const column = date => 1000 * (Date.parse(date) - start) / Math.max(1, end - start);
    const peak = points.reduce((v, point) => Math.max(v, point[1]), 2);
    const row = n => 148 - 146 * (n - 1) / (peak - 1);
    let path = "M0 " + row(points[0][1]);
    for (const [date, n] of points) path += " H" + column(date) + " V" + row(n);
    byId("recorded").setAttribute("d", path + " H1000");
    const ticks = start === end ? [last] : [points[0], [endDate, last[1], last[2]]];
    for (const [date, n, amount] of ticks) {
      const span = document.createElement("span");
      span.textContent = date + " · L" + Math.floor(n) + " · " + fmt(amount) + " XP";
      byId("time-axis").append(span);
    }
  }
  drawTimeline();
  guide.connect(inspect);
  inspect(target);
})();
