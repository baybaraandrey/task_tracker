(() => {
  const el = id => document.getElementById(id);
  const element = (tag, text) => {
    const node = document.createElement(tag);
    node.textContent = text;
    return node;
  };
  function missing(image) {
    if (!image.classList?.contains("portrait") || image.hidden) return;
    image.hidden = true;
    const warning = element("small", "Portrait unavailable");
    warning.setAttribute("role", "status");
    image.after(warning);
    console.warn("Missing portrait", image.src);
  }
  document.addEventListener("error", event => missing(event.target), true);
  document.querySelectorAll("img.portrait").forEach(image => {
    if (image.complete && !image.naturalWidth) missing(image);
  });
  if (el("dismiss-award")) {
    el("dismiss-award").onclick = () => {
      el("award").hidden = true;
      document.querySelector(".practice-update .button, #actions a, #open-guide, [name=solved]")?.focus();
    };
  }

  const data = el("guide-data");
  if (!data) return;
  const {initial, groups, count, current, start} = JSON.parse(data.textContent);
  const {base, url} = data.dataset;
  const cache = new Map(initial.map(row => [row.level, row]));
  const dialog = el("guide");
  const field = el("field-note");
  const preview = el("level-preview");
  const search = el("find-creature");
  const group = el("biome");
  const state = el("discovered");
  const fmt = n => n.toLocaleString("en-US");
  const status = n => n > count ? "Locked" : n > current.level ? "Previously reached" : "Earned";
  const label = n => status(n) + (n > 900 ? " · Fiction" : "");
  const link = (text, href) => {
    const a = element("a", text);
    a.href = href;
    a.target = "_blank";
    a.rel = "noopener noreferrer";
    return a;
  };

  function portrait(row, size, lazy = false) {
    const img = new Image(size, size);
    img.className = "portrait";
    img.alt = row.alt;
    if (lazy) img.loading = "lazy";
    img.src = base + (size > 96 ? row.portrait : row.thumb);
    return img;
  }

  function describe(node, row) {
    const full = node === field;
    const body = element("div", "");
    body.append(element("strong", row.name), element("small", label(row.level)),
                element("p", row.description));
    if (full) {
      const credit = element("details", "");
      credit.append(element("summary", "Field notes & credit"), element("p", row.collection));
      if (row.scientific) {
        credit.append(link(row.scientific + " · GBIF", row.verification),
                      element("p", row.attribution.includes(row.creator) ? row.attribution : row.creator + " · " + row.attribution), link("iNaturalist", row.source), " · ");
      } else {
        credit.append(element("p", row.attribution));
      }
      credit.append(link(row.license, row.rights), element("p", row.changes));
      body.append(credit);
    }
    const photo = portrait(row, full ? 124 : 68);
    if (full) {
      const large = link("", photo.src);
      large.setAttribute("aria-label", "Open full portrait of " + row.name);
      large.append(photo);
      node.replaceChildren(large, body);
    } else {
      node.prepend(photo, body);
    }
  }

  // Coalesce rapid pointer/slider movements. A late response cannot replace a newer selection.
  const timers = new Map();
  function show(node, n) {
    clearTimeout(timers.get(node));
    node.dataset.creatureLevel = n;
    if (cache.has(n)) return describe(node, cache.get(n));
    if (node === field) node.textContent = "Loading portrait…";
    timers.set(node, setTimeout(async () => {
      if (node.hidden) return;
      try {
        const result = await fetch(url + "/" + n);
        if (!result.ok) throw Error(result.status);
        cache.set(n, await result.json());
        if (+node.dataset.creatureLevel === n) describe(node, cache.get(n));
      } catch {
        if (+node.dataset.creatureLevel === n) node.append(element("small", "Portrait unavailable"));
      }
    }, 65));
  }

  let catalog, page = 0, select, interval;
  const size = 20;
  function paint() {
    if (!catalog) return;
    const query = search.value.trim().toLowerCase().replace(/^level\s*/, "").replaceAll(",", "");
    const found = catalog.filter(({name, level}) =>
      (!interval || level >= interval[0] && level <= interval[1]) &&
      (!query || Number(query) === level || name.toLowerCase().includes(query)) &&
      (!group.value || Math.floor((level-1)/100) === +group.value) &&
      (!state.value || (level <= count) === (state.value === "earned")));
    const grid = el("gallery");
    grid.replaceChildren();
    const offset = page*size;
    el("older").disabled = page === 0;
    el("newer").disabled = offset+size >= found.length;
    el("matches").textContent = found.length ?
      (offset+1) + "–" + Math.min(offset+size, found.length) + " of " + fmt(found.length) : "No matches";
    let prior;
    for (const row of found.slice(offset, offset+size)) {
      const section = Math.floor((row.level-1)/100);
      if (prior !== section) grid.append(element("h3", groups[section]));
      prior = section;
      const button = element("button", "");
      button.type = "button";
      button.append(portrait(row, 84, true), element("strong", row.name),
                    element("small", "L" + fmt(row.level) + " · " + label(row.level)));
      button.onclick = () => select(row.level);
      grid.append(button);
    }
  }

  async function open(intervalFilter) {
    interval = intervalFilter;
    state.value = interval ? "earned" : "";
    group.value = interval ? "" : String((start-1)/100);
    page = interval ? 0 : Math.floor((current.level-start)/size);
    search.value = "";
    dialog.showModal();
    el("matches").textContent = "Loading…";
    try {
      if (!catalog) {
        const response = await fetch(url);
        if (!response.ok) throw Error(response.status);
        catalog = await response.json();
      }
      paint();
    } catch {
      el("matches").textContent = "Collection unavailable. Reopen to retry.";
    }
  }

  el("open-guide").onclick = () => open();
  el("close-guide").onclick = () => dialog.close();
  el("older").onclick = () => { page--; paint(); };
  el("newer").onclick = () => { page++; paint(); };
  for (const control of [search, group, state]) {
    control.oninput = () => {
      if (control === search) group.value = "";
      page = 0;
      interval = null;
      paint();
    };
  }
  window.fieldGuide = {
    show: n => show(field, n),
    preview: n => show(preview, n),
    connect(inspect) {
      select = n => {
        if (dialog.open) dialog.close();
        inspect(n);
        field.tabIndex = -1;
        field.focus({preventScroll:true});
        field.scrollIntoView({block:"nearest"});
      };
      document.querySelectorAll("[data-inspect]").forEach(button => {
        button.onclick = () => select(+button.dataset.inspect);
      });
      const params = new URLSearchParams(location.search);
      const first = +params.get("discoveries"), last = +params.get("through");
      if (first >= 1 && first <= last && last <= count) open([first, last]);
    },
  };
})();
