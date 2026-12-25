"""Run with BROWSER_TESTS=1 and local Chromium. All writes use a disposable database."""
import os
import shutil
import subprocess
from threading import Thread

import pytest
from werkzeug.serving import make_server

from exercise_tracker import db
from exercise_tracker.levels import discovery, schema
from exercise_tracker.models import Exercise
from test_levels import file_app, post, stewart


CHECKS = rb"""
<script>
window.addEventListener("load", async () => {
  const q = selector => document.querySelector(selector);
  const check = (condition, msg) => { if (!condition) throw Error(msg); };
  const state = location.search.slice(1);
  const [earned, xp, current, next] = {
    fresh: [1, 0, "Jellyfish", "Sea star"],
    existing: [8, 300, "Hermit crab", "Mantis shrimp"],
    crossed: [9, 310, "Mantis shrimp", "Octopus"],
    maximum: [1000, 99900, "Alien", null]
  }[state];
  const field = q("#field-note");
  const input = q("#level");
  const slider = q("#level-range");
  async function portrait(name) {
    for (let i=0; i<120; i++) {
      if (field.querySelector("strong")?.textContent === name && field.querySelector("img").naturalWidth) return;
      await new Promise(done => setTimeout(done, 20));
    }
    throw Error("Missing " + name);
  }
  function inspect(n) {
    slider.value = n;
    slider.dispatchEvent(new Event("input"));
    check(+input.value === n, "slider");
  }
  function clean() {
    const text = q("#learning-path").textContent;
    check(!/browse (maths? )?questions|compare with|benchmark|peer average|your pace|route |week plan|solves per week|scenario|how this works|effort estimate|next [0-9]+ exercises?|continue with|lesson|try this|what changed|challenge/i.test(text), "retired content");
    check(!q("#actions, #pending, #worked, #objective, #planned, #forecast, #scope, #stretch"), "old controls");
    check(q(".path").scrollWidth <= q(".path").clientWidth + 1, "panel overflow");
    check(document.documentElement.scrollWidth <= innerWidth, "page overflow");
  }
  try {
    if (innerWidth < 500) q(".theme-toggle").click();
    check(document.documentElement.dataset.theme === (innerWidth < 500 ? "light" : "dark"), "theme");
    const data = JSON.parse(q("#path-data").textContent);
    check(data.current === earned && data.xp === xp, "balance");
    const cards = q(".guide-strip");
    const count = q("#open-guide").textContent;
    check(cards.querySelector("strong").textContent === current, "earned");
    check(cards.querySelectorAll(".specimen").length === (next ? 2 : 1), "card count");
    if (next) check(cards.lastElementChild.querySelector("strong").textContent === next, "next");
    else check(!document.body.innerText.includes("Level 1,001") && !q("[data-inspect='1001']"), "cap");
    const marker = q("#here");
    const low = +q("#low").textContent.slice(1);
    const high = +q("#high").textContent.slice(1);
    const expected = 100 * (xp-data.levels[low-1].xp)/(data.levels[high-1].xp-data.levels[low-1].xp);
    check(!marker.hidden && Math.abs(parseFloat(marker.style.left)-expected)<.001, "marker");
    const original = marker.style.left;
    if (next) {
      const goal = q("#target-dot");
      check(marker.querySelector("b").getBoundingClientRect().top >= goal.getBoundingClientRect().bottom, "current label");
      check(goal.querySelector("b").getBoundingClientRect().bottom <= marker.getBoundingClientRect().top, "goal label");
    }
    if (state === "existing") {
      check(q("progress").value > .888 && q("progress").value < .889, "bar");
      check(q("#threshold").textContent.includes("305 XP") && q(".path-head.muted").textContent.includes("5 XP to level 9"), "remaining");
      q("#counted").open = true;
      q("#counted").ontoggle();
      check(q("#counted").textContent.includes("2.7-1") && !q("#counted").textContent.includes("2.7-2"), "actual work");
      q("#counted").open = false;
    }
    clean();
    input.focus();
    check(!q("#level-preview").hidden, "focus preview");
    input.blur();
    q("#zoom").click();
    check(q("#low").textContent === "L1" && q("#high").textContent === "L1000", "overview");
    const plot = q("#plot"), box = plot.getBoundingClientRect();
    const before = input.value;
    plot.dispatchEvent(new PointerEvent("pointermove", {pointerType:"mouse",clientX:box.left}));
    check(input.value === before && q("#level-preview").textContent.includes("0 XP"), "hover");
    plot.dispatchEvent(new PointerEvent("click", {pointerType:"touch",clientX:box.left}));
    await portrait("Jellyfish");
    check(field.textContent.includes("Earned") && q("#pin").hidden, "earned detail");
    field.querySelector("details").open = true;
    check(field.textContent.includes("GBIF"), "notes");
    clean();
    inspect(1000);
    await portrait("Alien");
    check(field.textContent.includes("Fiction") && q("#threshold").textContent.includes("99,900"), "final");
    check(field.textContent.includes(next ? "Locked" : "Earned"), "lock");
    clean();
    q("#current").click();
    await portrait(current);
    check(+input.value === earned && !marker.hidden && marker.style.left === original, "current");
    check(count === q("#open-guide").textContent && cards.querySelector("strong").textContent === current, "unchanged");
    q(".path-history").open = true;
    if (state === "existing" || state === "crossed") check(q("#recorded").getAttribute("d"), "history");
    clean();
    q(".path-history").open = false;
    q("[aria-controls=exercise-counts]").click();
    check(!q("#exercise-counts").hidden, "counts");
    q("[aria-controls=learning-path]").click();
    if (next) {
      cards.lastElementChild.click();
      await portrait(next);
      check(field.textContent.includes("Locked") && !q("#pin").hidden, "locked");
    }
    check(!performance.getEntriesByType("resource").some(r => {
      const url = new URL(r.name);
      return url.origin !== location.origin || !(url.pathname.startsWith("/static/") ||
        /^\/statistics\/creatures\/[0-9]+$/.test(url.pathname) || url.pathname === "/favicon.ico");
    }), "unexpected request");
    clean();
    document.activeElement.blur();
    scrollTo(0,0);
    document.title="PATH_OK";
  } catch(error) { document.title=String(error); }
});
</script>"""


@pytest.mark.skipif(not os.getenv("BROWSER_TESTS") or not shutil.which("chromium"), reason="opt-in Chromium")
def test_browser_path(tmp_path):
    app = file_app(tmp_path)
    with app.app_context():
        db.create_all()

    @app.after_request
    def exercise_controls(response):
        if response.mimetype == "text/html":
            response.set_data(response.get_data() + CHECKS)
        return response

    server = make_server("127.0.0.1", 0, app, threaded=True)
    thread = Thread(target=server.serve_forever, daemon=True)
    thread.start()
    try:
        for scene, expected in (("fresh", 1), ("existing", 8), ("crossed", 9), ("maximum", 1000)):
            if scene == "existing":
                with app.app_context():
                    stewart()
                    db.session.execute(schema.settings.update().values(pace=39, scope="removed", benchmark={"old": True}))
                    db.session.commit()
                post(app.test_client(), 30)
            if scene == "crossed":
                post(app.test_client(), 31)
            if scene == "maximum":
                with app.app_context():
                    db.session.execute(Exercise.__table__.insert(), [
                        dict(chapter_id=1, identifier=f"cap-{n}", solved=True) for n in range(9990-31)])
                    db.session.commit()
            for width, height in ((1280, 900), (360, 1480)):
                out = os.environ.get("BROWSER_OUTPUT", str(tmp_path))
                name = f"{scene}-{width}"
                result = subprocess.run([
                    "chromium", "--headless", "--disable-gpu", "--no-sandbox", "--disable-background-networking",
                    "--host-resolver-rules=MAP * ~NOTFOUND, EXCLUDE 127.0.0.1",
                    f"--user-data-dir={tmp_path}/{name}", f"--window-size={width},{height}",
                    "--virtual-time-budget=4500", "--dump-dom", f"--screenshot={out}/{name}.png",
                    f"http://127.0.0.1:{server.server_port}/statistics?{scene}",
                ], capture_output=True, timeout=60)
                assert b"<title>PATH_OK</title>" in result.stdout, (name, result.stdout[:380], result.stderr[-250:])
            with app.app_context():
                assert discovery.highest() == expected
                assert db.session.scalar(db.select(schema.settings.c.goal)) is None
                discovery.verify(db.session.connection())
    finally:
        server.shutdown()
        thread.join()
