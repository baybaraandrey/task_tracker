document.querySelector(".theme-toggle")?.addEventListener("click", () => {
  const root = document.documentElement;
  root.dataset.theme = root.dataset.theme === "dark" ? "light" : "dark";
  try {
    localStorage.setItem("tracker-theme", root.dataset.theme);
  } catch { /* The theme still works on this page without storage. */ }
});

document.addEventListener("submit", (event) => {
  const message = event.target.dataset.confirm;
  if (message && !window.confirm(message)) event.preventDefault();
});

document.addEventListener("keydown", (event) => {
  if ((event.ctrlKey || event.metaKey) && event.key.toLowerCase() === "s") {
    const form = document.querySelector("#exercise-form");
    if (form) {
      event.preventDefault();
      form.requestSubmit();
    }
  }
});

document.querySelectorAll(".chapter-toggle").forEach((button) => {
  const panel = document.getElementById(button.getAttribute("aria-controls"));
  button.addEventListener("click", () => {
    panel.hidden = !panel.hidden;
    button.setAttribute("aria-expanded", String(!panel.hidden));
  });
});

const imageInput = document.querySelector("[data-image-input]");
if (imageInput && typeof DataTransfer === "function") {
  const control = imageInput.closest(".upload-control");
  const list = document.querySelector(".upload-list");
  const status = document.querySelector("[data-image-selection]");
  const pending = [...imageInput.files];

  // Keep the native form submission and Ctrl+S in sync across picker visits.
  function renderUploads() {
    const transfer = new DataTransfer();
    list.replaceChildren();
    pending.forEach((file, index) => {
      transfer.items.add(file);
      const row = document.createElement("li");
      const name = document.createElement("span");
      name.textContent = file.name;
      const remove = document.createElement("button");
      remove.type = "button";
      remove.className = "link";
      remove.textContent = "Remove";
      remove.setAttribute("aria-label", "Remove " + file.name);
      remove.addEventListener("click", () => {
        pending.splice(index, 1);
        renderUploads();
        const next = list.children[index] || list.lastElementChild;
        (next?.querySelector("button") || imageInput).focus();
      });
      row.append(name, remove);
      list.append(row);
    });
    imageInput.files = transfer.files;
    const count = pending.length;
    status.textContent = count
      ? `${count} image${count === 1 ? "" : "s"} ready. Choose more or save the exercise to upload.`
      : "";
  }

  function addImages(files) {
    const rejected = [];
    for (const file of files) {
      if (!/\.(png|jpe?g|webp)$/i.test(file.name) || file.size > 10 * 1024 * 1024) {
        rejected.push(file.name);
      } else {
        pending.push(file);
      }
    }
    renderUploads();
    if (rejected.length) {
      status.textContent += " Skipped unsupported or oversized files: " + rejected.join(", ");
    }
  }

  imageInput.addEventListener("change", () => addImages(imageInput.files));
  control.addEventListener("dragover", (event) => {
    event.preventDefault();
    control.classList.add("dragging");
  });
  control.addEventListener("dragleave", () => control.classList.remove("dragging"));
  control.addEventListener("drop", (event) => {
    event.preventDefault();
    control.classList.remove("dragging");
    addImages(event.dataTransfer.files);
  });
  if (pending.length) renderUploads();
}

const solutionEditor = document.querySelector("[data-solution-editor]");
if (solutionEditor) {
  const preview = document.querySelector("[data-solution-preview]");
  const editTab = document.querySelector('[data-solution-tab="edit"]');
  const previewTab = document.querySelector('[data-solution-tab="preview"]');
  const setActiveTab = (active, inactive) => {
    active.classList.add("active");
    active.setAttribute("aria-pressed", "true");
    inactive.classList.remove("active");
    inactive.setAttribute("aria-pressed", "false");
  };
  const renderSolution = () => {
    const content = solutionEditor.value;
    preview.textContent = content || "Nothing to preview yet.";
    preview.classList.toggle("is-empty", !content);
    if (window.MathJax && window.MathJax.typesetPromise) {
      window.MathJax.typesetClear([preview]);
      window.MathJax.typesetPromise([preview]).catch(() => {});
    }
  };

  editTab.addEventListener("click", () => {
    preview.hidden = true;
    solutionEditor.hidden = false;
    setActiveTab(editTab, previewTab);
    solutionEditor.focus();
  });
  previewTab.addEventListener("click", () => {
    renderSolution();
    solutionEditor.hidden = true;
    preview.hidden = false;
    setActiveTab(previewTab, editTab);
  });
}

const pickerForm = document.querySelector("[data-random-picker]");
if (pickerForm) {
  const subject = pickerForm.querySelector("[data-scope-subject]");
  const book = pickerForm.querySelector("[data-scope-book]");
  const chapter = pickerForm.querySelector("[data-scope-chapter]");
  const state = pickerForm.querySelector("[data-scope-state]");
  const reloadScope = (changed) => {
    const params = new URLSearchParams();
    if (subject.value) params.set("subject_id", subject.value);
    if (changed !== subject && book && book.value) params.set("book_id", book.value);
    if (changed !== subject && changed !== book && chapter) {
      chapter.querySelectorAll('input[name="chapter_id"]:checked').forEach((input) => {
        params.append("chapter_id", input.value);
      });
    }
    params.set("solved_filter", state.value);
    params.set("count", pickerForm.elements.count.value || "1");
    window.location.assign(`${pickerForm.dataset.pickerUrl}?${params}`);
  };
  subject.addEventListener("change", () => reloadScope(subject));
  book.addEventListener("change", () => reloadScope(book));
  state.addEventListener("change", () => reloadScope(state));

  if (chapter && !chapter.classList.contains("disabled")) {
    const allChapters = chapter.querySelector("[data-all-chapters]");
    const chapterChoices = [...chapter.querySelectorAll('input[name="chapter_id"]')];
    const summary = chapter.querySelector("[data-chapter-summary]");
    const updateChapterSummary = () => {
      const selected = chapterChoices.filter((input) => input.checked);
      allChapters.checked = selected.length === 0;
      if (selected.length === 0) summary.textContent = "All chapters";
      else if (selected.length === 1) summary.textContent = selected[0].dataset.chapterName;
      else summary.textContent = `${selected.length} chapters selected`;
    };

    allChapters.addEventListener("change", () => {
      if (allChapters.checked) chapterChoices.forEach((input) => { input.checked = false; });
      updateChapterSummary();
    });
    chapterChoices.forEach((input) => input.addEventListener("change", updateChapterSummary));

    document.addEventListener("click", (event) => {
      if (chapter.open && !chapter.contains(event.target)) chapter.removeAttribute("open");
    });
    chapter.addEventListener("keydown", (event) => {
      if (event.key === "Escape") {
        chapter.removeAttribute("open");
        chapter.querySelector("summary").focus();
      }
    });
  }
}
