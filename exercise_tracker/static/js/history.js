(() => {
  const filters = document.querySelector(".history-filters");
  filters?.addEventListener("change", () => {
    const {subject_id: subject, book_id: book, chapter_id: chapter} = filters.elements;
    const belongs = select => !select.value || !subject.value ||
      select.selectedOptions[0].dataset.subject === subject.value;
    if (!belongs(book)) book.value = "";
    if (!belongs(chapter) || (book.value && chapter.selectedOptions[0].dataset.book !== book.value)) {
      chapter.value = "";
    }
    filters.requestSubmit();
  });
  const table = document.querySelector(".history-table");
  if (!table) return;

  const viewer = document.getElementById("history-viewer");
  const enlarged = viewer.querySelector("img");
  const viewport = viewer.querySelector(".viewer-scroll");
  let scale;
  function zoom(next) {
    scale = Math.max(1, Math.min(6, next));
    enlarged.style.width = (scale * 100) + "%";
    viewport.classList.toggle("fit", scale === 1);
    viewer.querySelector('[data-zoom="out"]').disabled = scale === 1;
    viewer.querySelector('[data-zoom="in"]').disabled = scale === 6;
    if (scale === 1) viewport.scrollTo(0, 0);
  }
  viewer.addEventListener("click", event => {
    const button = event.target.closest("button");
    if (event.target === viewer || button?.hasAttribute("data-close")) viewer.close();
    if (button?.dataset.zoom) {
      const action = button.dataset.zoom;
      zoom(action === "fit" ? 1 : scale + (action === "in" ? 1 : -1));
    }
  });
  viewer.addEventListener("close", () => enlarged.removeAttribute("src"));

  function showPhoto(button) {
    const image = button.querySelector("img");
    enlarged.src = image.src;
    enlarged.alt = image.alt;
    document.getElementById("photo-name").textContent = button.nextElementSibling.textContent;
    viewer.showModal();
    zoom(1);
  }

  table.addEventListener("error", event => {
    const button = event.target.closest(".review-photo");
    if (!button) return;
    button.disabled = true;
    button.textContent = "Image unavailable";
  }, true);

  async function loadReview(button, content) {
    if (content.dataset.state) return;
    content.dataset.state = "loading";
    content.setAttribute("aria-busy", "true");
    content.innerHTML = '<span role="status">Loading saved work…</span>';
    try {
      const response = await fetch(button.dataset.url);
      if (!response.ok || response.redirected) throw Error("Review unavailable");
      const html = await response.text();
      if (!content.isConnected) return;
      // Only this button's own row receives the auto-escaped Jinja fragment.
      content.innerHTML = html;
      const notes = content.querySelector(".solution-preview");
      if (notes) window.renderSolution(notes, notes.textContent);
      content.dataset.state = "loaded";
    } catch {
      delete content.dataset.state;
      content.innerHTML = '<span role="alert">Could not load saved work.</span> ' +
        '<button type="button" class="link review-retry">Retry</button>';
    } finally {
      content.removeAttribute("aria-busy");
    }
  }

  table.addEventListener("click", event => {
    const target = event.target;
    const photo = target.closest(".review-photo");
    if (photo) return showPhoto(photo);
    if (target.closest(".review-retry")) {
      const detail = target.closest(".history-detail");
      const button = detail.previousElementSibling.querySelector(".history-toggle");
      button.focus({preventScroll: true});
      return loadReview(button, detail.querySelector(".history-content"));
    }
    const row = target.closest(".history-summary");
    if (!row) return;
    const button = row.querySelector(".history-toggle");
    if (!button.contains(target) && target.closest("a, button, input, select, textarea, label, summary")) return;
    const detail = document.getElementById(button.getAttribute("aria-controls"));
    detail.hidden = !detail.hidden;
    button.setAttribute("aria-expanded", String(!detail.hidden));
    row.classList.toggle("is-open", !detail.hidden);
    if (!detail.hidden) loadReview(button, detail.querySelector(".history-content"));
  });
})();
