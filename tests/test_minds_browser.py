"""Offline interaction and presentation checks in a disposable installation."""
import os
import shutil
import subprocess
from threading import Thread

from flask import request
import pytest
from werkzeug.serving import make_server

from exercise_tracker import db
from exercise_tracker.levels import collection, discovery
from exercise_tracker.models import Exercise
from test_levels import file_app, stewart
from test_minds import jump

CHECKS = r"""
<script>
window.addEventListener("load", async () => {
  const q = s => document.querySelector(s), qa = s => document.querySelectorAll(s);
  const check = (ok,msg) => { if (!ok) throw Error(msg); };
  const scene = new URLSearchParams(location.search).get("check");
  const wait = async test => {
    for (let i=0; i<120; i++) {
      if (test()) return;
      await new Promise(done => setTimeout(done,30));
    }
    throw Error("timeout " + test.toString());
  };
  const type = (id,v) => {
    q(id).value = v;
    q(id).dispatchEvent(new Event("input"));
  };
  const gallery = () => q("#gallery").textContent;
  const info = () => q("#field-note").textContent;
  const tab = name => q('[data-tab="'+name+'"]').click();
  try {
    check(matchMedia("(prefers-reduced-motion: reduce)").matches,"motion");
    check(!performance.getEntriesByType("resource").some(r=>r.name.endsWith("/characters")), "eager gallery");
    check(document.images.length <= 7, "first paint");
    if (scene === "discovery") {
      check(qa("#award").length === 1 && q("#award").textContent.includes("Donatello"),"summary");
      check(q("#award a").href.includes("through=421"),"review");
    } else if (scene === "review") {
      await wait(()=>qa("#gallery button").length === 3);
      q('#guide [data-tab="characters"]').click();
      await wait(()=>gallery().includes("Donatello"));
      check(qa("#gallery button").length === 3,"pair count");
    } else {
      if (scene === "tesla" || scene === "filtered") q(".theme-toggle").click();
      if (scene === "remember") {
        check(q('[data-tab="characters"]').getAttribute("aria-pressed")==="true","remembered tab");
      } else tab("characters");
      await wait(()=>q("#field-note meter"));
      check(q("#continue") && q("#continue").pathname.startsWith("/exercises/"), "study action");
      if (scene === "filtered") {
        q("#open-guide").focus();
        q("#open-guide").click();
        await wait(()=>qa("#gallery button").length === 20);
        for (const [term,name] of [["0","Zombie"],["Spider-Man","Peter Parker"],["Iron Man","Tony Stark"],
                                   ["Tesla","Nikola Tesla"],["The Maker","The Maker"],["DC","DC"]]) {
          type("#find-creature",term);
          check(gallery().includes(name), term);
        }
        type("#find-creature","0");
        check(qa("#gallery button").length === 1 && gallery().includes("Always available"),"prologue");
        q("#gallery button").click();
        await wait(()=>info().includes("Zombie"));
        check(document.activeElement.id === "field-note", "selection focus");
        tab("creatures");
        await wait(()=>info().includes("Hermit crab"));
        check(q("#level").value === "8", "prologue returns to current");
        tab("characters");
        q("#open-guide").click();
        type("#discovered","earned");
        check(qa("#gallery button").length===9,"earned plus prologue");
        type("#discovered","future");
        type("#category","History");
        type("#rarity","Legendary");
        check(gallery().includes("Nikola Tesla") && gallery().includes("Albert Einstein"),"filters");
        type("#find-creature","Tesla");
        check(qa("#gallery button").length===1, "combined");
        q("#close-guide").click();
        q("#open-guide").focus();
        q("#open-guide").click();
        type("#category","History");
        type("#rarity","Legendary");
        type("#discovered","future");
      } else if (scene === "final") {
        check(q(".guide-strip").textContent.includes("Alien") && info().includes("The Ultimate Mind"),"final");
        check(!q(".milestone") && !q("[data-inspect='1001']"),"cap");
        check(q("#field-note img").naturalWidth || !q("#field-note img").complete,"last portrait");
      } else {
        const n = scene==="tesla" ? 475 : 420;
        type("#level", n);
        await wait(()=>info().includes(scene==="tesla" ? "Nikola Tesla" : "Donatello"));
        check(info().includes("Locked") && qa("#field-note meter").length===6,"detail");
        tab("creatures");
        await wait(()=>info().includes("Paired with"));
        check(+q("#level").value===n,"same level");
        tab("characters");
        q("#current").click();
        await wait(()=>info().includes("Mad Hatter"));
        check(q("#continue").pathname==="/exercises/30","next exercise");
        const exercise=await fetch(q("#continue").href);
        check(exercise.ok && (await exercise.text()).includes("2.7-1"),"exercise page");
        type("#level-range",n);
        await wait(()=>info().includes("Locked"));
        q("#field-note details").open=true;
        q("#field-note details summary").focus();
        scrollTo(0,0);
      }
    }
    await wait(()=>Array.from(document.images).filter(img=>img.loading!=="lazy").every(img=>img.complete));
    check(!performance.getEntriesByType("resource").some(r=>!r.name.startsWith(location.origin)), "external");
    check(document.documentElement.scrollWidth<=innerWidth && q("#learning-path").scrollWidth<=q("#learning-path").clientWidth+1,"overflow");
    document.title="MINDS_OK";
  } catch(e) { document.title=e.message; }
});
</script>
""".encode()


@pytest.mark.skipif(not os.getenv("BROWSER_TESTS") or not shutil.which("chromium"), reason="opt-in Chromium")
def test_mind_browser(tmp_path):
    app = file_app(tmp_path)
    with app.app_context():
        db.create_all()
        stewart()

    @app.after_request
    def checks(response):
        if request.args.get("check"):
            response.set_data(response.get_data()+CHECKS)
        return response

    @app.before_request
    def announce_jump():
        if request.args.get("check") == "discovery":
            collection.celebrate(418, 421)

    server = make_server("127.0.0.1", 0, app, threaded=True)
    thread = Thread(target=server.serve_forever, daemon=True)
    thread.start()
    try:
        for scene in ("donatello", "remember", "tesla", "filtered", "discovery", "review", "final"):
            with app.app_context():
                if scene == "discovery":
                    assert discovery.highest() == 8
                    db.session.remove()
                    db.drop_all()
                    db.create_all()
                    jump()
                if scene == "final":
                    total = db.session.scalar(db.select(db.func.count()).select_from(Exercise))
                    db.session.execute(Exercise.__table__.insert(), [
                        dict(chapter_id=1, identifier=f"final-{i}", solved=True)
                        for i in range(9991-total)])
                    db.session.commit()
                    assert discovery.highest() == 1000
            out = os.environ.get("BROWSER_OUTPUT", str(tmp_path))
            profile = "donatello" if scene == "remember" else scene
            extra = "&discoveries=419&through=421" if scene == "review" else ""
            size = "380,2260" if scene == "tesla" else "1280,1460" if scene == "donatello" else "1280,1060"
            result = subprocess.run([
                "chromium", "--headless", "--disable-gpu", "--no-sandbox", "--disable-background-networking",
                "--force-prefers-reduced-motion", "--host-resolver-rules=MAP * ~NOTFOUND, EXCLUDE 127.0.0.1",
                f"--user-data-dir={tmp_path}/{profile}", f"--window-size={size}", "--virtual-time-budget=9000",
                "--dump-dom", f"--screenshot={out}/{scene}.png",
                f"http://127.0.0.1:{server.server_port}/statistics?check={scene}{extra}",
            ], capture_output=True, timeout=70)
            assert b"<title>MINDS_OK</title>" in result.stdout, (scene, result.stdout.partition(b"<title>")[2].partition(b"</title>")[0])
    finally:
        server.shutdown()
        thread.join()
