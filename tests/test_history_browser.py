"""Optional browser regression using local Chromium and Playwright in an isolated database."""
from collections import Counter
from datetime import datetime, timedelta
import os
from pathlib import Path
import shutil
from threading import Thread
from urllib.parse import urlsplit

from flask import request
from PIL import Image, ImageDraw, ImageFont
import pytest
from werkzeug.serving import make_server

from exercise_tracker import db
from exercise_tracker.models import Book, Chapter, Exercise, ExerciseImage, Subject
from test_levels import file_app


def review_library(folder):
    math = Subject(name="Mathematics", slug="math")
    mechanics = Subject(name="Engineering Mechanics", slug="mechanics")
    calculus = Book(subject=math, title="Calculus")
    chapter = Chapter(book=calculus, number="8", title="Applications of Integration")
    other = Chapter(book=Book(subject=mechanics, title="Statics"), number="8", title="Friction")
    earlier = Chapter(book=calculus, number="2", title="Limits and Derivatives")
    recent = datetime(2026, 12, 22, 14, 30)
    series = []
    for i, (parent, identifier, notes, files) in enumerate([
        (chapter, "8.4-18", r"""**Method**

Use similar triangles to express the radius as a function of height.

$$V = \pi \int_0^3 (2h)^2\,dh = 36\pi$$

**Comment** — Check the units. The result is in cubic metres.""", ["question.png", "working.png"]),
        (other, "8.4-18", "Other book. *Friction* $F=ma$.", []),
        (chapter, "8.4-17", "", ["working.png", "missing.png"]),
        (chapter, "8.3-12", "  ", []),
        (chapter, "8.2-6", r"""<script>window.unsafe=true</script>
[blocked](javascript:alert(1))
\(a_1 + a_2\) and `$x$`

$$""" + "+".join([r"\frac{a_i^2}{b_i^3}"]*36) + "$$", []),
        *[(earlier, f"2.1-{i}", "Review the limit.", []) for i in range(1, 30)],
    ]):
        row = Exercise(chapter=parent, identifier=identifier, solved=True, solution_text=notes,
                       solved_at=recent-timedelta(hours=3*i))
        for pos, name in reversed(list(enumerate(files))):
            path = f"{i}-{name}"
            row.images.append(ExerciseImage(original_filename=name, filename=path, sort_order=pos))
            if name == "missing.png":
                continue
            image = Image.new("RGB", (1040, 195 if pos == 0 and i == 0 else 380), "#fffefa")
            draw = ImageDraw.Draw(image)
            if name == "question.png":
                draw.text((34, 25), "18.  Volume of a cone", fill="#1c2b40", font=ImageFont.load_default(35))
                draw.multiline_text((34, 85), "A cone has height 3 m and base radius 6 m. Find its volume\nby integrating the areas of horizontal cross sections.",
                                    fill="#26364c", font=ImageFont.load_default(29), spacing=9)
            else:
                for y in range(30, 380, 34):
                    draw.line((0, y, 1040, y), fill="#d4e2ed", width=2)
                draw.line((50, 0, 50, 380), fill="#edc8c8", width=2)
                ink = "#184586"
                draw.multiline_text((78, 46), "r / h  =  6 / 3   =>   r = 2h\n\nA(h) = pi (2h)^2\n\nV = 4 pi [h^3 / 3]  from 0 to 3\n\n   = 36 pi   cubic metres",
                                    fill=ink, font=ImageFont.load_default(32), spacing=8)
                draw.line([(675, 50), (820, 325), (965, 50)], fill=ink, width=4)
                draw.ellipse((675, 22, 965, 78), outline=ink, width=4)
                draw.line((820, 325, 820, 50, 965, 50), fill=ink, width=3)
                draw.ellipse((748, 171, 891, 199), outline=ink, width=4)
            image.save(folder/path)
        series.append(row)
    db.session.add_all(series)
    db.session.commit()
    return [row.id for row in series]


@pytest.mark.skipif(not os.getenv("BROWSER_TESTS") or not shutil.which("chromium"), reason="opt-in Chromium")
def test_history_browser(tmp_path):
    playwright = pytest.importorskip("playwright.sync_api")
    app = file_app(tmp_path)
    out = Path(os.environ.get("BROWSER_OUTPUT", tmp_path))
    requests = Counter()

    def snapshot():
        return list(db.session.connection().connection.driver_connection.iterdump())

    with app.app_context():
        db.create_all()
        ids = review_library(app.config["UPLOAD_FOLDER"])
        before = snapshot()

    @app.before_request
    def count():
        requests[request.path] += 1
        if request.path == f"/history/{ids[3]}/review" and requests[request.path] == 1:
            return "Temporarily unavailable", 503

    server = make_server("127.0.0.1", 0, app, threaded=True)
    thread = Thread(target=server.serve_forever, daemon=True)
    thread.start()
    try:
        with playwright.sync_playwright() as pw:
            browser = pw.chromium.launch(executable_path=shutil.which("chromium"),
                                        args=["--disable-gpu", "--disable-dev-shm-usage", "--no-sandbox", "--disable-background-networking"])
            page = browser.new_page(viewport={"width": 1280, "height": 1020})
            page.set_default_timeout(8000)
            errors = []
            page.on("pageerror", lambda error: errors.append(str(error)))
            page.route("**/*", lambda route: route.continue_() if urlsplit(route.request.url).hostname == "127.0.0.1"
                       else route.abort())
            url = f"http://127.0.0.1:{server.server_port}/history"
            page.goto(url)
            buttons = page.locator(".history-toggle")
            def detail(i):
                return page.locator(f"#review-{ids[i]}")
            def choose(name, index):
                with page.expect_navigation():
                    page.locator(f"select[name={name}_id]").select_option(index=index)

            assert buttons.count() == 25 and not page.locator(".history-detail:visible").count()
            assert not any(k.endswith("/review") or "/images/" in k or "/vendor/" in k for k in requests)
            page.screenshot(path=out/"collapsed.png")
            page.set_viewport_size({"width": 320, "height": 740})
            assert page.locator(".history-table").evaluate("el=>el.scrollWidth<=el.clientWidth")
            page.set_viewport_size({"width": 1280, "height": 1020})
            buttons.first.focus()
            position = page.evaluate("scrollY")
            page.keyboard.press("Enter")
            detail(0).locator("mjx-container svg").first.wait_for()
            assert page.evaluate("scrollY") == position
            assert detail(0).locator("figcaption").all_text_contents() == ["question.png", "working.png"]
            assert detail(0).locator("strong").all_text_contents() == ["Method", "Comment"]
            page.locator(".history-summary").nth(1).locator("td").nth(3).click()
            detail(1).locator("em").wait_for()
            assert "Other book" in detail(1).inner_text() and "Other book" not in detail(0).inner_text()
            buttons.first.press("Space")
            assert not detail(0).is_visible() and detail(1).is_visible()
            buttons.first.click()
            assert requests[f"/history/{ids[0]}/review"] == 1
            buttons.nth(1).click()
            buttons.nth(2).click()
            detail(2).get_by_text("Image unavailable").wait_for()
            assert detail(2).locator("img").count() == 1
            buttons.nth(3).click()
            detail(3).get_by_text("Retry").click()
            detail(3).get_by_text("No images or notes", exact=False).wait_for()
            buttons.nth(4).click()
            detail(4).locator("mjx-container svg").first.wait_for()
            assert not page.evaluate("window.unsafe") and not detail(4).locator("a").count()
            assert detail(4).locator("code").inner_text() == "$x$"
            assert detail(4).locator("mjx-container").count() == 2
            assert detail(4).locator('mjx-container[display="true"]').evaluate(
                "el=>el.scrollWidth > el.clientWidth && getComputedStyle(el).overflowX==='auto'")
            assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")

            page.goto(url)
            assert page.locator(".history-detail:visible").count() == 0
            choose("subject", 2)
            choose("book", 1)
            choose("chapter", 2)
            assert buttons.count() == 4 and "4 matching" in page.inner_text("main")
            buttons.first.click()
            detail(0).locator("mjx-container svg").first.wait_for()
            page.wait_for_function("Array.from(document.images).every(i=>i.complete)")
            page.screenshot(path=out/"expanded.png")
            page.set_viewport_size({"width": 375, "height": 1120})
            page.locator(".theme-toggle").click()
            page.screenshot(path=out/"mobile.png")
            assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")
            photo = detail(0).locator(".review-photo").last
            photo.scroll_into_view_if_needed()
            position = page.evaluate("scrollY")
            photo.click()
            page.get_by_role("button", name="Zoom in").click()
            assert page.locator(".viewer-scroll").evaluate("el=>el.scrollWidth>el.clientWidth")
            page.keyboard.press("Escape")
            assert not page.locator("dialog").is_visible()
            assert page.evaluate("scrollY") == position
            page.locator("a", has_text="Clear filters").click()
            choose("subject", 2)
            choose("book", 1)
            page.locator("th a", has_text="Chapter").click()
            page.locator("a[rel=next]").click()
            assert "page=2" in page.url and "sort=chapter" in page.url
            assert "subject_id=1" in page.url and "book_id=1" in page.url
            back_to = page.url
            page.locator(".actions a").first.click()
            assert "/exercises/" in page.url
            page.locator('[data-solution-tab="preview"]').click()
            page.locator(".solution-preview p").first.wait_for()
            page.go_back()
            assert page.url == back_to
            assert not page.locator(".history-detail:visible").count()
            assert not errors, errors
            browser.close()
        with app.app_context():
            assert snapshot() == before
    finally:
        server.shutdown()
        thread.join()
