// Refresh when returning from work in another tab or a cached history entry.
window.addEventListener("pageshow", (event) => {
  if (event.persisted) location.reload();
});
let editingPlan = false;
document.querySelectorAll(".path form").forEach(form => {
  form.addEventListener("input", () => { editingPlan = true; });
});
document.addEventListener("visibilitychange", () => {
  if (!editingPlan && document.visibilityState === "visible") location.reload();
});

const data = document.getElementById("curve-data");
if (data) {
  const points = JSON.parse(data.textContent);
  const panel = document.querySelector(".learning-curve");
  const slider = panel.querySelector("input");
  const marker = panel.querySelector(".curve-marker");
  const buttons = panel.querySelectorAll("[data-metric]");
  const last = points.length - 1;
  const x = (i) => last ? i / last : 1;
  const label = (i, year = true) => new Date(points[i].date + "T12:00:00")
    .toLocaleDateString("en-GB", { day: "numeric", month: "short", year: year ? "numeric" : undefined });
  const count = (n) => n.toLocaleString("en-US");
  let heights = [];

  function inspect(i) {
    const { solved, total } = points[i];
    const percent = (100 * solved / total).toFixed(2) + "%";
    const remaining = count(total - solved);
    panel.querySelector("time").textContent = label(i);
    panel.querySelector('[data-value="solved"]').textContent = count(solved);
    panel.querySelector('[data-value="remaining"]').textContent = remaining;
    panel.querySelector('[data-value="percent"]').textContent = percent;
    slider.value = i;
    slider.setAttribute("aria-valuetext", `${label(i)}, ${solved} solved, ${remaining} remaining, ${percent} complete`);
    marker.style.left = x(i) * 100 + "%";
    marker.style.setProperty("--point", heights[i] / 2 + "%");
  }

  function draw(metric) {
    buttons.forEach(button => button.setAttribute("aria-pressed", button.dataset.metric === metric));
    const values = points.map(({ total, solved }) => {
      if (metric === "percent") return solved * 100 / total;
      return metric === "remaining" ? total - solved : solved;
    });
    const peak = Math.max(...values);
    const percent = metric === "percent";
    const unit = percent ? 0.01 : 1;
    const step = Math.max(unit, Math.ceil(peak / (4 * unit)) * unit);
    const ticks = panel.querySelector(".curve-ticks");
    ticks.replaceChildren();
    for (let i = 4; i >= 0; i--) {
      const tick = document.createElement("span");
      tick.textContent = count(step * i) + (percent ? "%" : "");
      ticks.append(tick);
    }
    heights = values.map(value => 200 - 200 * value / (4 * step));
    let path = `M0 ${heights[0]}`;
    for (let i = 1; i <= last; i++) path += ` H${1000 * x(i)} V${heights[i]}`;
    if (!last) path += " H1000";
    panel.querySelector(".curve-line").setAttribute("d", path);
    panel.querySelector(".curve-fill").setAttribute("d", path + " V200 H0 Z");
    inspect(slider.valueAsNumber);
  }

  const dates = panel.querySelector(".curve-dates");
  const intervals = Math.min(4, last);
  for (let i = 0; i <= intervals; i++) {
    const tick = document.createElement("span");
    tick.textContent = label(intervals ? Math.round(i * last / intervals) : 0, false);
    dates.append(tick);
  }
  buttons.forEach(button => button.addEventListener("click", () => draw(button.dataset.metric)));
  slider.addEventListener("input", () => inspect(slider.valueAsNumber));
  slider.addEventListener("pointermove", (event) => {
    if (event.pointerType === "mouse") inspect(Math.round(last * event.offsetX / slider.clientWidth));
  });
  slider.addEventListener("pointerleave", (event) => {
    if (event.pointerType === "mouse") inspect(last);
  });
  draw("solved");
}
