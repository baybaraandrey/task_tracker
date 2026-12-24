"""Opt in with BROWSER_TESTS=1 and a local Chromium installation."""
import os
import shutil
import subprocess
from threading import Thread

import pytest
from werkzeug.serving import make_server

from exercise_tracker import create_app, db
from exercise_tracker.models import Book, Chapter, Exercise, Subject, utcnow


@pytest.mark.skipif(not os.getenv("BROWSER_TESTS") or not shutil.which("chromium"), reason="opt-in Chromium")
def test_browser_path(tmp_path):
    class Config:
        SECRET_KEY = "test"
        SQLALCHEMY_DATABASE_URI = f"sqlite:///{tmp_path}/ui.db"
        UPLOAD_FOLDER = tmp_path / "images"

    app = create_app(Config)
    with app.app_context():
        db.create_all()
        chapter = Chapter(number="2", title="Limits and Derivatives",
                          book=Book(title="Calculus Early Transcendentals", author="James Stewart", edition="7",
                                    subject=Subject(name="Math", slug="math")))
        db.session.add(chapter)
        db.session.flush()
        db.session.execute(Exercise.__table__.insert(), [
            dict(chapter_id=chapter.id, identifier=f"2.7-{i}" if i <= 54 else f"2.6-{i}",
                 solved=53 <= i <= 81, solved_at=utcnow() if 53 <= i <= 81 else None, sort_order=i)
            for i in [*range(55,11001), *range(1,55)]
        ])
        db.session.commit()

    @app.after_request
    def exercise_controls(response):
        if response.mimetype == "text/html":
            response.set_data(response.get_data() + b"""<script>
            window.addEventListener("load", () => {
              const q = selector => document.querySelector(selector);
              const ok = condition => { if (!condition) throw Error("Control check failed"); };
              if (location.search === "?light") q(".theme-toggle").click();
              ok(q("#forecast").textContent.includes("2 exercises left"));
              ok(q("#timing").textContent.includes("about 2 days"));
              ok(q("#objective").textContent.includes("2.7-53"));
              ok(q("#actions a").textContent.includes("2.7-1"));
              ok(q("[data-question=MA33214]").hidden === false);
              ok(q("#worked").hidden);
              q("#try").click();
              ok(!q("#worked").hidden && !q("#math-check").open);
              q("#try").click();
              q("#pending").open = true;
              q("#pending").ontoggle();
              ok(q("#pending").textContent.includes("2.7-2") && !q("#pending").textContent.includes("2.7-53"));
              q("#counted").open = true;
              q("#counted").ontoggle();
              ok(q("#counted").textContent.includes("2.7-53") && q("#counted").textContent.includes("2.6-81"));
              q("#level").focus();
              ok(!q("#level-preview").hidden);
              const slider = q("#level-range");
              slider.value = 1000;
              slider.dispatchEvent(new Event("input"));
              ok(q("#timing").textContent.includes("99,900"));
              q("#zoom").click();
              const plot = q("#plot"), box = plot.getBoundingClientRect();
              plot.dispatchEvent(new PointerEvent("pointermove",{pointerType:"mouse",clientX:box.left}));
              ok(q("#level").value === "1000" && q("#level-preview").textContent.includes("0 XP"));
              plot.dispatchEvent(new PointerEvent("click",{pointerType:"touch",clientX:box.left}));
              ok(q("#level").value === "1");
              q("#current").click();
              ok(q("#level").value === "8");
              q("[data-level='9']").click();
              q("[aria-controls=exercise-counts]").click();
              ok(!q("#exercise-counts").hidden);
              q("[aria-controls=learning-path]").click();
              ok(q(".path").scrollWidth <= q(".path").clientWidth + 1);
              ok(document.documentElement.dataset.theme === location.search.slice(1));
              ok(document.documentElement.scrollWidth <= innerWidth);
              const heading=q("#level-title"), saved=heading.textContent;
              heading.textContent="Long".repeat(100);
              ok(document.documentElement.scrollWidth <= innerWidth);
              heading.textContent=saved;
              ok(!performance.getEntriesByType("resource").some(r => !r.name.startsWith(location.origin)));
              document.activeElement.blur();
              scrollTo(0,0);
              document.title="PATH_OK";
            });
            </script>""")
        return response

    server = make_server("127.0.0.1", 0, app)
    thread = Thread(target=server.serve_forever, daemon=True)
    thread.start()
    try:
        for width in (360, 1280):
            for theme in ("dark", "light"):
                out = os.environ.get("BROWSER_OUTPUT", str(tmp_path))
                result = subprocess.run([
                    "chromium", "--headless", "--disable-gpu", "--no-sandbox",
                    f"--user-data-dir={tmp_path}/{width}-{theme}", f"--window-size={width},1850",
                    "--virtual-time-budget=3000", "--dump-dom", f"--screenshot={out}/{theme}{width}.png",
                    f"http://127.0.0.1:{server.server_port}/statistics?{theme}",
                ], capture_output=True, timeout=45)
                assert b"<title>PATH_OK</title>" in result.stdout, result.stderr[-500:]
    finally:
        server.shutdown()
        thread.join()
