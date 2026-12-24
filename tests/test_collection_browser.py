"""Visual smoke tests against an isolated planner, without public network access."""
import os
import shutil
import subprocess
from threading import Thread

import pytest
from flask import request
from werkzeug.serving import make_server

from exercise_tracker import db
from test_learning_checks import stewart
from test_levels import file_app

CHECKS = b"""
<script>
window.addEventListener("load", async () => {
  const q = s => document.querySelector(s);
  const check = (ok, msg) => { if (!ok) throw Error(msg); };
  const scene = new URLSearchParams(location.search).get("scene");
  const settle = async test => {
    for(let i=0; i<100; i++) {
      if (test()) return;
      await new Promise(done => setTimeout(done,25));
    }
    throw Error("Timeout " + scene);
  };
  try {
    if (q("#award")) {
      check(q("#award").textContent.includes("Mantis shrimp"), "unlock");
      check(q(".practice-update").textContent.includes("5 / 46 XP"), "surplus");
      check(q(".practice-update a").textContent.includes("2.7-3"), "continue");
      check(q("#dismiss-award") && q("#award img").naturalWidth, "portrait");
      document.title="GUIDE_OK";
      return;
    }
    check(matchMedia("(prefers-reduced-motion: reduce)").matches, "motion");
    check(!performance.getEntriesByType("resource").some(r => r.name.endsWith("/statistics/creatures")), "eager");
    check(q("#gallery").childElementCount === 0 && document.images.length <= 4, "bounded");
    check(q(".guide-strip").textContent.includes("Hermit crab"), "current");
    check(q("#field-note").textContent.includes("Mantis shrimp"), "next");
    check(q("#actions a").pathname === "/exercises/30", "continue");
    check(q("#actions a").getBoundingClientRect().width > 0, "visible");
    if (scene === "gallery") {
      q(".theme-toggle").click();
      q("#open-guide").click();
      await settle(() => q("#gallery button"));
      check(document.querySelectorAll("#gallery button").length === 20, "page");
      const filter = (id, value) => {
        q(id).value=value;
        q(id).dispatchEvent(new Event("input"));
      };
      filter("#discovered", "earned");
      check(document.querySelectorAll("#gallery button").length === 8, "earned");
      filter("#discovered", "future");
      filter("#find-creature", "1,000");
      check(q("#gallery button").textContent.includes("Alien"), "final");
      filter("#find-creature", "glasswing");
      check(q("#gallery button").textContent.includes("Fiction"), "fiction");
      q("#gallery button").click();
      await settle(() => q("#field-note").textContent.includes("Glasswing"));
      check(q("#level").value === "901", "selected");
      q("#current").click();
      q("#open-guide").click();
    } else if (scene === "901" || scene === "1000") {
      if (scene === "901") {
        q("#level").focus();
        check(q("#level-preview").textContent.includes("Mantis shrimp"), "focus");
        q("#level").value="901";
        q("#level").dispatchEvent(new Event("input"));
      } else {
        q("[data-inspect='1000']").click();
      }
      await settle(() => q("#field-note").textContent.includes("Fiction"));
      check(q("#field-note").textContent.includes("Locked"), "locked");
      check(q(".guide-strip").textContent.includes("Hermit crab"), "stable");
      q("#field-note details").open=true;
      document.activeElement.blur();
      scrollTo(0,0);
    } else if (scene === "missing") {
      const img = q("#field-note img");
      img.src = "/missing.webp";
      await settle(() => img.hidden);
      check(q("#field-note").textContent.includes("unavailable") && q("#actions a"), "fallback");
    }
    check(!performance.getEntriesByType("resource").some(r => !r.name.startsWith(location.origin)), "external");
    check(document.documentElement.scrollWidth <= innerWidth, "overflow");
    document.title="GUIDE_OK";
  } catch(error) { document.title=String(error); }
});
</script>"""


@pytest.mark.skipif(not os.getenv("BROWSER_TESTS") or not shutil.which("chromium"), reason="opt-in Chromium")
def test_creature_browser(tmp_path):
    app = file_app(tmp_path)
    with app.app_context():
        db.create_all()
        stewart()

    # Serve the real redirect response in one navigation for Chromium --dump-dom.
    @app.get("/fixture-unlock")
    def unlock():
        client = app.test_client()
        client.post("/exercises/30", data={"solved": "on"}, follow_redirects=True)
        return client.post("/exercises/31", data={"solved": "on"}, follow_redirects=True).data

    @app.after_request
    def controls(response):
        if response.mimetype == "text/html" and request.args.get("scene"):
            response.headers["Content-Security-Policy"] = "script-src 'self' 'unsafe-inline'"
            response.set_data(response.get_data()+CHECKS)
        return response

    server = make_server("127.0.0.1", 0, app, threaded=True)
    thread = Thread(target=server.serve_forever, daemon=True)
    thread.start()
    try:
        for scene, width, height in [("strip",1280,1120), ("gallery",1280,1100), ("901",360,1800),
                                     ("1000",1280,1180), ("missing",360,1100), ("unlock",1280,825)]:
            out = os.environ.get("BROWSER_OUTPUT", str(tmp_path))
            path = "fixture-unlock" if scene == "unlock" else "statistics"
            result = subprocess.run([
                "chromium", "--headless", "--disable-gpu", "--no-sandbox", "--force-prefers-reduced-motion",
                "--disable-background-networking", "--host-resolver-rules=MAP * ~NOTFOUND, EXCLUDE 127.0.0.1",
                f"--user-data-dir={tmp_path}/{scene}", f"--window-size={width},{height}",
                "--virtual-time-budget=4500", "--dump-dom", f"--screenshot={out}/{scene}.png",
                f"http://127.0.0.1:{server.server_port}/{path}?scene={scene}",
            ], capture_output=True, timeout=55)
            assert b"<title>GUIDE_OK</title>" in result.stdout, (scene, result.stdout[:400], result.stderr[-300:])
    finally:
        server.shutdown()
        thread.join()
